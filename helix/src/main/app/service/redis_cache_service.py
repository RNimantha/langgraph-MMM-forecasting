"""Redis L2 cache service."""
from __future__ import annotations

import json
import os
from typing import Any, Dict, Optional

from src.main.app.utils.errors import CacheError
from src.main.app.utils.utils import get_logger

logger = get_logger("redis_cache")

# Try to import redis
try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("Redis not available - L2 cache disabled")


class RedisCacheService:
    """Redis L2 cache service."""
    
    def __init__(self, redis_url: Optional[str] = None, default_ttl: int = 3600):
        """Initialize Redis cache service.
        
        Args:
            redis_url: Redis connection URL (default from env REDIS_URL)
            default_ttl: Default TTL in seconds (default 1 hour)
        """
        self.redis_url = redis_url or os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self.default_ttl = default_ttl
        self._client: Optional[Any] = None
        self._available = REDIS_AVAILABLE
        
        if self._available:
            try:
                self._connect()
            except Exception as e:
                logger.warning(f"Failed to connect to Redis: {e}. L2 cache disabled.")
                self._available = False
    
    def _connect(self):
        """Connect to Redis."""
        if not REDIS_AVAILABLE:
            return
        
        try:
            self._client = redis.from_url(
                self.redis_url,
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2
            )
            # Test connection
            self._client.ping()
            logger.info(f"Connected to Redis at {self.redis_url}")
        except Exception as e:
            logger.error(f"Redis connection failed: {e}")
            self._client = None
            raise
    
    def is_available(self) -> bool:
        """Check if Redis is available."""
        return self._available and self._client is not None
    
    def get_json(self, key: str) -> Optional[Dict[str, Any]]:
        """Get JSON value from cache.
        
        Args:
            key: Cache key
            
        Returns:
            Deserialized JSON dict or None if not found
        """
        if not self.is_available():
            return None
        
        try:
            value = self._client.get(key)
            if value is None:
                return None
            
            return json.loads(value)
        except Exception as e:
            logger.error(f"Redis get error for key {key}: {e}")
            return None
    
    def set_json(self, key: str, payload: Dict[str, Any], ttl_seconds: Optional[int] = None) -> bool:
        """Set JSON value in cache.
        
        Args:
            key: Cache key
            payload: Dict to serialize as JSON
            ttl_seconds: TTL in seconds (default: self.default_ttl)
            
        Returns:
            True if successful, False otherwise
        """
        if not self.is_available():
            return False
        
        try:
            ttl = ttl_seconds if ttl_seconds is not None else self.default_ttl
            value = json.dumps(payload, default=str)
            self._client.setex(key, ttl, value)
            return True
        except Exception as e:
            logger.error(f"Redis set error for key {key}: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """Delete a key from cache.
        
        Args:
            key: Cache key
            
        Returns:
            True if successful, False otherwise
        """
        if not self.is_available():
            return False
        
        try:
            self._client.delete(key)
            return True
        except Exception as e:
            logger.error(f"Redis delete error for key {key}: {e}")
            return False
    
    def clear_pattern(self, pattern: str) -> int:
        """Clear all keys matching a pattern.
        
        Args:
            pattern: Pattern to match (e.g., "forecast:*")
            
        Returns:
            Number of keys deleted
        """
        if not self.is_available():
            return 0
        
        try:
            keys = list(self._client.scan_iter(match=pattern))
            if keys:
                return self._client.delete(*keys)
            return 0
        except Exception as e:
            logger.error(f"Redis clear pattern error for {pattern}: {e}")
            return 0


# Global instance
_redis_cache: Optional[RedisCacheService] = None


def get_redis_cache() -> RedisCacheService:
    """Get global Redis cache instance."""
    global _redis_cache
    if _redis_cache is None:
        _redis_cache = RedisCacheService()
    return _redis_cache
