"""Unified forecast service with L1/L2 caching."""
from __future__ import annotations

import uuid
from typing import Dict, Optional

from src.main.app.dao.data.demo_data import get_data_hash, load_series
from src.main.app.service.model_registry import get_registry
from src.main.app.service.redis_cache_service import get_redis_cache
from src.main.app.graphs_orchestration.tools.contracts_v1 import CacheInfoV1, ForecastRequestV1, ForecastResultV1
from src.main.app.utils.cache_keys import build_forecast_cache_key
from src.main.app.utils.errors import DataNotFound
from src.main.app.utils.utils import get_logger

logger = get_logger("forecast_service_v1")


class ForecastServiceV1:
    """Unified forecast service with caching."""
    
    def __init__(self):
        self._registry = get_registry()
        self._redis_cache = get_redis_cache()
        self._memory_cache: Dict[str, ForecastResultV1] = {}
    
    def forecast(self, request: ForecastRequestV1) -> ForecastResultV1:
        """Generate forecast with L1/L2 caching.
        
        Args:
            request: ForecastRequestV1
            
        Returns:
            ForecastResultV1 with cache info
        """
        logger.info(
            f"Forecast request: model={request.model_id}, series={request.series_id}, "
            f"horizon={request.horizon}, freq={request.frequency}"
        )
        
        # Load data
        try:
            df = load_series(request.series_id)
        except Exception as e:
            raise DataNotFound(f"Failed to load series '{request.series_id}': {e}")
        
        # Compute data hash
        data_hash = get_data_hash(request.series_id)
        
        # Get adapter
        adapter = self._registry.get_adapter(request.model_id)
        
        # Build cache key
        cache_key = build_forecast_cache_key(
            series_id=request.series_id,
            horizon=request.horizon,
            frequency=request.frequency,
            model_id=request.model_id,
            params=request.params,
            data_hash=data_hash,
            model_version=adapter.model_version,
        )
        
        # Try L1 cache (memory)
        if cache_key in self._memory_cache:
            logger.info(f"L1 cache hit: {cache_key}")
            result = self._memory_cache[cache_key]
            # Update cache info
            result.cache.cache_hit = True
            result.cache.cache_layer = "memory"
            result.cache.cache_key = cache_key
            return result
        
        # Try L2 cache (Redis)
        if self._redis_cache.is_available():
            cached_data = self._redis_cache.get_json(cache_key)
            if cached_data:
                logger.info(f"L2 cache hit: {cache_key}")
                result = ForecastResultV1.model_validate(cached_data)
                # Update cache info
                result.cache.cache_hit = True
                result.cache.cache_layer = "redis"
                result.cache.cache_key = cache_key
                # Store in L1 for next time
                self._memory_cache[cache_key] = result
                return result
        
        # Cache miss - compute forecast
        logger.info(f"Cache miss: {cache_key}")
        run_id = str(uuid.uuid4())
        
        result = adapter.predict(
            df=df,
            series_id=request.series_id,
            horizon=request.horizon,
            frequency=request.frequency,
            data_hash=data_hash,
            run_id=run_id,
            params=request.params,
        )
        
        # Update cache info
        result.cache.cache_hit = False
        result.cache.cache_layer = "none"
        result.cache.cache_key = cache_key
        
        # Store in caches
        self._memory_cache[cache_key] = result
        
        if self._redis_cache.is_available():
            # Serialize to dict for Redis
            result_dict = result.model_dump(mode='json')
            self._redis_cache.set_json(cache_key, result_dict, ttl_seconds=3600)
        
        return result
    
    def clear_cache(self, pattern: Optional[str] = None):
        """Clear caches.
        
        Args:
            pattern: Optional pattern to match (for Redis)
        """
        # Clear L1
        if pattern:
            keys_to_delete = [k for k in self._memory_cache.keys() if pattern in k]
            for key in keys_to_delete:
                del self._memory_cache[key]
            logger.info(f"Cleared {len(keys_to_delete)} keys from L1 cache matching '{pattern}'")
        else:
            self._memory_cache.clear()
            logger.info("Cleared all L1 cache")
        
        # Clear L2
        if self._redis_cache.is_available():
            if pattern:
                count = self._redis_cache.clear_pattern(f"*{pattern}*")
                logger.info(f"Cleared {count} keys from L2 cache matching '{pattern}'")
            else:
                count = self._redis_cache.clear_pattern("forecast:*")
                logger.info(f"Cleared {count} keys from L2 cache")


# Global instance
_forecast_service: Optional[ForecastServiceV1] = None


def get_forecast_service() -> ForecastServiceV1:
    """Get global forecast service instance."""
    global _forecast_service
    if _forecast_service is None:
        _forecast_service = ForecastServiceV1()
    return _forecast_service
