from pydantic_settings import BaseSettings
from typing import List, Optional
import os

class Settings(BaseSettings):
    # API Settings
    api_v1_str: str = "/api/v1"
    secret_key: str = "vedx-ai-ide-super-secret-key-change-in-production"
    access_token_expire_minutes: int = 60 * 24 * 8  # 8 days
    
    # Database Settings
    database_url: str = "sqlite:///./vedx.db"  # Default to SQLite for development
    postgres_server: Optional[str] = None
    postgres_user: Optional[str] = None
    postgres_password: Optional[str] = None
    postgres_db: Optional[str] = None
    
    # Redis Settings
    redis_url: str = "redis://localhost:6379"
    
    # AI Model Settings
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    google_api_key: Optional[str] = None
    
    # Codespace Settings
    codespace_base_path: str = "/tmp/vedx-codespaces"
    max_codespaces_per_user: int = 5
    codespace_timeout_minutes: int = 60
    
    # CORS Settings
    backend_cors_origins: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:8080",
    ]
    
    # Security Settings
    algorithm: str = "HS256"
    
    # Development Settings
    debug: bool = True
    testing: bool = False
    
    class Config:
        env_file = ".env"
        case_sensitive = True
    
    @property
    def database_url_sync(self) -> str:
        if self.postgres_server:
            return f"postgresql://{self.postgres_user}:{self.postgres_password}@{self.postgres_server}/{self.postgres_db}"
        return self.database_url
    
    @property
    def database_url_async(self) -> str:
        if self.postgres_server:
            return f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}@{self.postgres_server}/{self.postgres_db}"
        return self.database_url.replace("sqlite:///", "sqlite+aiosqlite:///")

settings = Settings()