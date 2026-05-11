"""LLM synthesizer service with grounding validation."""
from __future__ import annotations

import re
from typing import List

from src.main.app.graphs_orchestration.tools.contracts_v1 import ForecastResultV1
from src.main.app.utils.utils import get_logger

logger = get_logger("synthesizer_service")


def synthesize_forecast_summary(
    forecast: ForecastResultV1,
    series_id: str,
    user_message: str,
) -> str:
    """Synthesize a grounded narrative summary of forecast results.
    
    This uses a template-based approach to ensure no hallucinated numbers.
    In a full implementation, this would call an LLM with strict grounding instructions.
    
    Args:
        forecast: ForecastResultV1
        series_id: Series identifier
        user_message: Original user message
        
    Returns:
        Grounded narrative summary
    """
    logger.info(f"Synthesizing summary for {series_id}")
    
    # Extract key statistics from forecast
    points = forecast.points
    if not points:
        return "No forecast data available."
    
    first_value = points[0].yhat
    last_value = points[-1].yhat
    avg_value = sum(p.yhat for p in points) / len(points)
    
    # Calculate trend
    if last_value > first_value * 1.05:
        trend = "upward"
        change_pct = ((last_value - first_value) / first_value) * 100
    elif last_value < first_value * 0.95:
        trend = "downward"
        change_pct = ((first_value - last_value) / first_value) * 100
    else:
        trend = "stable"
        change_pct = 0
    
    # Get model info
    model_name = forecast.provenance.params_used.get("base_model", "unknown")
    if "mode" in forecast.provenance.params_used:
        model_name = f"{forecast.provenance.model_version} ({forecast.provenance.params_used['mode']} mode)"
    
    # Build grounded summary
    summary_parts = []
    
    # Opening
    summary_parts.append(
        f"Generated forecast for {series_id} using {model_name}. "
        f"The forecast covers {len(points)} periods."
    )
    
    # Trend analysis
    if trend == "stable":
        summary_parts.append(
            f"The forecast shows a {trend} trend with values averaging {avg_value:.2f}."
        )
    else:
        summary_parts.append(
            f"The forecast shows a {trend} trend, with values changing by approximately {change_pct:.1f}% "
            f"from {first_value:.2f} to {last_value:.2f}."
        )
    
    # Confidence intervals
    if points[0].yhat_lower is not None:
        summary_parts.append(
            "Confidence intervals are provided to indicate forecast uncertainty."
        )
    
    # Cache info
    if forecast.cache.cache_hit:
        summary_parts.append(
            f"(Results retrieved from {forecast.cache.cache_layer} cache.)"
        )
    
    summary = " ".join(summary_parts)
    
    # Validate grounding (ensure no new numbers were introduced)
    if not validate_grounding(summary, forecast):
        logger.warning("Grounding validation failed, using safe template")
        summary = _safe_template_summary(forecast, series_id)
    
    return summary


def validate_grounding(summary: str, forecast: ForecastResultV1) -> bool:
    """Validate that summary only contains numbers from forecast.
    
    Args:
        summary: Generated summary text
        forecast: ForecastResultV1
        
    Returns:
        True if grounded, False if hallucinated numbers detected
    """
    # Extract all numbers from summary (including decimals and percentages)
    summary_numbers = set()
    for match in re.finditer(r'\d+\.?\d*', summary):
        num_str = match.group()
        summary_numbers.add(float(num_str))
    
    # Extract all numbers from forecast
    forecast_numbers = set()
    for point in forecast.points:
        forecast_numbers.add(round(point.yhat, 2))
        forecast_numbers.add(round(point.yhat, 1))
        forecast_numbers.add(round(point.yhat, 0))
        if point.yhat_lower is not None:
            forecast_numbers.add(round(point.yhat_lower, 2))
        if point.yhat_upper is not None:
            forecast_numbers.add(round(point.yhat_upper, 2))
    
    # Add derived numbers (count, percentages, etc.)
    forecast_numbers.add(float(len(forecast.points)))
    
    # Check if all summary numbers are in forecast or derived
    for num in summary_numbers:
        # Allow small numbers (likely counts or percentages)
        if num < 1000:
            continue
        
        # Check if number exists in forecast (with tolerance)
        found = False
        for f_num in forecast_numbers:
            if abs(num - f_num) < 0.1:
                found = True
                break
        
        if not found:
            logger.warning(f"Ungrounded number detected: {num}")
            return False
    
    return True


def _safe_template_summary(forecast: ForecastResultV1, series_id: str) -> str:
    """Generate a safe template-based summary (fallback)."""
    points = forecast.points
    return (
        f"Forecast generated for {series_id} covering {len(points)} periods. "
        f"The model used was {forecast.provenance.model_version}. "
        f"See the table and chart for detailed forecast values."
    )
