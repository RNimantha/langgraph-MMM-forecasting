from __future__ import annotations

import hashlib
import json
import logging
from typing import Dict, List

from src.main.app.graphs_orchestration.tools.base import ForecastResult


def get_logger(name: str) -> logging.Logger:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    )
    return logging.getLogger(name)


def stable_hash(payload: Dict) -> str:
    serialized = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def validate_request_inputs(series_id: str | None, horizon: int, frequency: str) -> List[str]:
    errors: List[str] = []
    if not series_id:
        errors.append("series_id is required")
    if horizon <= 0:
        errors.append("horizon must be > 0")
    if not frequency:
        errors.append("frequency is required")
    allowed_freq = {"D", "W", "M"}
    if frequency and frequency.upper() not in allowed_freq:
        errors.append(f"frequency must be one of {sorted(allowed_freq)}")
    return errors


def format_forecast_table(result: ForecastResult, max_rows: int = 10) -> str:
    rows = result.rows[:max_rows]
    header = "date | yhat | lower | upper"
    body = [
        f"{r.date.date()} | {r.yhat:.2f} | "
        f"{'' if r.yhat_lower is None else round(r.yhat_lower,2)} | "
        f"{'' if r.yhat_upper is None else round(r.yhat_upper,2)}"
        for r in rows
    ]
    return "\n".join([header] + body)
