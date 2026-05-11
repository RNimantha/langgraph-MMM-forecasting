from __future__ import annotations

from app.service.cache_service import ForecastCache
from app.tools.base import ForecastRequest
from app.service.forecast_service import run_baseline_forecast, run_meridian_forecast


def test_baseline_returns_rows():
    req = ForecastRequest(series_id="product_b_weekly", horizon=6, frequency="W")
    result = run_baseline_forecast(req)
    assert result.horizon == 6
    assert len(result.rows) == 6
    assert all(row.yhat is not None for row in result.rows)
    assert "pattern_length" in result.metadata


def test_meridian_deterministic_and_metadata():
    req = ForecastRequest(series_id="product_a_daily", horizon=5, frequency="D")
    result1 = run_meridian_forecast(req)
    result2 = run_meridian_forecast(req)
    assert result1.model == "meridian_poc_adapter"
    assert result1.metadata["note"].startswith("Meridian adapter")
    assert [r.yhat for r in result1.rows] == [r.yhat for r in result2.rows]


def test_cache_hits():
    cache = ForecastCache()
    req = ForecastRequest(series_id="product_a_daily", horizon=3, frequency="D")
    result = run_baseline_forecast(req)
    cache.set(req, "baseline", result)
    cached = cache.get(req, "baseline")
    assert cached is not None
    assert cached.rows[0].yhat == result.rows[0].yhat

