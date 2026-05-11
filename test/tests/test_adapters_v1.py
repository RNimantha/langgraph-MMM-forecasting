"""Tests for model adapters."""
from __future__ import annotations

import uuid

import pandas as pd
import pytest

from app.service.adapters.baseline_adapter import BaselineAdapter
from app.service.adapters.meridian_adapter import MeridianAdapter
from app.service.adapters.robyn_adapter import RobynAdapter


@pytest.fixture
def sample_df():
    """Sample dataframe for testing."""
    dates = pd.date_range("2023-01-01", periods=30, freq="D")
    values = [100 + i * 0.5 for i in range(30)]
    return pd.DataFrame({"ds": dates, "y": values})


def test_baseline_adapter_predict(sample_df):
    """Test baseline adapter prediction."""
    adapter = BaselineAdapter()
    
    assert adapter.model_id == "baseline"
    assert adapter.supports_fit is False
    
    result = adapter.predict(
        df=sample_df,
        series_id="test_series",
        horizon=7,
        frequency="D",
        data_hash="test_hash",
        run_id=str(uuid.uuid4()),
    )
    
    assert len(result.points) == 7
    assert len(result.table) == 7
    assert result.provenance.model_version == adapter.model_version
    assert result.provenance.data_hash == "test_hash"
    assert result.cache.cache_hit is False


def test_baseline_adapter_no_fit(sample_df):
    """Test that baseline adapter doesn't support fitting."""
    adapter = BaselineAdapter()
    
    with pytest.raises(NotImplementedError):
        adapter.fit(sample_df, "test_series", "D")


def test_meridian_adapter_fit(sample_df):
    """Test Meridian adapter fit (mock mode)."""
    adapter = MeridianAdapter()
    
    assert adapter.model_id == "meridian"
    assert adapter.supports_fit is True
    
    artifact_id = adapter.fit(
        df=sample_df,
        series_id="test_series",
        frequency="D",
        trend_factor=1.05,
        channel_uplift=0.02,
    )
    
    assert artifact_id is not None
    assert len(artifact_id) > 0


def test_meridian_adapter_predict(sample_df):
    """Test Meridian adapter prediction."""
    adapter = MeridianAdapter()
    
    result = adapter.predict(
        df=sample_df,
        series_id="test_series",
        horizon=7,
        frequency="D",
        data_hash="test_hash",
        run_id=str(uuid.uuid4()),
    )
    
    assert len(result.points) == 7
    assert result.provenance.model_version == adapter.model_version
    assert "mode" in result.provenance.params_used


def test_robyn_adapter_fit(sample_df):
    """Test Robyn adapter fit (mock mode)."""
    adapter = RobynAdapter()
    
    assert adapter.model_id == "robyn"
    assert adapter.supports_fit is True
    
    artifact_id = adapter.fit(
        df=sample_df,
        series_id="test_series",
        frequency="D",
        spend_multiplier=1.1,
        decay=0.02,
    )
    
    assert artifact_id is not None
    assert len(artifact_id) > 0


def test_robyn_adapter_predict(sample_df):
    """Test Robyn adapter prediction."""
    adapter = RobynAdapter()
    
    result = adapter.predict(
        df=sample_df,
        series_id="test_series",
        horizon=7,
        frequency="D",
        data_hash="test_hash",
        run_id=str(uuid.uuid4()),
    )
    
    assert len(result.points) == 7
    assert result.provenance.model_version == adapter.model_version
    assert "mode" in result.provenance.params_used
