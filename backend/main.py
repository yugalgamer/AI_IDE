from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from app.api import auth, projects, codespaces, ai_models, ai_providers, websockets
from app.core.config import settings

# Create FastAPI app
app = FastAPI(
    title="Vedx AI IDE Backend",
    description="Backend API for the Vedx AI IDE - Web-based AI IDE with cooperative multi-model architecture",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],  # Frontend URLs
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(projects.router, prefix="/api/projects", tags=["Projects"])
app.include_router(codespaces.router, prefix="/api/codespaces", tags=["Codespaces"])
app.include_router(ai_models.router, prefix="/api/ai", tags=["AI Models"])
app.include_router(ai_providers.router, prefix="/api/ai-providers", tags=["AI Providers"])
app.include_router(websockets.router, prefix="", tags=["WebSockets"])

@app.get("/")
async def root():
    return {
        "message": "Vedx AI IDE Backend",
        "version": "1.0.0",
        "description": "Web-based AI IDE with cooperative multi-model architecture",
        "docs": "/api/docs"
    }

@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "message": "Vedx AI IDE Backend is running",
        "version": "1.0.0"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )