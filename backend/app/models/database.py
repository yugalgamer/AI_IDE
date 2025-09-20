from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, JSON, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import uuid

Base = declarative_base()

def generate_uuid():
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = "users"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    full_name = Column(String(100), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_admin = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    projects = relationship("Project", back_populates="owner", cascade="all, delete-orphan")
    codespaces = relationship("Codespace", back_populates="owner", cascade="all, delete-orphan")
    ai_tasks = relationship("AITask", back_populates="user", cascade="all, delete-orphan")

class Project(Base):
    __tablename__ = "projects"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    template = Column(String(50), default="blank")
    status = Column(String(20), default="active")  # active, archived, deleted
    owner_id = Column(String, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Project-specific settings
    settings = Column(JSON, default=dict)
    
    # Relationships
    owner = relationship("User", back_populates="projects")
    codespaces = relationship("Codespace", back_populates="project", cascade="all, delete-orphan")
    ai_tasks = relationship("AITask", back_populates="project", cascade="all, delete-orphan")
    files = relationship("ProjectFile", back_populates="project", cascade="all, delete-orphan")

class Codespace(Base):
    __tablename__ = "codespaces"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String(100), nullable=False)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)
    owner_id = Column(String, ForeignKey("users.id"), nullable=False)
    
    # Container info
    container_id = Column(String(100))
    container_status = Column(String(20), default="stopped")  # starting, running, stopped, error
    image_name = Column(String(100), default="vedx-codespace:latest")
    
    # Resource allocation
    cpu_limit = Column(Float, default=2.0)  # CPU cores
    memory_limit = Column(Integer, default=4096)  # MB
    storage_limit = Column(Integer, default=20480)  # MB
    
    # Access info
    port_mappings = Column(JSON, default=dict)  # {internal_port: external_port}
    environment_vars = Column(JSON, default=dict)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_accessed = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    project = relationship("Project", back_populates="codespaces")
    owner = relationship("User", back_populates="codespaces")

class AITask(Base):
    __tablename__ = "ai_tasks"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    task_type = Column(String(50), nullable=False)  # generate_component, create_api, etc.
    description = Column(Text, nullable=False)
    status = Column(String(20), default="queued")  # queued, running, completed, failed, cancelled
    priority = Column(Integer, default=5)  # 1-10, 10 is highest
    
    # Model assignment
    assigned_model = Column(String(50))  # frontend, backend, devops, coordinator
    model_instance_id = Column(String(100))  # specific model instance
    
    # Task data
    input_data = Column(JSON, default=dict)
    output_data = Column(JSON, default=dict)
    error_message = Column(Text)
    
    # Progress tracking
    progress_percentage = Column(Integer, default=0)
    estimated_completion = Column(DateTime(timezone=True))
    
    # Relationships
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    
    # Relationships
    project = relationship("Project", back_populates="ai_tasks")
    user = relationship("User", back_populates="ai_tasks")

class ProjectFile(Base):
    __tablename__ = "project_files"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)
    file_path = Column(String(500), nullable=False)  # relative path from project root
    file_name = Column(String(255), nullable=False)
    file_type = Column(String(50))  # file extension
    
    # Content
    content = Column(Text)
    content_hash = Column(String(64))  # SHA-256 hash for change detection
    size_bytes = Column(Integer, default=0)
    
    # Metadata
    language = Column(String(50))  # programming language detected
    encoding = Column(String(20), default="utf-8")
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    project = relationship("Project", back_populates="files")

class AIModel(Base):
    __tablename__ = "ai_models"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String(100), nullable=False)
    model_type = Column(String(50), nullable=False)  # frontend, backend, devops, coordinator
    provider = Column(String(50), nullable=False)  # openai, anthropic, local
    model_name = Column(String(100), nullable=False)  # gpt-4, claude-3, etc.
    
    # Configuration
    api_key_name = Column(String(100))  # environment variable name
    max_tokens = Column(Integer, default=4000)
    temperature = Column(Float, default=0.7)
    
    # Capabilities
    capabilities = Column(JSON, default=list)
    
    # Status
    is_active = Column(Boolean, default=True)
    current_load = Column(Integer, default=0)  # current number of tasks
    max_concurrent_tasks = Column(Integer, default=5)
    
    # Performance metrics
    average_response_time = Column(Float)  # seconds
    success_rate = Column(Float, default=1.0)  # 0.0 - 1.0
    total_tasks_completed = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    last_health_check = Column(DateTime(timezone=True), server_default=func.now())

class SystemMetrics(Base):
    __tablename__ = "system_metrics"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    metric_type = Column(String(50), nullable=False)  # cpu, memory, disk, network, etc.
    metric_name = Column(String(100), nullable=False)
    metric_value = Column(Float, nullable=False)
    unit = Column(String(20))  # %, MB, GB, requests/sec, etc.
    
    # Context
    source_type = Column(String(50))  # system, codespace, ai_model
    source_id = Column(String(100))  # specific instance ID
    
    # Timestamp
    recorded_at = Column(DateTime(timezone=True), server_default=func.now())

# Indexes for better performance
from sqlalchemy import Index

# User indexes
Index('idx_user_username', User.username)
Index('idx_user_email', User.email)

# Project indexes
Index('idx_project_owner', Project.owner_id)
Index('idx_project_status', Project.status)

# Codespace indexes
Index('idx_codespace_owner', Codespace.owner_id)
Index('idx_codespace_project', Codespace.project_id)
Index('idx_codespace_status', Codespace.container_status)

# AI Task indexes
Index('idx_aitask_user', AITask.user_id)
Index('idx_aitask_project', AITask.project_id)
Index('idx_aitask_status', AITask.status)
Index('idx_aitask_assigned_model', AITask.assigned_model)
Index('idx_aitask_priority', AITask.priority)

# File indexes
Index('idx_projectfile_project', ProjectFile.project_id)
Index('idx_projectfile_path', ProjectFile.file_path)

# Metrics indexes
Index('idx_metrics_type_name', SystemMetrics.metric_type, SystemMetrics.metric_name)
Index('idx_metrics_recorded_at', SystemMetrics.recorded_at)
Index('idx_metrics_source', SystemMetrics.source_type, SystemMetrics.source_id)