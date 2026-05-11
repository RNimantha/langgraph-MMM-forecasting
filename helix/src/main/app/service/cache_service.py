from __future__ import annotations

import time
from typing import Dict, Tuple

from src.main.app.graphs_orchestration.tools.base import ForecastRequest, ForecastResult
from src.main.app.utils.utils import stable_hash, get_logger

logger = get_logger("cache")


class ForecastCache:
    def __init__(self) -> None:
        self._store: Dict[str, Tuple[ForecastResult, float]] = {}

    def _make_key(self, request: ForecastRequest, model_name: str) -> str:
        payload = {
            "series_id": request.series_id,
            "horizon": request.horizon,
            "frequency": request.frequency,
            "model_params": request.model_params,
            "model": model_name,
        }
        return stable_hash(payload)

    def get(self, request: ForecastRequest, model_name: str) -> ForecastResult | None:
        key = self._make_key(request, model_name)
        item = self._store.get(key)
        if item:
            logger.info("Cache hit for key %s", key)
            return item[0]
        logger.info("Cache miss for key %s", key)
        return None

    def set(self, request: ForecastRequest, model_name: str, result: ForecastResult) -> None:
        key = self._make_key(request, model_name)
        self._store[key] = (result, time.time())
        logger.info("Stored result in cache with key %s", key)
