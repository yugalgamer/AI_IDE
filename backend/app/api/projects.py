from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

from app.api.auth import get_current_active_user, User

class FileCreate(BaseModel):
    path: str
    content: str

class FileUpdate(BaseModel):
    content: str

router = APIRouter()

class ProjectCreate(BaseModel):
    name: str
    description: str
    template: Optional[str] = "blank"

class Project(BaseModel):
    id: str
    name: str
    description: str
    template: str
    owner: str
    created_at: datetime
    updated_at: datetime
    status: str

# Mock projects database
mock_projects = {
    "school-management-app": {
        "id": "school-management-app",
        "name": "School Management System",
        "description": "A comprehensive school management system",
        "template": "react-fastapi",
        "owner": "utkarsh",
        "created_at": "2024-01-15T10:30:00Z",
        "updated_at": "2024-01-19T13:45:00Z",
        "status": "active"
    }
}

@router.get("/", response_model=List[Project])
async def get_projects(current_user: User = Depends(get_current_active_user)):
    """Get all projects for the current user"""
    user_projects = [
        project for project in mock_projects.values() 
        if project["owner"] == current_user.username
    ]
    return user_projects

@router.post("/", response_model=Project)
async def create_project(
    project_data: ProjectCreate,
    current_user: User = Depends(get_current_active_user)
):
    """Create a new project"""
    import uuid
    from datetime import datetime
    
    project_id = str(uuid.uuid4())
    now = datetime.utcnow().isoformat() + "Z"
    
    new_project = {
        "id": project_id,
        "name": project_data.name,
        "description": project_data.description,
        "template": project_data.template,
        "owner": current_user.username,
        "created_at": now,
        "updated_at": now,
        "status": "active"
    }
    
    mock_projects[project_id] = new_project
    return new_project

@router.get("/{project_id}", response_model=Project)
async def get_project(
    project_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """Get a specific project"""
    if project_id not in mock_projects:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project = mock_projects[project_id]
    if project["owner"] != current_user.username:
        raise HTTPException(status_code=403, detail="Not authorized to access this project")
    
    return project

@router.delete("/{project_id}")
async def delete_project(
    project_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """Delete a project"""
    if project_id not in mock_projects:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project = mock_projects[project_id]
    if project["owner"] != current_user.username:
        raise HTTPException(status_code=403, detail="Not authorized to delete this project")
    
    del mock_projects[project_id]
    return {"message": "Project deleted successfully"}

@router.get("/{project_id}/files")
async def get_project_files(
    project_id: str,
    path: str = "",
    current_user: User = Depends(get_current_active_user)
):
    """Get files in a project directory"""
    if project_id not in mock_projects:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project = mock_projects[project_id]
    if project["owner"] != current_user.username:
        raise HTTPException(status_code=403, detail="Not authorized to access this project")
    
    # Use real file manager
    from app.services.file_manager import file_manager
    files = await file_manager.get_project_files(project_id, path)
    
    return {"files": files}

@router.get("/{project_id}/files/{file_path:path}")
async def get_file_content(
    project_id: str,
    file_path: str,
    current_user: User = Depends(get_current_active_user)
):
    """Get content of a specific file"""
    if project_id not in mock_projects:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project = mock_projects[project_id]
    if project["owner"] != current_user.username:
        raise HTTPException(status_code=403, detail="Not authorized to access this project")
    
    # Use real file manager
    from app.services.file_manager import file_manager
    file_data = await file_manager.get_file_content(project_id, file_path)
    
    if not file_data:
        raise HTTPException(status_code=404, detail="File not found")
    
    return file_data

@router.post("/{project_id}/files")
async def create_file(
    project_id: str,
    file_data: FileCreate,
    current_user: User = Depends(get_current_active_user)
):
    """Create a new file in the project"""
    if project_id not in mock_projects:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project = mock_projects[project_id]
    if project["owner"] != current_user.username:
        raise HTTPException(status_code=403, detail="Not authorized to modify this project")
    
    from app.services.file_manager import file_manager
    success = await file_manager.save_ai_generated_file(
        project_id=project_id,
        file_path=file_data.path,
        content=file_data.content
    )
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to create file")
    
    return {"message": "File created successfully", "path": file_data.path}

@router.put("/{project_id}/files/{file_path:path}")
async def update_file(
    project_id: str,
    file_path: str,
    file_data: FileUpdate,
    current_user: User = Depends(get_current_active_user)
):
    """Update an existing file"""
    if project_id not in mock_projects:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project = mock_projects[project_id]
    if project["owner"] != current_user.username:
        raise HTTPException(status_code=403, detail="Not authorized to modify this project")
    
    from app.services.file_manager import file_manager
    success = await file_manager.update_file_content(
        project_id=project_id,
        file_path=file_path,
        content=file_data.content
    )
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to update file")
    
    return {"message": "File updated successfully", "path": file_path}

@router.delete("/{project_id}/files/{file_path:path}")
async def delete_file(
    project_id: str,
    file_path: str,
    current_user: User = Depends(get_current_active_user)
):
    """Delete a file from the project"""
    if project_id not in mock_projects:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project = mock_projects[project_id]
    if project["owner"] != current_user.username:
        raise HTTPException(status_code=403, detail="Not authorized to modify this project")
    
    from app.services.file_manager import file_manager
    success = await file_manager.delete_file(
        project_id=project_id,
        file_path=file_path
    )
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete file")
    
    return {"message": "File deleted successfully", "path": file_path}
