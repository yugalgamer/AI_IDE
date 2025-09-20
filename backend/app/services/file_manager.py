import os
import asyncio
import hashlib
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session
from app.models.database import ProjectFile, Project
from app.db.connection import get_db

logger = logging.getLogger(__name__)

class FileManager:
    """Manages project files and integrates with AI-generated content"""
    
    def __init__(self, base_codespace_path: str = "/tmp/vedx-codespaces"):
        self.base_path = Path(base_codespace_path)
        self.base_path.mkdir(exist_ok=True)
        self.file_watchers: Dict[str, Any] = {}
    
    async def create_project_structure(self, project_id: str, template: str = "blank") -> bool:
        """Create initial project structure based on template"""
        try:
            project_path = self.base_path / project_id
            project_path.mkdir(exist_ok=True)
            
            # Create template-based structure
            if template == "react-fastapi":
                await self._create_react_fastapi_template(project_path)
            elif template == "nextjs":
                await self._create_nextjs_template(project_path)
            elif template == "python-api":
                await self._create_python_api_template(project_path)
            else:
                await self._create_blank_template(project_path)
            
            logger.info(f"Created project structure for {project_id} with template {template}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create project structure: {e}")
            return False
    
    async def _create_react_fastapi_template(self, project_path: Path):
        """Create React + FastAPI project template"""
        # Frontend structure
        frontend_path = project_path / "frontend"
        frontend_path.mkdir(exist_ok=True)
        
        (frontend_path / "src").mkdir(exist_ok=True)
        (frontend_path / "src" / "components").mkdir(exist_ok=True)
        (frontend_path / "src" / "pages").mkdir(exist_ok=True)
        (frontend_path / "public").mkdir(exist_ok=True)
        
        # Backend structure
        backend_path = project_path / "backend"
        backend_path.mkdir(exist_ok=True)
        
        (backend_path / "app").mkdir(exist_ok=True)
        (backend_path / "app" / "api").mkdir(exist_ok=True)
        (backend_path / "app" / "models").mkdir(exist_ok=True)
        (backend_path / "app" / "services").mkdir(exist_ok=True)
        
        # Create initial files
        await self._create_initial_files(project_path, "react-fastapi")
    
    async def _create_nextjs_template(self, project_path: Path):
        """Create Next.js project template"""
        (project_path / "pages").mkdir(exist_ok=True)
        (project_path / "components").mkdir(exist_ok=True)
        (project_path / "styles").mkdir(exist_ok=True)
        (project_path / "public").mkdir(exist_ok=True)
        
        await self._create_initial_files(project_path, "nextjs")
    
    async def _create_python_api_template(self, project_path: Path):
        """Create Python API project template"""
        (project_path / "app").mkdir(exist_ok=True)
        (project_path / "app" / "api").mkdir(exist_ok=True)
        (project_path / "app" / "models").mkdir(exist_ok=True)
        (project_path / "app" / "services").mkdir(exist_ok=True)
        (project_path / "tests").mkdir(exist_ok=True)
        
        await self._create_initial_files(project_path, "python-api")
    
    async def _create_blank_template(self, project_path: Path):
        """Create blank project template"""
        (project_path / "src").mkdir(exist_ok=True)
        await self._create_initial_files(project_path, "blank")
    
    async def _create_initial_files(self, project_path: Path, template: str):
        """Create initial files based on template"""
        template_files = {
            "react-fastapi": {
                "README.md": f"# {project_path.name}\n\nA React + FastAPI application built with Vedx AI IDE.\n",
                "frontend/package.json": '''{\n  "name": "''' + project_path.name + '''",\n  "version": "1.0.0",\n  "dependencies": {\n    "react": "^18.2.0",\n    "react-dom": "^18.2.0"\n  }\n}''',
                "frontend/src/App.tsx": '''import React from 'react';\n\nfunction App() {\n  return (\n    <div className="min-h-screen bg-gray-100">\n      <h1 className="text-3xl font-bold text-center py-8">''' + project_path.name.replace('-', ' ').title() + '''</h1>\n    </div>\n  );\n}\n\nexport default App;''',
                "backend/requirements.txt": "fastapi==0.104.1\nuvicorn==0.24.0\npython-multipart==0.0.6\n",
                "backend/main.py": '''from fastapi import FastAPI\n\napp = FastAPI(title="''' + project_path.name + '''")\n\n@app.get("/")\nasync def root():\n    return {"message": "Hello from ''' + project_path.name + '''!"}\n''',
                ".gitignore": "node_modules/\n__pycache__/\n.env\n*.pyc\n.DS_Store\n"
            },
            "nextjs": {
                "README.md": f"# {project_path.name}\n\nA Next.js application built with Vedx AI IDE.\n",
                "package.json": '''{\n  "name": "''' + project_path.name + '''",\n  "version": "1.0.0",\n  "dependencies": {\n    "next": "^14.0.0",\n    "react": "^18.2.0",\n    "react-dom": "^18.2.0"\n  }\n}''',
                "pages/index.tsx": '''import React from 'react';\n\nexport default function Home() {\n  return (\n    <div className="min-h-screen bg-gray-100">\n      <h1 className="text-3xl font-bold text-center py-8">''' + project_path.name.replace('-', ' ').title() + '''</h1>\n    </div>\n  );\n}''',
            },
            "python-api": {
                "README.md": f"# {project_path.name}\n\nA Python API built with Vedx AI IDE.\n",
                "requirements.txt": "fastapi==0.104.1\nuvicorn==0.24.0\n",
                "main.py": '''from fastapi import FastAPI\n\napp = FastAPI(title="''' + project_path.name + '''")\n\n@app.get("/")\nasync def root():\n    return {"message": "Hello from ''' + project_path.name + '''!"}\n''',
            },
            "blank": {
                "README.md": f"# {project_path.name}\n\nA project built with Vedx AI IDE.\n",
            }
        }
        
        files_to_create = template_files.get(template, template_files["blank"])
        
        for file_path, content in files_to_create.items():
            full_path = project_path / file_path
            full_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write file
            full_path.write_text(content, encoding='utf-8')
            
            # Save to database
            await self._save_file_to_db(project_path.name, file_path, content)
    
    async def save_ai_generated_file(self, project_id: str, file_path: str, content: str, language: str = None) -> bool:
        """Save AI-generated file to project"""
        try:
            project_path = self.base_path / project_id
            full_file_path = project_path / file_path
            
            # Ensure directory exists
            full_file_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write file
            full_file_path.write_text(content, encoding='utf-8')
            
            # Save to database
            await self._save_file_to_db(project_id, file_path, content, language)
            
            # Notify clients of file change
            await self._notify_file_change(project_id, file_path, "created")
            
            logger.info(f"Saved AI-generated file: {project_id}/{file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save AI-generated file: {e}")
            return False
    
    async def get_file_content(self, project_id: str, file_path: str) -> Optional[Dict]:
        """Get content of a specific file"""
        try:
            # First try to get from database
            db = next(get_db())
            db_file = db.query(ProjectFile).filter(
                ProjectFile.project_id == project_id,
                ProjectFile.file_path == file_path
            ).first()
            
            if db_file:
                return {
                    "content": db_file.content,
                    "path": file_path,
                    "language": db_file.language,
                    "size": db_file.size_bytes,
                    "updated_at": db_file.updated_at.isoformat() if db_file.updated_at else None
                }
            
            # Fallback to file system
            project_path = self.base_path / project_id
            full_file_path = project_path / file_path
            
            if full_file_path.exists() and full_file_path.is_file():
                content = full_file_path.read_text(encoding='utf-8')
                return {
                    "content": content,
                    "path": file_path,
                    "size": len(content.encode('utf-8'))
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get file content: {e}")
            return None
    
    async def get_project_files(self, project_id: str, path: str = "") -> List[Dict]:
        """Get list of files in project directory"""
        try:
            # Get from database first
            db = next(get_db())
            if path:
                db_files = db.query(ProjectFile).filter(
                    ProjectFile.project_id == project_id,
                    ProjectFile.file_path.startswith(path)
                ).all()
            else:
                db_files = db.query(ProjectFile).filter(
                    ProjectFile.project_id == project_id
                ).all()
            
            files = []
            directories = set()
            
            for db_file in db_files:
                file_path = db_file.file_path
                
                # If looking at a subdirectory, adjust the path
                if path and file_path.startswith(path + "/"):
                    relative_path = file_path[len(path) + 1:]
                elif path and path != "":
                    continue
                else:
                    relative_path = file_path
                
                # Check if this is a direct child or in a subdirectory
                if "/" in relative_path:
                    # This is in a subdirectory
                    dir_name = relative_path.split("/")[0]
                    if dir_name not in directories:
                        directories.add(dir_name)
                        files.append({
                            "name": dir_name,
                            "type": "folder",
                            "path": f"{path}/{dir_name}" if path else dir_name
                        })
                else:
                    # This is a direct file
                    files.append({
                        "name": db_file.file_name,
                        "type": "file",
                        "path": file_path,
                        "language": db_file.language,
                        "size": db_file.size_bytes,
                        "updated_at": db_file.updated_at.isoformat() if db_file.updated_at else None
                    })
            
            return sorted(files, key=lambda x: (x["type"] == "file", x["name"]))
            
        except Exception as e:
            logger.error(f"Failed to get project files: {e}")
            return []
    
    async def update_file_content(self, project_id: str, file_path: str, content: str) -> bool:
        """Update existing file content"""
        try:
            project_path = self.base_path / project_id
            full_file_path = project_path / file_path
            
            # Write to file system
            full_file_path.parent.mkdir(parents=True, exist_ok=True)
            full_file_path.write_text(content, encoding='utf-8')
            
            # Update database
            await self._update_file_in_db(project_id, file_path, content)
            
            # Notify clients of file change
            await self._notify_file_change(project_id, file_path, "updated")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to update file content: {e}")
            return False
    
    async def delete_file(self, project_id: str, file_path: str) -> bool:
        """Delete a file"""
        try:
            # Remove from file system
            project_path = self.base_path / project_id
            full_file_path = project_path / file_path
            
            if full_file_path.exists():
                full_file_path.unlink()
            
            # Remove from database
            db = next(get_db())
            db_file = db.query(ProjectFile).filter(
                ProjectFile.project_id == project_id,
                ProjectFile.file_path == file_path
            ).first()
            
            if db_file:
                db.delete(db_file)
                db.commit()
            
            # Notify clients of file deletion
            await self._notify_file_change(project_id, file_path, "deleted")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete file: {e}")
            return False
    
    async def _save_file_to_db(self, project_id: str, file_path: str, content: str, language: str = None):
        """Save file metadata and content to database"""
        try:
            db = next(get_db())
            
            # Calculate file hash
            content_hash = hashlib.sha256(content.encode('utf-8')).hexdigest()
            file_name = Path(file_path).name
            size_bytes = len(content.encode('utf-8'))
            
            # Detect language from file extension
            if not language:
                language = self._detect_language(file_path)
            
            # Check if file exists
            existing_file = db.query(ProjectFile).filter(
                ProjectFile.project_id == project_id,
                ProjectFile.file_path == file_path
            ).first()
            
            if existing_file:
                # Update existing file
                existing_file.content = content
                existing_file.content_hash = content_hash
                existing_file.size_bytes = size_bytes
                existing_file.language = language
            else:
                # Create new file
                new_file = ProjectFile(
                    project_id=project_id,
                    file_path=file_path,
                    file_name=file_name,
                    file_type=Path(file_path).suffix.lstrip('.') or 'text',
                    content=content,
                    content_hash=content_hash,
                    size_bytes=size_bytes,
                    language=language
                )
                db.add(new_file)
            
            db.commit()
            
        except Exception as e:
            logger.error(f"Failed to save file to database: {e}")
    
    async def _update_file_in_db(self, project_id: str, file_path: str, content: str):
        """Update existing file in database"""
        await self._save_file_to_db(project_id, file_path, content)
    
    def _detect_language(self, file_path: str) -> str:
        """Detect programming language from file extension"""
        ext_map = {
            '.py': 'python',
            '.js': 'javascript',
            '.jsx': 'javascript',
            '.ts': 'typescript',
            '.tsx': 'typescript',
            '.html': 'html',
            '.css': 'css',
            '.scss': 'scss',
            '.json': 'json',
            '.md': 'markdown',
            '.yml': 'yaml',
            '.yaml': 'yaml',
            '.dockerfile': 'dockerfile',
            '.sql': 'sql',
            '.go': 'go',
            '.rs': 'rust',
            '.java': 'java',
            '.cpp': 'cpp',
            '.c': 'c',
            '.php': 'php',
        }
        
        ext = Path(file_path).suffix.lower()
        return ext_map.get(ext, 'text')
    
    async def _notify_file_change(self, project_id: str, file_path: str, change_type: str):
        """Send file change notification via WebSocket"""
        try:
            from app.api.websockets import manager
            await manager.broadcast_to_type({
                "type": "file_change",
                "project_id": project_id,
                "file_path": file_path,
                "change_type": change_type,
                "timestamp": datetime.utcnow().isoformat()
            }, "notifications")
        except Exception as e:
            logger.error(f"Failed to send file change notification: {e}")

# Global file manager instance
file_manager = FileManager()