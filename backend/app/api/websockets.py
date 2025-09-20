import asyncio
import json
import logging
from typing import Dict, List
from datetime import datetime

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException
from fastapi.security import HTTPBearer
from jose import JWTError, jwt

from app.core.config import settings
from app.api.auth import get_current_user
from app.services.ai_coordinator import ai_coordinator

logger = logging.getLogger(__name__)

router = APIRouter()

# Store active WebSocket connections
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}
        self.user_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, websocket: WebSocket, user_id: str, connection_type: str = "general"):
        await websocket.accept()
        
        if connection_type not in self.active_connections:
            self.active_connections[connection_type] = []
        
        self.active_connections[connection_type].append(websocket)
        self.user_connections[user_id] = websocket
        
        logger.info(f"WebSocket connected: {user_id} ({connection_type})")
    
    def disconnect(self, websocket: WebSocket, user_id: str, connection_type: str = "general"):
        if connection_type in self.active_connections:
            if websocket in self.active_connections[connection_type]:
                self.active_connections[connection_type].remove(websocket)
        
        if user_id in self.user_connections:
            del self.user_connections[user_id]
        
        logger.info(f"WebSocket disconnected: {user_id} ({connection_type})")
    
    async def send_personal_message(self, message: dict, user_id: str):
        """Send message to specific user"""
        if user_id in self.user_connections:
            websocket = self.user_connections[user_id]
            try:
                await websocket.send_text(json.dumps(message))
            except Exception as e:
                logger.error(f"Error sending message to {user_id}: {e}")
                # Remove disconnected websocket
                if user_id in self.user_connections:
                    del self.user_connections[user_id]
    
    async def broadcast_to_type(self, message: dict, connection_type: str = "general"):
        """Broadcast message to all connections of a specific type"""
        if connection_type in self.active_connections:
            disconnected = []
            for websocket in self.active_connections[connection_type]:
                try:
                    await websocket.send_text(json.dumps(message))
                except Exception as e:
                    logger.error(f"Error broadcasting to {connection_type}: {e}")
                    disconnected.append(websocket)
            
            # Remove disconnected websockets
            for ws in disconnected:
                if ws in self.active_connections[connection_type]:
                    self.active_connections[connection_type].remove(ws)

manager = ConnectionManager()

async def get_current_user_ws(token: str):
    """Get current user from WebSocket token"""
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return username
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

@router.websocket("/ws/notifications/{token}")
async def websocket_notifications(websocket: WebSocket, token: str):
    """WebSocket endpoint for real-time notifications"""
    try:
        # Authenticate user
        user_id = await get_current_user_ws(token)
        await manager.connect(websocket, user_id, "notifications")
        
        # Send welcome message
        await websocket.send_text(json.dumps({
            "type": "connection_established",
            "message": "Connected to Vedx AI IDE notifications",
            "timestamp": datetime.utcnow().isoformat(),
            "user_id": user_id
        }))
        
        try:
            while True:
                # Keep connection alive and handle incoming messages
                data = await websocket.receive_text()
                message = json.loads(data)
                
                # Handle different message types
                if message.get("type") == "ping":
                    await websocket.send_text(json.dumps({
                        "type": "pong",
                        "timestamp": datetime.utcnow().isoformat()
                    }))
                elif message.get("type") == "subscribe_to_tasks":
                    # Subscribe to task updates for specific project
                    project_id = message.get("project_id")
                    await websocket.send_text(json.dumps({
                        "type": "subscribed",
                        "message": f"Subscribed to task updates for project: {project_id}",
                        "project_id": project_id
                    }))
                
        except WebSocketDisconnect:
            manager.disconnect(websocket, user_id, "notifications")
            
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await websocket.close(code=1008, reason=str(e))

