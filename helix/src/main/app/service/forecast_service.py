from __future__ import annotations

from datetime import datetime, timedelta
from typing import List

import pandas as pd

from src.main.app.dao.data.demo_data import get_series
from src.main.app.graphs_orchestration.tools.base import ForecastRequest, ForecastResult, ForecastRow, ToolError
from src.main.app.utils.utils import get_logger

logger = get_logger("forecast_service")


def _reindex_history(points: List, frequency: str) -> pd.Series:
    df = pd.DataFrame([{"date": p.date, "value": p.value} for p in points])
    df = df.sort_values("date")
    freq = frequency.upper()
    start, end = df["date"].min(), df["date"].max()
    full_index = pd.date_range(start=start, end=end, freq=freq)
    df = df.set_index("date").reindex(full_index)
    df["value"] = df["value"].interpolate().ffill().bfill()
    return df["value"]


def _seasonal_naive_forecast(history: pd.Series, horizon: int, frequency: str) -> List[ForecastRow]:
    freq = frequency.upper()
    seasonal_period = 7 if freq.startswith("D") else 4
    pattern = history.tail(seasonal_period).to_list()
    if not pattern:
        raise ToolError("Insufficient history for forecasting")
    # Estimate spread using rolling std over pattern length
    rolling_std = history.rolling(window=seasonal_period, min_periods=1).std().iloc[-1]
    spread = rolling_std if pd.notna(rolling_std) else history.std()
    spread = float(spread if pd.notna(spread) else 1.0)

    last_date = history.index[-1]
    rows: List[ForecastRow] = []
    for i in range(1, horizon + 1):
        pattern_idx = (i - 1) % len(pattern)
        yhat = float(pattern[pattern_idx])
        next_date = last_date + pd.tseries.frequencies.to_offset(freq) * i
        lower = yhat - 1.28 * spread
        upper = yhat + 1.28 * spread
        rows.append(
            ForecastRow(
                date=next_date.to_pydatetime() if hasattr(next_date, "to_pydatetime") else next_date,
                yhat=yhat,
                yhat_lower=lower,
                yhat_upper=upper,
            )
        )
    return rows


def run_baseline_forecast(request: ForecastRequest) -> ForecastResult:
    logger.info("Running baseline forecast for %s", request.series_id)
    history_points = get_series(request.series_id, request.frequency)
    if not history_points:
        raise ToolError("No historical data available")
    history_series = _reindex_history(history_points, request.frequency)
    rows = _seasonal_naive_forecast(history_series, request.horizon, request.frequency)
    result = ForecastResult(
        series_id=request.series_id,
        model="baseline_seasonal_naive",
        horizon=request.horizon,
        frequency=request.frequency,
        rows=rows,
        metadata={
            "pattern_length": 7 if request.frequency.upper().startswith("D") else 4,
            "spread_method": "rolling_std_heuristic",
            "history_points": len(history_points),
        },
    )
    return result


def run_meridian_forecast(request: ForecastRequest) -> ForecastResult:
    if request.horizon <= 0:
        raise ToolError("horizon must be positive")
    logger.info("Running Meridian adapter for %s", request.series_id)
    base_result = run_baseline_forecast(request)
    trend_factor = float(request.model_params.get("trend_factor", 1.05))
    uplift = float(request.model_params.get("channel_uplift", 0.02))

    transformed_rows: List[ForecastRow] = []
    for idx, row in enumerate(base_result.rows, start=1):
        growth = trend_factor ** (idx / max(1, request.horizon))
        yhat = row.yhat * growth * (1 + uplift)
        transformed_rows.append(
            ForecastRow(
                date=row.date,
                yhat=yhat,
                yhat_lower=row.yhat_lower * (1 + uplift) if row.yhat_lower is not None else None,
                yhat_upper=row.yhat_upper * (1 + uplift) if row.yhat_upper is not None else None,
            )
        )

    return ForecastResult(
        series_id=base_result.series_id,
        model="meridian_poc_adapter",
        horizon=request.horizon,
        frequency=request.frequency,
        rows=transformed_rows,
        metadata={
            "note": "Meridian adapter PoC; replace with real Meridian integration.",
            "trend_factor": trend_factor,
            "channel_uplift": uplift,
            "base_model": base_result.model,
        },
    )


def run_robyn_forecast(request: ForecastRequest) -> ForecastResult:
    if request.horizon <= 0:
        raise ToolError("horizon must be positive")
    logger.info("Running Robyn adapter for %s", request.series_id)
    base_result = run_baseline_forecast(request)
    spend_multiplier = float(request.model_params.get("spend_multiplier", 1.1))
    decay = float(request.model_params.get("decay", 0.02))

    rows: List[ForecastRow] = []
    for idx, row in enumerate(base_result.rows, start=1):
        decay_factor = (1 - decay) ** idx
        yhat = row.yhat * spend_multiplier * decay_factor
        rows.append(
            ForecastRow(
                date=row.date,
                yhat=yhat,
                yhat_lower=row.yhat_lower * decay_factor if row.yhat_lower is not None else None,
                yhat_upper=row.yhat_upper * decay_factor if row.yhat_upper is not None else None,
            )
        )

    return ForecastResult(
        series_id=base_result.series_id,
        model="robyn_poc_adapter",
        horizon=request.horizon,
        frequency=request.frequency,
        rows=rows,
        metadata={
            "note": "Robyn adapter PoC; replace with real Robyn inference.",
            "spend_multiplier": spend_multiplier,
            "decay": decay,
            "base_model": base_result.model,
        },
    )
