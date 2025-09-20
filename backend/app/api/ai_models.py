from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime

from app.api.auth import get_current_active_user, User
from app.services.ai_coordinator import ai_coordinator

router = APIRouter()

class AITask(BaseModel):
    type: str  # "generate_component", "create_api", "setup_deployment"
    description: str
    project_id: str
    parameters: Dict[str, Any] = {}

class AITaskResponse(BaseModel):
    task_id: str
    status: str
    model_type: str
    created_at: datetime
    estimated_completion: Optional[datetime] = None

class AIModel(BaseModel):
    id: str
    name: str
    type: str  # "frontend", "backend", "devops", "coordinator"
    status: str
    capabilities: List[str]
    current_load: int

# Mock AI models
mock_models = [
    {
        "id": "frontend-ai-001",
        "name": "Frontend AI Specialist",
        "type": "frontend",
        "status": "active",
        "capabilities": ["react-components", "ui-design", "responsive-layouts", "accessibility"],
        "current_load": 25
    },
    {
        "id": "backend-ai-001", 
        "name": "Backend AI Specialist",
        "type": "backend",
        "status": "active",
        "capabilities": ["api-development", "database-design", "authentication", "caching"],
        "current_load": 40
    },
    {
        "id": "devops-ai-001",
        "name": "DevOps AI Specialist", 
        "type": "devops",
        "status": "idle",
        "capabilities": ["containerization", "ci-cd", "deployment", "monitoring"],
        "current_load": 5
    },
    {
        "id": "coordinator-ai-001",
        "name": "AI Coordinator",
        "type": "coordinator", 
        "status": "active",
        "capabilities": ["task-planning", "resource-allocation", "progress-tracking"],
        "current_load": 15
    }
]

# Mock active tasks
mock_tasks = {
    "task-001": {
        "task_id": "task-001",
        "type": "generate_component",
        "description": "Create a responsive header component for school management system",
        "project_id": "school-management-app",
        "status": "completed",
        "model_type": "frontend",
        "created_at": "2024-01-19T13:30:00Z",
        "completed_at": "2024-01-19T13:32:00Z",
        "user": "utkarsh"
    }
}

@router.get("/models", response_model=List[AIModel])
async def get_ai_models(current_user: User = Depends(get_current_active_user)):
    """Get list of available AI models"""
    return mock_models

@router.get("/models/{model_id}", response_model=AIModel)
async def get_ai_model(
    model_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """Get specific AI model details"""
    model = next((m for m in mock_models if m["id"] == model_id), None)
    if not model:
        raise HTTPException(status_code=404, detail="AI model not found")
    return model

@router.post("/tasks", response_model=AITaskResponse)
async def create_ai_task(
    task_data: AITask,
    current_user: User = Depends(get_current_active_user)
):
    """Create a new AI task"""
    import uuid
    from datetime import datetime, timedelta
    
    task_id = str(uuid.uuid4())[:8]
    now = datetime.utcnow()
    
    # Determine which model type to use based on task type
    model_type_mapping = {
        "generate_component": "frontend",
        "create_ui": "frontend", 
        "create_api": "backend",
        "setup_database": "backend",
        "setup_deployment": "devops",
        "create_docker": "devops",
        "plan_project": "coordinator"
    }
    
    model_type = model_type_mapping.get(task_data.type, "coordinator")
    
    new_task = {
        "task_id": f"task-{task_id}",
        "type": task_data.type,
        "description": task_data.description,
        "project_id": task_data.project_id,
        "status": "queued",
        "model_type": model_type,
        "created_at": now.isoformat() + "Z",
        "estimated_completion": (now + timedelta(minutes=5)).isoformat() + "Z",
        "user": current_user.username,
        "parameters": task_data.parameters
    }
    
    mock_tasks[new_task["task_id"]] = new_task
    
    return AITaskResponse(
        task_id=new_task["task_id"],
        status=new_task["status"],
        model_type=new_task["model_type"],
        created_at=now,
        estimated_completion=now + timedelta(minutes=5)
    )

@router.get("/tasks")
async def get_ai_tasks(
    project_id: Optional[str] = None,
    current_user: User = Depends(get_current_active_user)
):
    """Get AI tasks for the user, optionally filtered by project"""
    # Get tasks from database (persistent) and combine with active tasks (in-memory)
    db_tasks = await ai_coordinator.get_tasks_from_db(current_user.username, project_id)
    
    # Also get active tasks for real-time updates
    active_tasks = await ai_coordinator.get_all_active_tasks()
    user_active_tasks = [
        task for task in active_tasks
        if task.get("user_id") == current_user.username
    ]
    
    # Merge database and active tasks (prefer active for ongoing tasks)
    all_tasks = {}
    
    # First add database tasks
    for task in db_tasks:
        all_tasks[task["task_id"]] = task
    
    # Then overlay active tasks (which may have more recent status)
    for task in user_active_tasks:
        task_id = task.get("task_id")
        if task_id:
            all_tasks[task_id] = task
    
    # Filter by project if specified
    if project_id:
        all_tasks = {
            k: v for k, v in all_tasks.items() 
            if v.get("project_id") == project_id
        }
    
    return {"tasks": list(all_tasks.values())}

@router.get("/tasks/{task_id}")
async def get_ai_task(
    task_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """Get specific AI task details"""
    task = await ai_coordinator.get_task_status(task_id)
    
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    if task["user_id"] != current_user.username:
        raise HTTPException(status_code=403, detail="Not authorized to access this task")
    
    return task

@router.delete("/tasks/{task_id}")
async def cancel_ai_task(
    task_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """Cancel an AI task"""
    if task_id not in mock_tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task = mock_tasks[task_id]
    if task["user"] != current_user.username:
        raise HTTPException(status_code=403, detail="Not authorized to cancel this task")
    
    if task["status"] in ["completed", "failed"]:
        raise HTTPException(status_code=400, detail="Cannot cancel completed or failed task")
    
    mock_tasks[task_id]["status"] = "cancelled"
    return {"message": "Task cancelled successfully"}

@router.post("/chat")
async def chat_with_ai(
    message: dict,
    current_user: User = Depends(get_current_active_user)
):
    """Chat with AI coordinator"""
    user_message = message.get("message", "")
    project_id = message.get("project_id", "default-project")
    
    # Process the request through the real AI coordinator
    result = await ai_coordinator.process_user_request(
        user_input=user_message,
        project_id=project_id,
        user_id=current_user.username
    )
    
    if result["status"] == "success":
        analysis = result.get("analysis", {})
        response = f"I've analyzed your request and created {result['tasks_created']} tasks for our specialist AI models.\n\nProject Summary: {analysis.get('summary', 'Processing your request...')}"
        
        return {
            "response": response,
            "analysis": analysis,
            "task_ids": result["task_ids"],
            "tasks_created": result["tasks_created"],
            "estimated_completion": result["estimated_completion"].isoformat() if result.get("estimated_completion") else None
        }
    else:
        return {
            "response": f"I encountered an issue processing your request: {result.get('message', 'Unknown error')}",
            "error": True
        }

@router.get("/stats")
async def get_ai_stats(current_user: User = Depends(get_current_active_user)):
    """Get AI system statistics"""
    return {
        "total_models": len(mock_models),
        "active_models": len([m for m in mock_models if m["status"] == "active"]),
        "total_tasks_completed": len([t for t in mock_tasks.values() if t["status"] == "completed"]),
        "tasks_in_progress": len([t for t in mock_tasks.values() if t["status"] in ["queued", "running"]]),
        "average_completion_time": 3.5,  # minutes
        "success_rate": 95.2  # percentage
    }