@router.websocket("/ws/terminal/{codespace_id}/{token}")
async def websocket_terminal(websocket: WebSocket, codespace_id: str, token: str):
    """WebSocket endpoint for terminal access"""
    try:
        # Authenticate user
        user_id = await get_current_user_ws(token)
        await manager.connect(websocket, f"{user_id}-{codespace_id}", "terminal")
        
        # Send welcome message
        await websocket.send_text(json.dumps({
            "type": "terminal_connected",
            "codespace_id": codespace_id,
            "message": f"Connected to terminal for codespace: {codespace_id}",
            "timestamp": datetime.utcnow().isoformat()
        }))
        
        # Mock terminal session - in real implementation, this would connect to actual container
        await websocket.send_text(json.dumps({
            "type": "terminal_output",
            "data": f"vedx@codespace-{codespace_id[:8]}:~/project$ "
        }))
        
        try:
            while True:
                # Receive terminal input
                data = await websocket.receive_text()
                message = json.loads(data)
                
                if message.get("type") == "terminal_input":
                    command = message.get("data", "").strip()
                    
                    # Mock terminal responses
                    if command == "ls":
                        await websocket.send_text(json.dumps({
                            "type": "terminal_output",
                            "data": "src  package.json  README.md  node_modules\n"
                        }))
                    elif command.startswith("cat"):
                        filename = command.split(" ", 1)[1] if " " in command else "unknown"
                        await websocket.send_text(json.dumps({
                            "type": "terminal_output", 
                            "data": f"// Contents of {filename}\n// This is a mock terminal response\n"
                        }))
                    elif command == "pwd":
                        await websocket.send_text(json.dumps({
                            "type": "terminal_output",
                            "data": f"/home/vedx/project\n"
                        }))
                    elif command.startswith("npm"):
                        await websocket.send_text(json.dumps({
                            "type": "terminal_output",
                            "data": f"Running: {command}\nMock npm output...\nCompleted successfully!\n"
                        }))
                    else:
                        await websocket.send_text(json.dumps({
                            "type": "terminal_output",
                            "data": f"bash: {command}: command not found\n" if command else ""
                        }))
                    
                    # Send new prompt
                    await websocket.send_text(json.dumps({
                        "type": "terminal_output",
                        "data": f"vedx@codespace-{codespace_id[:8]}:~/project$ "
                    }))
                
        except WebSocketDisconnect:
            manager.disconnect(websocket, f"{user_id}-{codespace_id}", "terminal")
            
    except Exception as e:
        logger.error(f"Terminal WebSocket error: {e}")
        await websocket.close(code=1008, reason=str(e))

@router.websocket("/ws/ai-status/{token}")
async def websocket_ai_status(websocket: WebSocket, token: str):
    """WebSocket endpoint for AI model status updates"""
    try:
        # Authenticate user
        user_id = await get_current_user_ws(token)
        await manager.connect(websocket, user_id, "ai_status")
        
        # Send initial AI status
        await websocket.send_text(json.dumps({
            "type": "ai_status",
            "models": {
                "frontend": {"status": "active", "load": 25, "tasks_queued": 2},
                "backend": {"status": "active", "load": 40, "tasks_queued": 3}, 
                "devops": {"status": "idle", "load": 5, "tasks_queued": 0},
                "coordinator": {"status": "active", "load": 15, "tasks_queued": 1}
            },
            "timestamp": datetime.utcnow().isoformat()
        }))
        
        # Periodically send AI status updates
        while True:
            try:
                await asyncio.sleep(10)  # Update every 10 seconds
                
                # Get latest AI tasks
                active_tasks = await ai_coordinator.get_all_active_tasks()
                user_tasks = [task for task in active_tasks if task["user_id"] == user_id]
                
                if user_tasks:
                    await websocket.send_text(json.dumps({
                        "type": "task_updates",
                        "tasks": user_tasks,
                        "timestamp": datetime.utcnow().isoformat()
                    }))
                
            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.error(f"Error in AI status updates: {e}")
                break
        
        manager.disconnect(websocket, user_id, "ai_status")
        
    except Exception as e:
        logger.error(f"AI Status WebSocket error: {e}")
        await websocket.close(code=1008, reason=str(e))

# Helper functions to send notifications
async def notify_task_update(user_id: str, task_data: dict):
    """Send task update notification to user"""
    await manager.send_personal_message({
        "type": "task_update",
        "task": task_data,
        "timestamp": datetime.utcnow().isoformat()
    }, user_id)

async def notify_file_change(user_id: str, file_path: str, change_type: str):
    """Send file change notification to user"""
    await manager.send_personal_message({
        "type": "file_change",
        "file_path": file_path,
        "change_type": change_type,  # created, updated, deleted
        "timestamp": datetime.utcnow().isoformat()
    }, user_id)

async def broadcast_system_message(message: str, message_type: str = "info"):
    """Broadcast system message to all connected users"""
    await manager.broadcast_to_type({
        "type": "system_message",
        "message": message,
        "message_type": message_type,
        "timestamp": datetime.utcnow().isoformat()
    }, "notifications")