from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

from app.api.auth import get_current_active_user, User

router = APIRouter()

class CodespaceCreate(BaseModel):
    project_id: str
    name: Optional[str] = None

class Codespace(BaseModel):
    id: str
    project_id: str
    name: str
    owner: str
    status: str
    created_at: datetime
    last_accessed: datetime
    resources: dict

# Mock codespaces database
mock_codespaces = {
    "cs-001": {
        "id": "cs-001",
        "project_id": "school-management-app",
        "name": "Main Codespace",
        "owner": "utkarsh",
        "status": "running",
        "created_at": "2024-01-15T10:30:00Z",
        "last_accessed": "2024-01-19T13:45:00Z",
        "resources": {
            "cpu": "2 cores",
            "memory": "4GB",
            "storage": "20GB"
        }
    }
}

@router.get("/", response_model=List[Codespace])
async def get_codespaces(current_user: User = Depends(get_current_active_user)):
    """Get all codespaces for the current user"""
    user_codespaces = [
        codespace for codespace in mock_codespaces.values()
        if codespace["owner"] == current_user.username
    ]
    return user_codespaces

@router.post("/", response_model=Codespace)
async def create_codespace(
    codespace_data: CodespaceCreate,
    current_user: User = Depends(get_current_active_user)
):
    """Create a new codespace"""
    import uuid
    from datetime import datetime
    
    codespace_id = str(uuid.uuid4())[:8]
    now = datetime.utcnow().isoformat() + "Z"
    
    new_codespace = {
        "id": f"cs-{codespace_id}",
        "project_id": codespace_data.project_id,
        "name": codespace_data.name or f"Codespace {codespace_id}",
        "owner": current_user.username,
        "status": "starting",
        "created_at": now,
        "last_accessed": now,
        "resources": {
            "cpu": "2 cores",
            "memory": "4GB", 
            "storage": "20GB"
        }
    }
    
    mock_codespaces[new_codespace["id"]] = new_codespace
    return new_codespace

@router.get("/{codespace_id}", response_model=Codespace)
async def get_codespace(
    codespace_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """Get a specific codespace"""
    if codespace_id not in mock_codespaces:
        raise HTTPException(status_code=404, detail="Codespace not found")
    
    codespace = mock_codespaces[codespace_id]
    if codespace["owner"] != current_user.username:
        raise HTTPException(status_code=403, detail="Not authorized to access this codespace")
    
    return codespace

@router.post("/{codespace_id}/start")
async def start_codespace(
    codespace_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """Start a codespace"""
    if codespace_id not in mock_codespaces:
        raise HTTPException(status_code=404, detail="Codespace not found")
    
    codespace = mock_codespaces[codespace_id]
    if codespace["owner"] != current_user.username:
        raise HTTPException(status_code=403, detail="Not authorized to control this codespace")
    
    mock_codespaces[codespace_id]["status"] = "running"
    mock_codespaces[codespace_id]["last_accessed"] = datetime.utcnow().isoformat() + "Z"
    
    return {"message": "Codespace started successfully", "status": "running"}

@router.post("/{codespace_id}/stop")
async def stop_codespace(
    codespace_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """Stop a codespace"""
    if codespace_id not in mock_codespaces:
        raise HTTPException(status_code=404, detail="Codespace not found")
    
    codespace = mock_codespaces[codespace_id]
    if codespace["owner"] != current_user.username:
        raise HTTPException(status_code=403, detail="Not authorized to control this codespace")
    
    mock_codespaces[codespace_id]["status"] = "stopped"
    
    return {"message": "Codespace stopped successfully", "status": "stopped"}

@router.delete("/{codespace_id}")
async def delete_codespace(
    codespace_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """Delete a codespace"""
    if codespace_id not in mock_codespaces:
        raise HTTPException(status_code=404, detail="Codespace not found")
    
    codespace = mock_codespaces[codespace_id]
    if codespace["owner"] != current_user.username:
        raise HTTPException(status_code=403, detail="Not authorized to delete this codespace")
    
    del mock_codespaces[codespace_id]
    return {"message": "Codespace deleted successfully"}

@router.get("/{codespace_id}/terminal")
async def get_terminal_session(
    codespace_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """Get terminal session info"""
    if codespace_id not in mock_codespaces:
        raise HTTPException(status_code=404, detail="Codespace not found")
    
    codespace = mock_codespaces[codespace_id]
    if codespace["owner"] != current_user.username:
        raise HTTPException(status_code=403, detail="Not authorized to access this codespace")
    
    return {
        "terminal_url": f"ws://localhost:8000/ws/codespaces/{codespace_id}/terminal",
        "status": "ready"
    }

@router.get("/{codespace_id}/stats")
async def get_codespace_stats(
    codespace_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """Get codespace resource usage stats"""
    if codespace_id not in mock_codespaces:
        raise HTTPException(status_code=404, detail="Codespace not found")
    
    codespace = mock_codespaces[codespace_id]
    if codespace["owner"] != current_user.username:
        raise HTTPException(status_code=403, detail="Not authorized to access this codespace")
    
    return {
        "cpu_usage": 15.2,
        "memory_usage": 2.1,
        "memory_total": 4.0,
        "disk_usage": 5.3,
        "disk_total": 20.0,
        "network_in": 1.2,
        "network_out": 0.8
    }