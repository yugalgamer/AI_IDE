import asyncio
import logging
import time
import json
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from enum import Enum
from dataclasses import dataclass, asdict
from concurrent.futures import ThreadPoolExecutor

import httpx
from pydantic import BaseModel

logger = logging.getLogger(__name__)

class ProviderType(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    AZURE_OPENAI = "azure_openai"
    LOCAL_OLLAMA = "local_ollama"
    HUGGING_FACE = "hugging_face"

class ModelCapability(str, Enum):
    TEXT_GENERATION = "text_generation"
    CODE_GENERATION = "code_generation"
    REASONING = "reasoning"
    FUNCTION_CALLING = "function_calling"
    VISION = "vision"
    EMBEDDING = "embedding"

@dataclass
class ProviderModel:
    name: str
    provider: ProviderType
    capabilities: List[ModelCapability]
    cost_per_1k_tokens: float
    max_tokens: int
    context_window: int
    speed_score: int  # 1-10, 10 is fastest
    quality_score: int  # 1-10, 10 is highest quality
    availability_score: int  # 1-10, 10 is most reliable

@dataclass
class ProviderConfig:
    provider_type: ProviderType
    name: str
    api_key: str
    base_url: Optional[str] = None
    priority: int = 5  # 1-10, 10 is highest priority
    max_requests_per_minute: int = 60
    max_tokens_per_minute: int = 100000
    timeout_seconds: int = 30
    enabled: bool = True
    models: List[ProviderModel] = None

@dataclass
class RequestMetrics:
    provider: ProviderType
    model: str
    start_time: float
    end_time: float
    tokens_used: int
    cost: float
    success: bool
    error_message: Optional[str] = None

class AIProviderManager:
    """Manages multiple AI providers with intelligent routing, failover, and cost optimization"""
    
    def __init__(self):
        self.providers: Dict[ProviderType, ProviderConfig] = {}
        self.models: Dict[str, ProviderModel] = {}
        self.request_history: List[RequestMetrics] = []
        self.provider_health: Dict[ProviderType, Dict] = {}
        self.rate_limits: Dict[ProviderType, Dict] = {}
        
        # Initialize default models
        self._initialize_default_models()
        
        # Background health monitoring will be started when first provider is added
        self._health_monitor_task = None
    
    def _initialize_default_models(self):
        """Initialize default AI models and their capabilities"""
        default_models = [
            # OpenAI Models
            ProviderModel(
                name="gpt-4",
                provider=ProviderType.OPENAI,
                capabilities=[ModelCapability.TEXT_GENERATION, ModelCapability.CODE_GENERATION, 
                            ModelCapability.REASONING, ModelCapability.FUNCTION_CALLING],
                cost_per_1k_tokens=0.03,
                max_tokens=8192,
                context_window=8192,
                speed_score=7,
                quality_score=10,
                availability_score=9
            ),
            ProviderModel(
                name="gpt-3.5-turbo",
                provider=ProviderType.OPENAI,
                capabilities=[ModelCapability.TEXT_GENERATION, ModelCapability.CODE_GENERATION, 
                            ModelCapability.FUNCTION_CALLING],
                cost_per_1k_tokens=0.002,
                max_tokens=4096,
                context_window=4096,
                speed_score=9,
                quality_score=8,
                availability_score=9
            ),
            
            # Anthropic Models
            ProviderModel(
                name="claude-3-opus",
                provider=ProviderType.ANTHROPIC,
                capabilities=[ModelCapability.TEXT_GENERATION, ModelCapability.CODE_GENERATION, 
                            ModelCapability.REASONING],
                cost_per_1k_tokens=0.015,
                max_tokens=4096,
                context_window=200000,
                speed_score=6,
                quality_score=10,
                availability_score=8
            ),
            ProviderModel(
                name="claude-3-sonnet",
                provider=ProviderType.ANTHROPIC,
                capabilities=[ModelCapability.TEXT_GENERATION, ModelCapability.CODE_GENERATION],
                cost_per_1k_tokens=0.003,
                max_tokens=4096,
                context_window=200000,
                speed_score=8,
                quality_score=9,
                availability_score=9
            ),
            
            # Local/Open Source Models
            ProviderModel(
                name="llama-2-70b",
                provider=ProviderType.LOCAL_OLLAMA,
                capabilities=[ModelCapability.TEXT_GENERATION, ModelCapability.CODE_GENERATION],
                cost_per_1k_tokens=0.0,  # Free for local deployment
                max_tokens=4096,
                context_window=4096,
                speed_score=5,
                quality_score=7,
                availability_score=7
            ),
        ]
        
        for model in default_models:
            self.models[model.name] = model
    
    async def add_provider(self, config: ProviderConfig) -> bool:
        """Add a new AI provider"""
        try:
            # Validate provider connection
            is_healthy = await self._test_provider_health(config)
            if not is_healthy:
                logger.warning(f"Provider {config.name} failed health check")
                return False
            
            self.providers[config.provider_type] = config
            self._initialize_rate_limits(config.provider_type)
            
            # Start health monitoring if this is the first provider
            if not self._health_monitor_task:
                try:
                    self._health_monitor_task = asyncio.create_task(self._health_monitor_loop())
                except RuntimeError:
                    # No event loop running, will start later
                    pass
            
            logger.info(f"Added provider: {config.name} ({config.provider_type})")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add provider {config.name}: {e}")
            return False
    
    async def get_best_model(self, 
                           task_type: str, 
                           required_capabilities: List[ModelCapability] = None,
                           max_cost_per_1k: float = None,
                           prefer_speed: bool = False,
                           prefer_quality: bool = True) -> Optional[Tuple[ProviderModel, ProviderConfig]]:
        """Intelligently select the best model for a given task"""
        
        available_models = []
        
        for model in self.models.values():
            # Check if provider is enabled and healthy
            provider = self.providers.get(model.provider)
            if not provider or not provider.enabled:
                continue
            
            # Check health status
            health = self.provider_health.get(model.provider, {})
            if health.get('status') != 'healthy':
                continue
            
            # Check capabilities
            if required_capabilities:
                if not all(cap in model.capabilities for cap in required_capabilities):
                    continue
            
            # Check cost constraints
            if max_cost_per_1k and model.cost_per_1k_tokens > max_cost_per_1k:
                continue
            
            # Check rate limits
            if not await self._check_rate_limits(model.provider):
                continue
            
            available_models.append((model, provider))
        
        if not available_models:
            logger.warning("No available models found for the given criteria")
            return None
        
        # Score models based on preferences
        scored_models = []
        for model, provider in available_models:
            score = self._calculate_model_score(model, prefer_speed, prefer_quality)
            scored_models.append((score, model, provider))
        
        # Return the highest scored model
        scored_models.sort(key=lambda x: x[0], reverse=True)
        best_model, best_provider = scored_models[0][1], scored_models[0][2]
        
        logger.info(f"Selected model: {best_model.name} from {best_provider.name}")
        return best_model, best_provider
    
    async def generate_completion(self,
                                messages: List[Dict[str, str]],
                                task_type: str = "general",
                                max_tokens: int = 1000,
                                temperature: float = 0.7,
                                required_capabilities: List[ModelCapability] = None,
                                retry_count: int = 3) -> Dict[str, Any]:
        """Generate AI completion with intelligent model selection and failover"""
        
        start_time = time.time()
        last_error = None
        
        for attempt in range(retry_count):
            try:
                # Get the best available model
                model_info = await self.get_best_model(
                    task_type=task_type,
                    required_capabilities=required_capabilities or [ModelCapability.TEXT_GENERATION]
                )
                
                if not model_info:
                    return {
                        "success": False,
                        "error": "No available models found",
                        "provider": None,
                        "model": None
                    }
                
                model, provider = model_info
                
                # Update rate limiting
                await self._update_rate_limits(provider.provider_type)
                
                # Make the API call
                result = await self._call_provider_api(
                    provider=provider,
                    model=model,
                    messages=messages,
                    max_tokens=max_tokens,
                    temperature=temperature
                )
                
                # Record metrics
                end_time = time.time()
                metrics = RequestMetrics(
                    provider=provider.provider_type,
                    model=model.name,
                    start_time=start_time,
                    end_time=end_time,
                    tokens_used=result.get("tokens_used", 0),
                    cost=self._calculate_cost(model, result.get("tokens_used", 0)),
                    success=True
                )
                self.request_history.append(metrics)
                
                return {
                    "success": True,
                    "content": result.get("content"),
                    "provider": provider.name,
                    "model": model.name,
                    "tokens_used": result.get("tokens_used", 0),
                    "cost": metrics.cost,
                    "response_time": end_time - start_time
                }
                
            except Exception as e:
                logger.error(f"Attempt {attempt + 1} failed: {e}")
                last_error = str(e)
                
                # Update provider health on failure
                if model_info:
                    await self._update_provider_health(model_info[1].provider_type, False, str(e))
                
                # Wait before retry
                if attempt < retry_count - 1:
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff
        
        # All attempts failed
        return {
            "success": False,
            "error": f"All attempts failed. Last error: {last_error}",
            "provider": None,
            "model": None
        }
    
    async def _call_provider_api(self,
                               provider: ProviderConfig,
                               model: ProviderModel,
                               messages: List[Dict[str, str]],
                               max_tokens: int,
                               temperature: float) -> Dict[str, Any]:
        """Call specific provider's API"""
        
        if provider.provider_type == ProviderType.OPENAI:
            return await self._call_openai_api(provider, model, messages, max_tokens, temperature)
        elif provider.provider_type == ProviderType.ANTHROPIC:
            return await self._call_anthropic_api(provider, model, messages, max_tokens, temperature)
        elif provider.provider_type == ProviderType.LOCAL_OLLAMA:
            return await self._call_ollama_api(provider, model, messages, max_tokens, temperature)
        else:
            raise NotImplementedError(f"Provider {provider.provider_type} not yet implemented")
    
    async def _call_openai_api(self,
                             provider: ProviderConfig,
                             model: ProviderModel,
                             messages: List[Dict[str, str]],
                             max_tokens: int,
                             temperature: float) -> Dict[str, Any]:
        """Call OpenAI API"""
        
        async with httpx.AsyncClient(timeout=provider.timeout_seconds) as client:
            headers = {
                "Authorization": f"Bearer {provider.api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": model.name,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature
            }
            
            base_url = provider.base_url or "https://api.openai.com/v1"
            response = await client.post(
                f"{base_url}/chat/completions",
                headers=headers,
                json=payload
            )
            
            response.raise_for_status()
            result = response.json()
            
            return {
                "content": result["choices"][0]["message"]["content"],
                "tokens_used": result.get("usage", {}).get("total_tokens", 0)
            }
    
    async def _call_anthropic_api(self,
                                provider: ProviderConfig,
                                model: ProviderModel,
                                messages: List[Dict[str, str]],
                                max_tokens: int,
                                temperature: float) -> Dict[str, Any]:
        """Call Anthropic API"""
        
        async with httpx.AsyncClient(timeout=provider.timeout_seconds) as client:
            headers = {
                "x-api-key": provider.api_key,
                "Content-Type": "application/json",
                "anthropic-version": "2023-06-01"
            }
            
            # Convert OpenAI format messages to Anthropic format
            prompt = self._convert_messages_to_anthropic_format(messages)
            
            payload = {
                "model": model.name,
                "prompt": prompt,
                "max_tokens_to_sample": max_tokens,
                "temperature": temperature
            }
            
            base_url = provider.base_url or "https://api.anthropic.com/v1"
            response = await client.post(
                f"{base_url}/complete",
                headers=headers,
                json=payload
            )
            
            response.raise_for_status()
            result = response.json()
            
            return {
                "content": result.get("completion", "").strip(),
                "tokens_used": len(result.get("completion", "")) // 4  # Rough estimation
            }
    
    async def _call_ollama_api(self,
                             provider: ProviderConfig,
                             model: ProviderModel,
                             messages: List[Dict[str, str]],
                             max_tokens: int,
                             temperature: float) -> Dict[str, Any]:
        """Call local Ollama API"""
        
        async with httpx.AsyncClient(timeout=provider.timeout_seconds) as client:
            # Convert messages to prompt
            prompt = "\n".join([f"{msg['role']}: {msg['content']}" for msg in messages])
            
            payload = {
                "model": model.name,
                "prompt": prompt,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens
                }
            }
            
            base_url = provider.base_url or "http://localhost:11434"
            response = await client.post(
                f"{base_url}/api/generate",
                json=payload
            )
            
            response.raise_for_status()
            result = response.json()
            
            return {
                "content": result.get("response", ""),
                "tokens_used": len(result.get("response", "")) // 4  # Rough estimation
            }
    
    def _convert_messages_to_anthropic_format(self, messages: List[Dict[str, str]]) -> str:
        """Convert OpenAI format messages to Anthropic prompt format"""
        prompt_parts = []
        
        for message in messages:
            role = message["role"]
            content = message["content"]
            
            if role == "system":
                prompt_parts.append(f"System: {content}")
            elif role == "user":
                prompt_parts.append(f"Human: {content}")
            elif role == "assistant":
                prompt_parts.append(f"Assistant: {content}")
        
        prompt_parts.append("Assistant:")
        return "\n\n".join(prompt_parts)
    
    def _calculate_model_score(self, 
                              model: ProviderModel,
                              prefer_speed: bool = False,
                              prefer_quality: bool = True) -> float:
        """Calculate model score based on preferences"""
        
        # Base score from quality and availability
        score = (model.quality_score * 0.4 + model.availability_score * 0.3)
        
        # Add speed preference
        if prefer_speed:
            score += model.speed_score * 0.3
        else:
            score += model.speed_score * 0.1
        
        # Add cost factor (lower cost = higher score)
        cost_score = max(0, 10 - model.cost_per_1k_tokens * 100)  # Inverse cost scoring
        score += cost_score * 0.2
        
        # Get provider health bonus
        health = self.provider_health.get(model.provider, {})
        if health.get('status') == 'healthy':
            score += 1.0
        
        return score
    
    async def _test_provider_health(self, config: ProviderConfig) -> bool:
        """Test if a provider is healthy and responding"""
        try:
            test_messages = [{"role": "user", "content": "Hello, this is a health check test."}]
            
            # Create a minimal model for testing
            test_model = ProviderModel(
                name="test-model",
                provider=config.provider_type,
                capabilities=[ModelCapability.TEXT_GENERATION],
                cost_per_1k_tokens=0.001,
                max_tokens=100,
                context_window=1000,
                speed_score=5,
                quality_score=5,
                availability_score=5
            )
            
            result = await self._call_provider_api(
                provider=config,
                model=test_model,
                messages=test_messages,
                max_tokens=10,
                temperature=0.1
            )
            
            await self._update_provider_health(config.provider_type, True)
            return True
            
        except Exception as e:
            logger.error(f"Health check failed for {config.name}: {e}")
            await self._update_provider_health(config.provider_type, False, str(e))
            return False
    
    async def _update_provider_health(self, 
                                    provider_type: ProviderType, 
                                    is_healthy: bool,
                                    error_message: str = None):
        """Update provider health status"""
        
        current_time = datetime.utcnow()
        
        if provider_type not in self.provider_health:
            self.provider_health[provider_type] = {
                'status': 'unknown',
                'last_check': current_time,
                'consecutive_failures': 0,
                'total_requests': 0,
                'successful_requests': 0
            }
        
        health = self.provider_health[provider_type]
        health['last_check'] = current_time
        health['total_requests'] += 1
        
        if is_healthy:
            health['status'] = 'healthy'
            health['consecutive_failures'] = 0
            health['successful_requests'] += 1
            health['last_error'] = None
        else:
            health['consecutive_failures'] += 1
            health['last_error'] = error_message
            
            # Mark as unhealthy after 3 consecutive failures
            if health['consecutive_failures'] >= 3:
                health['status'] = 'unhealthy'
            else:
                health['status'] = 'degraded'
    
    def _initialize_rate_limits(self, provider_type: ProviderType):
        """Initialize rate limiting for a provider"""
        self.rate_limits[provider_type] = {
            'requests_this_minute': 0,
            'tokens_this_minute': 0,
            'last_reset': time.time()
        }
    
    async def _check_rate_limits(self, provider_type: ProviderType) -> bool:
        """Check if provider is within rate limits"""
        if provider_type not in self.rate_limits:
            return True
        
        limits = self.rate_limits[provider_type]
        provider = self.providers.get(provider_type)
        
        if not provider:
            return False
        
        current_time = time.time()
        
        # Reset counters if a minute has passed
        if current_time - limits['last_reset'] >= 60:
            limits['requests_this_minute'] = 0
            limits['tokens_this_minute'] = 0
            limits['last_reset'] = current_time
        
        # Check limits
        return (limits['requests_this_minute'] < provider.max_requests_per_minute and
                limits['tokens_this_minute'] < provider.max_tokens_per_minute)
    
    async def _update_rate_limits(self, provider_type: ProviderType, tokens_used: int = 0):
        """Update rate limit counters"""
        if provider_type in self.rate_limits:
            self.rate_limits[provider_type]['requests_this_minute'] += 1
            self.rate_limits[provider_type]['tokens_this_minute'] += tokens_used
    
    def _calculate_cost(self, model: ProviderModel, tokens_used: int) -> float:
        """Calculate cost for a request"""
        return (tokens_used / 1000.0) * model.cost_per_1k_tokens
    
    async def _health_monitor_loop(self):
        """Background task to monitor provider health"""
        while True:
            try:
                await asyncio.sleep(300)  # Check every 5 minutes
                
                for provider_type, provider in self.providers.items():
                    if provider.enabled:
                        await self._test_provider_health(provider)
                        
            except Exception as e:
                logger.error(f"Health monitor error: {e}")
    
    def get_provider_stats(self) -> Dict[str, Any]:
        """Get comprehensive provider statistics"""
        stats = {
            'providers': {},
            'total_requests': len(self.request_history),
            'total_cost': sum(req.cost for req in self.request_history),
            'average_response_time': 0,
            'success_rate': 0
        }
        
        if self.request_history:
            stats['average_response_time'] = sum(
                req.end_time - req.start_time for req in self.request_history
            ) / len(self.request_history)
            
            successful_requests = sum(1 for req in self.request_history if req.success)
            stats['success_rate'] = successful_requests / len(self.request_history)
        
        # Provider-specific stats
        for provider_type, health in self.provider_health.items():
            provider_requests = [req for req in self.request_history if req.provider == provider_type]
            
            stats['providers'][provider_type.value] = {
                'health_status': health.get('status', 'unknown'),
                'total_requests': len(provider_requests),
                'successful_requests': sum(1 for req in provider_requests if req.success),
                'total_cost': sum(req.cost for req in provider_requests),
                'average_response_time': sum(req.end_time - req.start_time for req in provider_requests) / len(provider_requests) if provider_requests else 0,
                'last_check': health.get('last_check'),
                'consecutive_failures': health.get('consecutive_failures', 0)
            }
        
        return stats

# Global provider manager instance
ai_provider_manager = AIProviderManager()