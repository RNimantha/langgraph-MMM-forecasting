"""Cache key generation utilities."""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict


def stable_hash_dict(payload: Dict[str, Any]) -> str:
    """Create a stable hash from a dictionary."""
    serialized = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()[:16]


def build_forecast_cache_key(
    series_id: str,
    horizon: int,
    frequency: str,
    model_id: str,
    params: Dict[str, Any],
    data_hash: str,
    model_version: str,
) -> str:
    """Build a cache key for forecast results."""
    params_hash = stable_hash_dict(params) if params else "none"
    
    key_parts = [
        "forecast",
        "v1",
        series_id,
        str(horizon),
        frequency,
        model_id,
        params_hash,
        data_hash[:8],
        model_version,
    ]
    
    return ":".join(key_parts)
