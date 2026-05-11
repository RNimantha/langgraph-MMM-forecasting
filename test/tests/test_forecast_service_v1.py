"""Tests for forecast service v1."""
from __future__ import annotations

import pytest

from app.service.forecast_service_v1 import ForecastServiceV1
from app.tools.contracts_v1 import ForecastRequestV1


def test_forecast_service_baseline():
    """Test forecast service with baseline model."""
    service = ForecastServiceV1()
    
    request = ForecastRequestV1(
        message="Test forecast",
        series_id="product_b_weekly",
        horizon=4,
        frequency="W",
        model_id="baseline",
    )
    
    result = service.forecast(request)
    
    assert len(result.points) == 4
    assert len(result.table) == 4
    assert result.provenance.model_version is not None
    assert result.cache.cache_key != ""


def test_forecast_service_caching():
    """Test that caching works (L1)."""
    service = ForecastServiceV1()
    
    request = ForecastRequestV1(
        message="Test forecast",
        series_id="product_b_weekly",
        horizon=4,
        frequency="W",
        model_id="baseline",
    )
    
    # First call - cache miss
    result1 = service.forecast(request)
    assert result1.cache.cache_hit is False
    
    # Second call - cache hit
    result2 = service.forecast(request)
    assert result2.cache.cache_hit is True
    assert result2.cache.cache_layer == "memory"


def test_forecast_service_meridian():
    """Test forecast service with Meridian model."""
    service = ForecastServiceV1()
    
    request = ForecastRequestV1(
        message="Test Meridian forecast",
        series_id="product_b_weekly",
        horizon=4,
        frequency="W",
        model_id="meridian",
    )
    
    result = service.forecast(request)
    
    assert len(result.points) == 4
    assert result.provenance.model_version.startswith("1.0.0")


def test_forecast_service_clear_cache():
    """Test cache clearing."""
    service = ForecastServiceV1()
    
    request = ForecastRequestV1(
        message="Test forecast",
        series_id="product_b_weekly",
        horizon=4,
        frequency="W",
        model_id="baseline",
    )
    
    # Populate cache
    service.forecast(request)
    assert len(service._memory_cache) > 0
    
    # Clear cache
    service.clear_cache()
    assert len(service._memory_cache) == 0
