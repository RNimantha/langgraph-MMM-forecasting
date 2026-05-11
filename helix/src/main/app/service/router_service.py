from __future__ import annotations

import re
from typing import Dict, Tuple

from src.main.app.utils.state import GraphState
from src.main.app.utils.utils import get_logger

logger = get_logger("router")


def _extract_horizon(message: str, default: int = 8) -> int:
    match = re.search(r"(next\s+)?(\d{1,3})\s*(day|week|month|d|w|m)", message, re.IGNORECASE)
    if match:
        return int(match.group(2))
    digits = re.search(r"(\d{1,3})", message)
    return int(digits.group(1)) if digits else default


def _infer_frequency(message: str, default: str = "W") -> str:
    if re.search(r"daily|day", message, re.IGNORECASE):
        return "D"
    if re.search(r"monthly|month", message, re.IGNORECASE):
        return "M"
    return default


def _select_model(message: str, explicit: str | None = None) -> str:
    if explicit:
        return explicit.lower()
    if re.search(r"meridian", message, re.IGNORECASE):
        return "meridian"
    if re.search(r"robyn", message, re.IGNORECASE):
        return "robyn"
    if re.search(r"baseline|arima|prophet|ets", message, re.IGNORECASE):
        return "baseline"
    return "baseline"


def route_message(state: GraphState) -> Tuple[str, Dict]:
    message = state.user_message
    explicit = state.model_choice if state.model_choice not in (None, "", "baseline") else None
    model_choice = _select_model(message, explicit)
    horizon = state.horizon or _extract_horizon(message, default=8)
    frequency = _infer_frequency(message, default=state.frequency or "W")
    series_id = state.series_id

    if not series_id:
        series_id = "product_b_weekly" if frequency == "W" else "product_a_daily"

    # Check for MMM-specific keywords
    mmm_keywords = ["mmm", "marketing mix", "attribution", "roi", "channel", "contribution"]
    is_mmm_request = any(keyword in message.lower() for keyword in mmm_keywords)

    if "help" in message.lower():
        return "general_chat", {"model_choice": model_choice, "horizon": horizon, "frequency": frequency, "series_id": series_id}

    if "clarify" in message.lower():
        return "need_clarification", {"model_choice": model_choice, "horizon": horizon, "frequency": frequency, "series_id": series_id}

    # Route to MMM if keywords detected
    if is_mmm_request:
        route = "forecast_meridian_mmm"
    elif model_choice == "meridian":
        route = "forecast_meridian"
    elif model_choice == "robyn":
        route = "forecast_robyn"
    else:
        route = "forecast_baseline"

    return route, {
        "model_choice": model_choice,
        "horizon": horizon,
        "frequency": frequency,
        "series_id": series_id,
    }
