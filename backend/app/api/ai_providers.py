from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime

from app.api.auth import get_current_active_user, User
from app.services.ai_provider_manager import (
    ai_provider_manager, 
    ProviderType, 
    ProviderConfig, 
    ModelCapability,
    ProviderModel
)

router = APIRouter()

class ProviderConfigRequest(BaseModel):
    provider_type: ProviderType
    name: str
    api_key: str
    base_url: Optional[str] = None
    priority: int = 5
    max_requests_per_minute: int = 60
    max_tokens_per_minute: int = 100000
    timeout_seconds: int = 30
    enabled: bool = True

class ProviderStatusResponse(BaseModel):
    provider_type: str
    name: str
    status: str
    enabled: bool
    priority: int
    health_status: str
    total_requests: int
    successful_requests: int
    average_response_time: float
    total_cost: float
    last_check: Optional[datetime]
    consecutive_failures: int

class ModelResponse(BaseModel):
    name: str
    provider: str
    capabilities: List[str]
    cost_per_1k_tokens: float
    max_tokens: int
    context_window: int
    speed_score: int
    quality_score: int
    availability_score: int

class TestRequest(BaseModel):
    message: str = "Hello, this is a test message."
    max_tokens: int = 100
    temperature: float = 0.5

@router.get("/providers", response_model=List[ProviderStatusResponse])
async def get_all_providers(current_user: User = Depends(get_current_active_user)):
    """Get status of all AI providers"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    stats = ai_provider_manager.get_provider_stats()
    providers = []
    
    for provider_type, provider_config in ai_provider_manager.providers.items():
        provider_stats = stats['providers'].get(provider_type.value, {})
        
        providers.append(ProviderStatusResponse(
            provider_type=provider_type.value,
            name=provider_config.name,
            status="active" if provider_config.enabled else "disabled",
            enabled=provider_config.enabled,
            priority=provider_config.priority,
            health_status=provider_stats.get('health_status', 'unknown'),
            total_requests=provider_stats.get('total_requests', 0),
            successful_requests=provider_stats.get('successful_requests', 0),
            average_response_time=provider_stats.get('average_response_time', 0),
            total_cost=provider_stats.get('total_cost', 0),
            last_check=provider_stats.get('last_check'),
            consecutive_failures=provider_stats.get('consecutive_failures', 0)
        ))
    
    return providers

@router.post("/providers", status_code=status.HTTP_201_CREATED)
async def add_provider(
    provider_request: ProviderConfigRequest,
    current_user: User = Depends(get_current_active_user)
):
    """Add a new AI provider"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    config = ProviderConfig(
        provider_type=provider_request.provider_type,
        name=provider_request.name,
        api_key=provider_request.api_key,
        base_url=provider_request.base_url,
        priority=provider_request.priority,
        max_requests_per_minute=provider_request.max_requests_per_minute,
        max_tokens_per_minute=provider_request.max_tokens_per_minute,
        timeout_seconds=provider_request.timeout_seconds,
        enabled=provider_request.enabled
    )
    
    success = await ai_provider_manager.add_provider(config)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to add provider - health check failed"
        )
    
    return {
        "message": f"Provider {provider_request.name} added successfully",
        "provider_type": provider_request.provider_type.value
    }

@router.put("/providers/{provider_type}")
async def update_provider(
    provider_type: ProviderType,
    provider_request: ProviderConfigRequest,
    current_user: User = Depends(get_current_active_user)
):
    """Update an existing AI provider"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    if provider_type not in ai_provider_manager.providers:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider not found"
        )
    
    # Update the provider config
    config = ProviderConfig(
        provider_type=provider_request.provider_type,
        name=provider_request.name,
        api_key=provider_request.api_key,
        base_url=provider_request.base_url,
        priority=provider_request.priority,
        max_requests_per_minute=provider_request.max_requests_per_minute,
        max_tokens_per_minute=provider_request.max_tokens_per_minute,
        timeout_seconds=provider_request.timeout_seconds,
        enabled=provider_request.enabled
    )
    
    success = await ai_provider_manager.add_provider(config)  # This will update existing
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to update provider - health check failed"
        )
    
    return {
        "message": f"Provider {provider_request.name} updated successfully",
        "provider_type": provider_type.value
    }

@router.delete("/providers/{provider_type}")
async def remove_provider(
    provider_type: ProviderType,
    current_user: User = Depends(get_current_active_user)
):
    """Remove an AI provider"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    if provider_type not in ai_provider_manager.providers:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider not found"
        )
    
    del ai_provider_manager.providers[provider_type]
    
    return {
        "message": f"Provider {provider_type.value} removed successfully"
    }

