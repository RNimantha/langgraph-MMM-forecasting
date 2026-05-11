"""Model registry for forecast adapters."""
from __future__ import annotations

from typing import Dict, List, Optional

from src.main.app.service.adapters.base_adapter import ForecastAdapter
from src.main.app.utils.errors import ValidationError
from src.main.app.utils.utils import get_logger

logger = get_logger("model_registry")


class ModelRegistry:
    """Registry for forecast model adapters."""
    
    def __init__(self):
        self._adapters: Dict[str, ForecastAdapter] = {}
    
    def register(self, adapter: ForecastAdapter):
        """Register an adapter.
        
        Args:
            adapter: ForecastAdapter instance
        """
        model_id = adapter.model_id
        self._adapters[model_id] = adapter
        logger.info(f"Registered adapter: {model_id} (version: {adapter.model_version})")
    
    def get_adapter(self, model_id: str) -> ForecastAdapter:
        """Get an adapter by model ID.
        
        Args:
            model_id: Model identifier
            
        Returns:
            ForecastAdapter instance
            
        Raises:
            ValidationError: If model_id not found
        """
        if model_id not in self._adapters:
            available = list(self._adapters.keys())
            raise ValidationError(
                f"Model '{model_id}' not found. Available models: {available}"
            )
        
        return self._adapters[model_id]
    
    def list_models(self) -> List[Dict[str, str]]:
        """List all registered models.
        
        Returns:
            List of dicts with model info
        """
        return [
            {
                "model_id": adapter.model_id,
                "model_version": adapter.model_version,
                "supports_fit": adapter.supports_fit,
            }
            for adapter in self._adapters.values()
        ]


# Global registry instance
_registry: Optional[ModelRegistry] = None


def get_registry() -> ModelRegistry:
    """Get global model registry."""
    global _registry
    if _registry is None:
        _registry = ModelRegistry()
        _initialize_registry()
    return _registry


def _initialize_registry():
    """Initialize registry with available adapters."""
    from src.main.app.service.adapters.baseline_adapter import BaselineAdapter
    
    registry = get_registry()
    
    # Always register baseline
    registry.register(BaselineAdapter())
    
    # Try to register Meridian
    try:
        from src.main.app.service.adapters.meridian_adapter import MeridianAdapter
        registry.register(MeridianAdapter())
    except Exception as e:
        logger.warning(f"Meridian adapter not available: {e}")
    
    # Try to register Robyn
    try:
        from src.main.app.service.adapters.robyn_adapter import RobynAdapter
        registry.register(RobynAdapter())
    except Exception as e:
        logger.warning(f"Robyn adapter not available: {e}")
