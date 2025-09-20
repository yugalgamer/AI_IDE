import asyncio
import json
import logging
import time
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from enum import Enum

from openai import AsyncOpenAI
import tiktoken
from pydantic import BaseModel

from app.core.config import settings
from app.models.database import AITask, AIModel, User, Project
from app.db.connection import get_db
from app.services.ai_provider_manager import ai_provider_manager, ProviderType, ProviderConfig, ModelCapability
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

class ModelType(str, Enum):
    COORDINATOR = "coordinator"
    FRONTEND = "frontend"
    BACKEND = "backend"
    DEVOPS = "devops"

class TaskStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class AICoordinator:
    """Main AI coordinator that manages specialist AI models"""
    
    def __init__(self):
        self.openai_client = None
        self.models: Dict[str, Any] = {}
        self.task_queue = asyncio.Queue()
        self.active_tasks: Dict[str, Dict] = {}  # Keep for backward compatibility and quick access
        
        # Initialize AI providers
        self._initialize_ai_providers()
        
        # Initialize OpenAI client if API key is available (legacy support)
        if settings.openai_api_key:
            self.openai_client = AsyncOpenAI(api_key=settings.openai_api_key)
            logger.info("OpenAI client initialized")
        else:
            logger.warning("No AI API keys configured, using mock responses")
    
    async def _initialize_ai_providers(self):
        """Initialize AI providers from configuration"""
        try:
            # Add OpenAI provider if API key is available
            if hasattr(settings, 'openai_api_key') and settings.openai_api_key:
                openai_config = ProviderConfig(
                    provider_type=ProviderType.OPENAI,
                    name="OpenAI Primary",
                    api_key=settings.openai_api_key,
                    priority=9,
                    max_requests_per_minute=60,
                    max_tokens_per_minute=100000
                )
                await ai_provider_manager.add_provider(openai_config)
                logger.info("OpenAI provider added to multi-provider system")
            
            # Add Anthropic provider if API key is available
            if hasattr(settings, 'anthropic_api_key') and settings.anthropic_api_key:
                anthropic_config = ProviderConfig(
                    provider_type=ProviderType.ANTHROPIC,
                    name="Anthropic Primary",
                    api_key=settings.anthropic_api_key,
                    priority=8,
                    max_requests_per_minute=50,
                    max_tokens_per_minute=80000
                )
                await ai_provider_manager.add_provider(anthropic_config)
                logger.info("Anthropic provider added to multi-provider system")
            
            # Add local Ollama if available
            if hasattr(settings, 'enable_local_ai') and settings.enable_local_ai:
                ollama_config = ProviderConfig(
                    provider_type=ProviderType.LOCAL_OLLAMA,
                    name="Local Ollama",
                    api_key="local",  # Not needed for local
                    base_url="http://localhost:11434",
                    priority=5,
                    max_requests_per_minute=100,
                    max_tokens_per_minute=200000
                )
                await ai_provider_manager.add_provider(ollama_config)
                logger.info("Local Ollama provider added to multi-provider system")
                
        except Exception as e:
            logger.error(f"Failed to initialize AI providers: {e}")
    
    async def process_user_request(self, user_input: str, project_id: str, user_id: str) -> Dict:
        """Process a user request and coordinate with specialist models"""
        try:
            # Step 1: Analyze the request and determine task breakdown
            analysis = await self._analyze_request(user_input, project_id)
            
            # Step 2: Create tasks for specialist models
            tasks = await self._create_specialist_tasks(analysis, project_id, user_id)
            
            # Step 3: Start task execution
            task_ids = []
            for task in tasks:
                task_id = await self._submit_task(task)
                task_ids.append(task_id)
            
            return {
                "status": "success",
                "analysis": analysis,
                "tasks_created": len(tasks),
                "task_ids": task_ids,
                "estimated_completion": datetime.utcnow() + timedelta(minutes=5)
            }
        
        except Exception as e:
            logger.error(f"Error processing user request: {e}")
            return {
                "status": "error",
                "message": str(e)
            }
    
    async def _analyze_request(self, user_input: str, project_id: str) -> Dict:
        """Analyze user request to determine what needs to be built"""
        system_prompt = """You are Vedx, an intelligent AI coordinator for a development IDE. 
        Analyze the user's request and break it down into specific tasks for specialist AI models.
        
        Available specialist models:
        - Frontend AI: React components, UI/UX, styling, responsive design
        - Backend AI: APIs, database design, authentication, server logic
        - DevOps AI: Docker containers, CI/CD, deployment, infrastructure
        
        Respond with a JSON object containing:
        {
          "task_breakdown": [
            {
              "model_type": "frontend|backend|devops",
              "task_type": "generate_component|create_api|setup_deployment|etc",
              "description": "Detailed description of what to build",
              "priority": 1-10,
              "dependencies": ["list of task IDs this depends on"],
              "estimated_time_minutes": 5
            }
          ],
          "project_type": "web_app|api|mobile_app|etc",
          "complexity": "simple|medium|complex",
          "summary": "Brief summary of what will be built"
        }"""
        
        if self.openai_client:
            try:
                response = await self.openai_client.chat.completions.create(
                    model="gpt-4",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": f"Project request: {user_input}"}
                    ],
                    temperature=0.3,
                    max_tokens=1000
                )
                
                content = response.choices[0].message.content.strip()
                # Try to parse JSON from the response
                if content.startswith("```json"):
                    content = content.split("```json")[1].split("```")[0].strip()
                
                analysis = json.loads(content)
                return analysis
                
            except Exception as e:
                logger.error(f"OpenAI request failed: {e}")
                # Fall back to mock response
        
        # Mock response for development/fallback
        return self._generate_mock_analysis(user_input)
    
    def _generate_mock_analysis(self, user_input: str) -> Dict:
        """Generate a mock analysis for development purposes"""
        if "school" in user_input.lower() or "management" in user_input.lower():
            return {
                "task_breakdown": [
                    {
                        "model_type": "frontend",
                        "task_type": "generate_component",
                        "description": "Create responsive header component with navigation for school management system",
                        "priority": 8,
                        "dependencies": [],
                        "estimated_time_minutes": 3
                    },
                    {
                        "model_type": "frontend", 
                        "task_type": "generate_component",
                        "description": "Create student management dashboard with CRUD operations",
                        "priority": 9,
                        "dependencies": [],
                        "estimated_time_minutes": 8
                    },
                    {
                        "model_type": "backend",
                        "task_type": "create_api",
                        "description": "Create REST API endpoints for student management (CRUD operations)",
                        "priority": 8,
                        "dependencies": [],
                        "estimated_time_minutes": 6
                    },
                    {
                        "model_type": "backend",
                        "task_type": "setup_database",
                        "description": "Design database schema for students, teachers, classes, and grades",
                        "priority": 10,
                        "dependencies": [],
                        "estimated_time_minutes": 4
                    }
                ],
                "project_type": "web_app",
                "complexity": "medium",
                "summary": "Building a comprehensive school management system with student/teacher management, class scheduling, and grade tracking"
            }
        else:
            return {
                "task_breakdown": [
                    {
                        "model_type": "frontend",
                        "task_type": "generate_component", 
                        "description": f"Create UI components based on: {user_input}",
                        "priority": 7,
                        "dependencies": [],
                        "estimated_time_minutes": 5
                    }
                ],
                "project_type": "web_app",
                "complexity": "simple",
                "summary": f"Creating components for: {user_input}"
            }
    
    async def _create_specialist_tasks(self, analysis: Dict, project_id: str, user_id: str) -> List[Dict]:
        """Convert analysis into specific tasks for specialist models"""
        tasks = []
        
        for task_breakdown in analysis.get("task_breakdown", []):
            task = {
                "task_type": task_breakdown["task_type"],
                "description": task_breakdown["description"],
                "assigned_model": task_breakdown["model_type"],
                "priority": task_breakdown["priority"],
                "project_id": project_id,
                "user_id": user_id,
                "input_data": {
                    "user_request": task_breakdown["description"],
                    "project_context": analysis,
                    "dependencies": task_breakdown.get("dependencies", [])
                },
                "estimated_completion": datetime.utcnow() + timedelta(
                    minutes=task_breakdown.get("estimated_time_minutes", 5)
                )
            }
            tasks.append(task)
        
        return tasks
    
    async def _submit_task(self, task: Dict) -> str:
        """Submit a task to be processed by a specialist model"""
        task_id = f"task-{int(time.time())}-{len(self.active_tasks)}"
        
        # Create database task entry
        db_task = AITask(
            id=task_id,
            task_type=task["task_type"],
            description=task["description"],
            assigned_model=task["assigned_model"],
            priority=task["priority"],
            project_id=task["project_id"],
            user_id=task["user_id"],
            input_data=task["input_data"],
            estimated_completion=task["estimated_completion"],
            status=TaskStatus.QUEUED
        )
        
        # Save to database
        try:
            db = next(get_db())
            db.add(db_task)
            db.commit()
            db.refresh(db_task)
        except Exception as e:
            logger.error(f"Failed to save task to database: {e}")
            # Fallback to in-memory for now
        
        # Add to active tasks for quick access
        self.active_tasks[task_id] = {
            **task,
            "task_id": task_id,
            "status": TaskStatus.QUEUED,
            "created_at": datetime.utcnow(),
            "started_at": None,
            "completed_at": None
        }
        
        # Add to processing queue
        await self.task_queue.put(task_id)
        
        # Start processing if not already running
        asyncio.create_task(self._process_task_queue())
        
        return task_id
    
    async def _process_task_queue(self):
        """Process tasks from the queue"""
        while not self.task_queue.empty():
            try:
                task_id = await asyncio.wait_for(self.task_queue.get(), timeout=1.0)
                if task_id in self.active_tasks:
                    await self._execute_task(task_id)
            except asyncio.TimeoutError:
                break
            except Exception as e:
                logger.error(f"Error processing task queue: {e}")
    
    async def _execute_task(self, task_id: str):
        """Execute a specific task using the appropriate specialist model"""
        task = self.active_tasks.get(task_id)
        if not task:
            return
        
        try:
            # Update status to running and notify user
            task["status"] = TaskStatus.RUNNING
            task["started_at"] = datetime.utcnow()
            
            # Update database
            await self._update_task_in_db(task["task_id"], {
                "status": TaskStatus.RUNNING,
                "started_at": task["started_at"]
            })
            
            # Send real-time notification
            await self._notify_task_update(task)
            
            model_type = task["assigned_model"]
            
            # Route to appropriate specialist
            if model_type == ModelType.FRONTEND:
                result = await self._execute_frontend_task(task)
            elif model_type == ModelType.BACKEND:
                result = await self._execute_backend_task(task)
            elif model_type == ModelType.DEVOPS:
                result = await self._execute_devops_task(task)
            else:
                result = {"error": f"Unknown model type: {model_type}"}
            
            # Update task with result
            task["status"] = TaskStatus.COMPLETED
            task["completed_at"] = datetime.utcnow()
            task["output_data"] = result
            
            # Update database
            await self._update_task_in_db(task["task_id"], {
                "status": TaskStatus.COMPLETED,
                "completed_at": task["completed_at"],
                "output_data": result,
                "progress_percentage": 100
            })
            
            # Send completion notification
            await self._notify_task_update(task)
            
            # Save AI-generated files to file system and notify about changes
            if "files" in result:
                from app.services.file_manager import file_manager
                for file_info in result["files"]:
                    # Save the generated file
                    await file_manager.save_ai_generated_file(
                        project_id=task["project_id"],
                        file_path=file_info["path"],
                        content=file_info["content"],
                        language=file_info.get("language")
                    )
            
        except Exception as e:
            logger.error(f"Task execution failed for {task_id}: {e}")
            task["status"] = TaskStatus.FAILED
            task["error_message"] = str(e)
    
    async def _execute_frontend_task(self, task: Dict) -> Dict:
        """Execute frontend-specific tasks"""
        task_type = task["task_type"]
        description = task["description"]
        
        if task_type == "generate_component":
            return await self._generate_react_component(description)
        else:
            return {"status": "completed", "message": f"Frontend task '{task_type}' completed", "files": []}
    
    async def _generate_react_component(self, description: str) -> Dict:
        """Generate React component code using multi-provider system"""
        
        messages = [
            {
                "role": "system", 
                "content": "You are a senior React developer who creates high-quality, production-ready components. Always generate complete, working TypeScript React components with proper types and modern best practices."
            },
            {
                "role": "user", 
                "content": f"""Generate a modern React TypeScript component based on this description: {description}

                Requirements:
                - Use TypeScript with proper interfaces
                - Use Tailwind CSS for styling
                - Make it responsive and accessible
                - Follow React best practices
                - Include proper props interface
                - Add basic error handling where appropriate
                - Export as default
                
                Return only the complete component code that can be saved to a .tsx file."""
            }
        ]
        
        # Try using the multi-provider system first
        try:
            result = await ai_provider_manager.generate_completion(
                messages=messages,
                task_type="code_generation",
                max_tokens=2000,
                temperature=0.2,
                required_capabilities=[ModelCapability.CODE_GENERATION, ModelCapability.TEXT_GENERATION]
            )
            
            if result["success"]:
                return {
                    "status": "completed",
                    "files": [
                        {
                            "path": self._generate_component_filename(description),
                            "content": result["content"],
                            "language": "typescript"
                        }
                    ],
                    "message": f"React component generated successfully using {result['provider']} ({result['model']})",
                    "provider_info": {
                        "provider": result["provider"],
                        "model": result["model"],
                        "tokens_used": result["tokens_used"],
                        "cost": result["cost"],
                        "response_time": result["response_time"]
                    }
                }
            else:
                logger.warning(f"Multi-provider system failed: {result['error']}")
                
        except Exception as e:
            logger.error(f"Multi-provider component generation failed: {e}")
        
        # Fallback to legacy OpenAI client if available
        if self.openai_client:
            try:
                response = await self.openai_client.chat.completions.create(
                    model="gpt-4",
                    messages=messages,
                    temperature=0.2,
                    max_tokens=2000
                )
                
                component_code = response.choices[0].message.content.strip()
                
                return {
                    "status": "completed",
                    "files": [
                        {
                            "path": self._generate_component_filename(description),
                            "content": component_code,
                            "language": "typescript"
                        }
                    ],
                    "message": "React component generated successfully (legacy OpenAI)"
                }
                
            except Exception as e:
                logger.error(f"Legacy OpenAI component generation failed: {e}")
        
        # Mock response for development
        return {
            "status": "completed", 
            "files": [
                {
                    "path": "src/components/GeneratedComponent.tsx",
                    "content": f"""// Generated component for: {description}
import React from 'react';

const GeneratedComponent: React.FC = () => {{
  return (
    <div className="p-4 bg-white rounded-lg shadow">
      <h2 className="text-xl font-bold">Generated Component</h2>
      <p>{description}</p>
    </div>
  );
}};

export default GeneratedComponent;""",
                    "language": "typescript"
                }
            ],
            "message": f"Mock React component generated for: {description}"
        }
    
    async def _execute_backend_task(self, task: Dict) -> Dict:
        """Execute backend-specific tasks"""
        task_type = task["task_type"]
        description = task["description"]
        
        if task_type == "create_api":
            return await self._generate_api_endpoints(description)
        elif task_type == "setup_database":
            return await self._generate_database_schema(description)
        else:
            return {"status": "completed", "message": f"Backend task '{task_type}' completed", "files": []}
    
    async def _generate_api_endpoints(self, description: str) -> Dict:
        """Generate API endpoint code"""
        # Mock implementation for now
        return {
            "status": "completed",
            "files": [
                {
                    "path": "backend/api/generated_endpoints.py",
                    "content": f"# Generated API endpoints for: {description}\nfrom fastapi import APIRouter\n\nrouter = APIRouter()\n\n@router.get('/generated')\nasync def get_generated():\n    return {{'message': 'Generated endpoint for: {description}'}}\n",
                    "language": "python"
                }
            ],
            "message": f"API endpoints generated for: {description}"
        }
    
    async def _generate_database_schema(self, description: str) -> Dict:
        """Generate database schema"""
        # Mock implementation for now  
        return {
            "status": "completed",
            "files": [
                {
                    "path": "backend/models/generated_models.py",
                    "content": f"# Generated database models for: {description}\nfrom sqlalchemy import Column, Integer, String, DateTime\nfrom app.models.database import Base\n\nclass GeneratedModel(Base):\n    __tablename__ = 'generated_table'\n    \n    id = Column(Integer, primary_key=True)\n    name = Column(String(100), nullable=False)\n    created_at = Column(DateTime)\n",
                    "language": "python"
                }
            ],
            "message": f"Database schema generated for: {description}"
        }
    
    async def _execute_devops_task(self, task: Dict) -> Dict:
        """Execute DevOps-specific tasks"""
        task_type = task["task_type"]
        description = task["description"]
        
        return {
            "status": "completed",
            "files": [],
            "message": f"DevOps task '{task_type}' completed: {description}"
        }
    
    def _generate_component_filename(self, description: str) -> str:
        """Generate appropriate filename for a React component"""
        # Simple logic to extract component name from description
        words = description.split()
        if "header" in description.lower():
            return "src/components/Header.tsx"
        elif "dashboard" in description.lower():
            return "src/components/Dashboard.tsx"
        elif "student" in description.lower():
            return "src/components/StudentManager.tsx"
        else:
            return "src/components/GeneratedComponent.tsx"
    
    async def get_task_status(self, task_id: str) -> Optional[Dict]:
        """Get the status of a specific task"""
        return self.active_tasks.get(task_id)
    
    async def get_all_active_tasks(self) -> List[Dict]:
        """Get all active tasks"""
        return list(self.active_tasks.values())
    
    async def cancel_task(self, task_id: str) -> bool:
        """Cancel a specific task"""
        if task_id in self.active_tasks:
            task = self.active_tasks[task_id]
            if task["status"] in [TaskStatus.QUEUED, TaskStatus.RUNNING]:
                task["status"] = TaskStatus.CANCELLED
                await self._notify_task_update(task)
                return True
        return False
    
    async def _notify_task_update(self, task: Dict):
        """Send real-time task update notification via WebSocket"""
        try:
            # Import here to avoid circular imports
            from app.api.websockets import notify_task_update
            await notify_task_update(task["user_id"], {
                "task_id": task["task_id"],
                "status": task["status"],
                "assigned_model": task["assigned_model"],
                "description": task["description"],
                "progress_message": self._get_progress_message(task),
                "started_at": task.get("started_at"),
                "completed_at": task.get("completed_at"),
                "output_data": task.get("output_data")
            })
        except Exception as e:
            logger.error(f"Failed to send task update notification: {e}")
    
    async def _notify_file_change(self, user_id: str, file_path: str, change_type: str):
        """Send file change notification via WebSocket"""
        try:
            from app.api.websockets import notify_file_change
            await notify_file_change(user_id, file_path, change_type)
        except Exception as e:
            logger.error(f"Failed to send file change notification: {e}")
    
    def _get_progress_message(self, task: Dict) -> str:
        """Generate user-friendly progress message for task"""
        status = task["status"]
        model = task["assigned_model"]
        task_type = task["task_type"]
        
        model_names = {
            "frontend": "Frontend AI",
            "backend": "Backend AI", 
            "devops": "DevOps AI",
            "coordinator": "AI Coordinator"
        }
        
        model_name = model_names.get(model, "AI Model")
        
        if status == TaskStatus.QUEUED:
            return f"{model_name} received your {task_type} request and added it to the queue"
        elif status == TaskStatus.RUNNING:
            return f"{model_name} is working on your {task_type} task"
        elif status == TaskStatus.COMPLETED:
            return f"{model_name} completed your {task_type} task successfully"
        elif status == TaskStatus.FAILED:
            return f"{model_name} encountered an issue with your {task_type} task"
        elif status == TaskStatus.CANCELLED:
            return f"Task cancelled: {task_type}"
        else:
            return f"{model_name}: {status}"
    
    async def _update_task_in_db(self, task_id: str, update_data: Dict):
        """Update task status in database"""
        try:
            db = next(get_db())
            db_task = db.query(AITask).filter(AITask.id == task_id).first()
            if db_task:
                for key, value in update_data.items():
                    setattr(db_task, key, value)
                db.commit()
        except Exception as e:
            logger.error(f"Failed to update task in database: {e}")
    
    async def get_tasks_from_db(self, user_id: str, project_id: str = None) -> List[Dict]:
        """Retrieve tasks from database"""
        try:
            db = next(get_db())
            query = db.query(AITask).filter(AITask.user_id == user_id)
            if project_id:
                query = query.filter(AITask.project_id == project_id)
            
            tasks = query.order_by(AITask.created_at.desc()).all()
            
            return [
                {
                    "task_id": task.id,
                    "task_type": task.task_type,
                    "description": task.description,
                    "status": task.status,
                    "assigned_model": task.assigned_model,
                    "priority": task.priority,
                    "progress_percentage": task.progress_percentage,
                    "input_data": task.input_data,
                    "output_data": task.output_data,
                    "error_message": task.error_message,
                    "created_at": task.created_at,
                    "started_at": task.started_at,
                    "completed_at": task.completed_at,
                    "estimated_completion": task.estimated_completion,
                    "project_id": task.project_id,
                    "user_id": task.user_id
                } for task in tasks
            ]
        except Exception as e:
            logger.error(f"Failed to retrieve tasks from database: {e}")
            return []

# Global coordinator instance
ai_coordinator = AICoordinator()