@router.post("/providers/{provider_type}/enable")
async def enable_provider(
    provider_type: ProviderType,
    current_user: User = Depends(get_current_active_user)
):
    """Enable an AI provider"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    provider = ai_provider_manager.providers.get(provider_type)
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider not found"
        )
    
    provider.enabled = True
    
    return {
        "message": f"Provider {provider_type.value} enabled successfully"
    }

@router.post("/providers/{provider_type}/disable")
async def disable_provider(
    provider_type: ProviderType,
    current_user: User = Depends(get_current_active_user)
):
    """Disable an AI provider"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    provider = ai_provider_manager.providers.get(provider_type)
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider not found"
        )
    
    provider.enabled = False
    
    return {
        "message": f"Provider {provider_type.value} disabled successfully"
    }

@router.post("/providers/{provider_type}/test")
async def test_provider(
    provider_type: ProviderType,
    test_request: TestRequest,
    current_user: User = Depends(get_current_active_user)
):
    """Test an AI provider with a sample request"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    provider = ai_provider_manager.providers.get(provider_type)
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider not found"
        )
    
    # Test the provider
    messages = [{"role": "user", "content": test_request.message}]
    
    result = await ai_provider_manager.generate_completion(
        messages=messages,
        task_type="test",
        max_tokens=test_request.max_tokens,
        temperature=test_request.temperature,
        retry_count=1
    )
    
    return {
        "test_success": result["success"],
        "response": result.get("content", ""),
        "provider_used": result.get("provider"),
        "model_used": result.get("model"),
        "tokens_used": result.get("tokens_used", 0),
        "cost": result.get("cost", 0),
        "response_time": result.get("response_time", 0),
        "error": result.get("error") if not result["success"] else None
    }

@router.get("/models", response_model=List[ModelResponse])
async def get_available_models(current_user: User = Depends(get_current_active_user)):
    """Get all available AI models"""
    models = []
    
    for model in ai_provider_manager.models.values():
        models.append(ModelResponse(
            name=model.name,
            provider=model.provider.value,
            capabilities=[cap.value for cap in model.capabilities],
            cost_per_1k_tokens=model.cost_per_1k_tokens,
            max_tokens=model.max_tokens,
            context_window=model.context_window,
            speed_score=model.speed_score,
            quality_score=model.quality_score,
            availability_score=model.availability_score
        ))
    
    return models

@router.get("/stats")
async def get_ai_system_stats(current_user: User = Depends(get_current_active_user)):
    """Get comprehensive AI system statistics"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    stats = ai_provider_manager.get_provider_stats()
    
    return {
        "overview": {
            "total_providers": len(ai_provider_manager.providers),
            "active_providers": len([p for p in ai_provider_manager.providers.values() if p.enabled]),
            "total_models": len(ai_provider_manager.models),
            "total_requests": stats["total_requests"],
            "total_cost": stats["total_cost"],
            "average_response_time": stats["average_response_time"],
            "success_rate": stats["success_rate"]
        },
        "providers": stats["providers"],
        "health_summary": {
            "healthy": len([
                p for p, data in ai_provider_manager.provider_health.items() 
                if data.get('status') == 'healthy'
            ]),
            "degraded": len([
                p for p, data in ai_provider_manager.provider_health.items() 
                if data.get('status') == 'degraded'
            ]),
            "unhealthy": len([
                p for p, data in ai_provider_manager.provider_health.items() 
                if data.get('status') == 'unhealthy'
            ])
        }
    }

@router.post("/test-best-model")
async def test_best_model_selection(
    test_request: TestRequest,
    task_type: str = "general",
    prefer_speed: bool = False,
    prefer_quality: bool = True,
    max_cost_per_1k: Optional[float] = None,
    current_user: User = Depends(get_current_active_user)
):
    """Test the best model selection algorithm"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    # Get the best model for the given criteria
    model_info = await ai_provider_manager.get_best_model(
        task_type=task_type,
        max_cost_per_1k=max_cost_per_1k,
        prefer_speed=prefer_speed,
        prefer_quality=prefer_quality
    )
    
    if not model_info:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No suitable models found for the given criteria"
        )
    
    model, provider = model_info
    
    # Test with the selected model
    messages = [{"role": "user", "content": test_request.message}]
    
    result = await ai_provider_manager.generate_completion(
        messages=messages,
        task_type=task_type,
        max_tokens=test_request.max_tokens,
        temperature=test_request.temperature,
        retry_count=1
    )
    
    return {
        "selected_model": {
            "name": model.name,
            "provider": provider.name,
            "provider_type": provider.provider_type.value,
            "cost_per_1k_tokens": model.cost_per_1k_tokens,
            "speed_score": model.speed_score,
            "quality_score": model.quality_score,
            "capabilities": [cap.value for cap in model.capabilities]
        },
        "test_result": {
            "success": result["success"],
            "response": result.get("content", ""),
            "tokens_used": result.get("tokens_used", 0),
            "cost": result.get("cost", 0),
            "response_time": result.get("response_time", 0),
            "error": result.get("error") if not result["success"] else None
        }
    }