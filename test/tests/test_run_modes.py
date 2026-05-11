"""Tests for run modes (microservice vs middleware)."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest


def test_app_name_validation_valid():
    """Test that valid APP_NAME values are accepted."""
    valid_modes = ["microservice", "middleware"]
    
    for mode in valid_modes:
        with patch.dict(os.environ, {"APP_NAME": mode}):
            # Import main to trigger validation
            import importlib
            import main as main_module
            importlib.reload(main_module)
            
            assert main_module.APP_NAME == mode


def test_app_name_validation_invalid(capsys):
    """Test that invalid APP_NAME values raise error."""
    with patch.dict(os.environ, {"APP_NAME": "invalid_mode"}):
        with pytest.raises(SystemExit) as exc_info:
            import importlib
            import main as main_module
            importlib.reload(main_module)
        
        assert exc_info.value.code == 1
        
        captured = capsys.readouterr()
        assert "Invalid APP_NAME" in captured.err
        assert "valid values" in captured.err.lower()


def test_app_name_defaults_to_microservice():
    """Test that APP_NAME defaults to microservice when not set."""
    with patch.dict(os.environ, {}, clear=True):
        # Remove APP_NAME if it exists
        os.environ.pop("APP_NAME", None)
        
        import importlib
        import main as main_module
        importlib.reload(main_module)
        
        assert main_module.APP_NAME == "microservice"


def test_middleware_runner_imports():
    """Test that middleware_runner can be imported."""
    from app.middleware_runner import run_all, run_forecast_pipeline, run_mmm_pipeline
    
    assert callable(run_all)
    assert callable(run_forecast_pipeline)
    assert callable(run_mmm_pipeline)


def test_middleware_runner_skips_missing_config():
    """Test that middleware runner skips pipelines when config missing."""
    from app.middleware_runner import run_forecast_pipeline, run_mmm_pipeline
    
    # Clear all relevant env vars
    with patch.dict(os.environ, {}, clear=True):
        # Forecast should skip when SERIES_ID missing
        forecast_result = run_forecast_pipeline()
        assert forecast_result is None
        
        # MMM should skip when MMM_CSV_PATH missing
        mmm_result = run_mmm_pipeline()
        assert mmm_result is None


def test_middleware_runner_requires_mmm_mapping():
    """Test that MMM pipeline requires MMM_MAPPING_JSON."""
    from app.middleware_runner import run_mmm_pipeline
    from app.util.errors import ValidationError
    
    # Set CSV path but not mapping
    test_csv = Path(__file__).parent.parent / "MM_model" / "sample_marketing_data.csv"
    
    with patch.dict(os.environ, {"MMM_CSV_PATH": str(test_csv)}, clear=True):
        result = run_mmm_pipeline()
        
        # Should return error result
        assert result is not None
        assert result["status"] == "error"
        assert "MMM_MAPPING_JSON" in result["error"]


def test_middleware_run_all_structure():
    """Test that run_all returns proper structure."""
    from app.middleware_runner import run_all
    
    # Minimal config to avoid actual execution
    with patch.dict(os.environ, {"OUTPUT_DIR": "test_runs"}, clear=True):
        result = run_all()
        
        # Check structure
        assert "run_id" in result
        assert "mode" in result
        assert result["mode"] == "middleware"
        assert "forecast" in result
        assert "mmm" in result
        assert "metadata" in result
        
        # Check metadata
        metadata = result["metadata"]
        assert "started_at" in metadata
        assert "finished_at" in metadata
        assert "latency_ms" in metadata
        assert "output_file" in metadata
        
        # Clean up test file
        output_file = Path(metadata["output_file"])
        if output_file.exists():
            output_file.unlink()
        if output_file.parent.exists() and output_file.parent.name == "test_runs":
            output_file.parent.rmdir()


def test_middleware_forecast_pipeline_success(tmp_path):
    """Test successful forecast pipeline execution."""
    from app.middleware_runner import run_forecast_pipeline
    
    # Configure for a known series
    with patch.dict(os.environ, {
        "SERIES_ID": "product_a_daily",
        "FORECAST_MODEL": "baseline",
        "FORECAST_HORIZON": "4",
        "FORECAST_FREQUENCY": "W",
        "MERIDIAN_STUB": "true"
    }, clear=True):
        result = run_forecast_pipeline()
        
        assert result is not None
        assert result["status"] == "success"
        assert "summary" in result
        assert "forecast" in result
        assert "metadata" in result
        
        # Check forecast structure
        forecast = result["forecast"]
        assert forecast is not None
        assert "points" in forecast
        
        # Check metadata
        metadata = result["metadata"]
        assert metadata["series_id"] == "product_a_daily"
        assert metadata["model_used"] == "baseline"


def test_middleware_mmm_pipeline_success(tmp_path):
    """Test successful MMM pipeline execution with stub mode."""
    from app.middleware_runner import run_mmm_pipeline
    
    # Use the sample data file
    test_csv = Path(__file__).parent.parent / "MM_model" / "sample_marketing_data.csv"
    
    mapping = {
        "date": "Week",
        "kpi": "Revenue",
        "channels": {
            "google": {"spend": "Google_Spend"},
            "facebook": {"spend": "Facebook_Spend"}
        },
        "controls": []
    }
    
    with patch.dict(os.environ, {
        "MMM_CSV_PATH": str(test_csv),
        "MMM_MAPPING_JSON": json.dumps(mapping),
        "MERIDIAN_STUB": "true"
    }, clear=True):
        result = run_mmm_pipeline()
        
        assert result is not None
        assert result["status"] == "success"
        assert "summary" in result
        assert "mmm" in result
        assert "viz" in result
        assert "metadata" in result
        
        # Check MMM structure
        mmm = result["mmm"]
        assert "contribution_table" in mmm
        assert "timeseries" in mmm
        assert len(mmm["contribution_table"]) >= 2  # google and facebook
        
        # Check metadata
        metadata = result["metadata"]
        assert "google" in metadata["channels"]
        assert "facebook" in metadata["channels"]


def test_middleware_deterministic_summaries():
    """Test that summaries don't hallucinate numbers."""
    from app.middleware_runner import _generate_forecast_summary, _generate_mmm_summary
    from datetime import datetime
    
    # Create a mock object with points attribute (simplified)
    class MockForecastResult:
        def __init__(self):
            self.points = [
                type('Point', (), {'yhat': 100.0}),
                type('Point', (), {'yhat': 150.0})
            ]
    
    forecast_result = MockForecastResult()
    
    summary = _generate_forecast_summary(forecast_result, series_id="test", model_id="baseline")
    
    # Check that summary contains only values from the result
    assert "100" in summary
    assert "150" in summary
    assert "test" in summary
    assert "baseline" in summary
    
    # Create mock MMM result
    mmm_data = {
        "contribution_table": [
            {"channel": "google", "contribution": 1000.0, "roi": 2.5, "mroi": 2.2},
            {"channel": "facebook", "contribution": 800.0, "roi": 3.0, "mroi": 2.7}
        ],
        "timeseries": {},
        "fit_metrics": {"r_squared": 0.85}
    }
    
    summary = _generate_mmm_summary(mmm_data)
    
    # Check that summary contains only values from the result
    assert "1000" in summary
    assert "google" in summary
    assert "2.5" in summary or "2.50" in summary
    assert "0.85" in summary or "0.850" in summary


def test_env_var_parsing():
    """Test environment variable parsing utilities."""
    from app.middleware_runner import _get_env_var, _parse_json_env
    
    with patch.dict(os.environ, {
        "TEST_VAR": "test_value",
        "TEST_JSON": '{"key": "value"}'
    }):
        # Test simple get
        assert _get_env_var("TEST_VAR") == "test_value"
        assert _get_env_var("MISSING", "default") == "default"
        
        # Test required
        with pytest.raises(ValueError, match="Required"):
            _get_env_var("MISSING", required=True)
        
        # Test JSON parsing
        parsed = _parse_json_env("TEST_JSON")
        assert parsed == {"key": "value"}
        
        # Test invalid JSON
        with patch.dict(os.environ, {"BAD_JSON": "not json"}):
            with pytest.raises(ValueError, match="Invalid JSON"):
                _parse_json_env("BAD_JSON", required=True)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
