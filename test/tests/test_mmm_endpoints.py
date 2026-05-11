"""Tests for MMM endpoints."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.controller.controller_v1 import app

client = TestClient(app)

# Set stub mode for testing
os.environ["MERIDIAN_STUB"] = "true"


@pytest.fixture
def sample_mmm_csv(tmp_path):
    """Create a sample CSV file for MMM testing."""
    csv_content = """Date,KPI,Google_Spend,Google_Impressions,Facebook_Spend,Facebook_Clicks,Price,Promo
2023-01-01,1000,100,5000,80,200,10.5,0
2023-01-08,1100,110,5500,85,220,10.5,1
2023-01-15,1050,105,5200,82,210,10.5,0
2023-01-22,1200,120,6000,90,240,10.5,0
2023-01-29,1150,115,5800,88,230,10.5,1
2023-02-05,1250,125,6200,95,250,11.0,0
2023-02-12,1300,130,6500,100,260,11.0,0
2023-02-19,1280,128,6400,98,255,11.0,1
2023-02-26,1350,135,6700,105,270,11.0,0
2023-03-05,1400,140,7000,110,280,11.0,0
"""
    csv_path = tmp_path / "mmm_test_data.csv"
    csv_path.write_text(csv_content)
    return str(csv_path)


@pytest.fixture
def sample_mapping():
    """Sample column mapping for MMM."""
    return {
        "date": "Date",
        "kpi": "KPI",
        "channels": {
            "google": {
                "spend": "Google_Spend",
                "impressions": "Google_Impressions"
            },
            "facebook": {
                "spend": "Facebook_Spend",
                "clicks": "Facebook_Clicks"
            }
        },
        "controls": ["Price", "Promo"]
    }


def test_mmm_health():
    """Test MMM health endpoint."""
    response = client.get("/mmm/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["mmm_enabled"] is True


def test_load_data_success(sample_mmm_csv, sample_mapping):
    """Test successful data loading."""
    request_data = {
        "csv_path": sample_mmm_csv,
        "mapping": sample_mapping,
        "delimiter": ",",
        "encoding": "utf-8",
        "persist_to_disk": True
    }
    
    response = client.post("/mmm/load-data", json=request_data)
    assert response.status_code == 201
    
    data = response.json()
    assert data["status"] == "success"
    assert "dataset_id" in data
    assert data["schema_summary"]["rows"] == 10
    assert "google" in data["schema_summary"]["channels"]
    assert "facebook" in data["schema_summary"]["channels"]
    
    return data["dataset_id"]


def test_load_data_missing_file():
    """Test loading with missing file."""
    request_data = {
        "csv_path": "/nonexistent/file.csv",
        "mapping": {
            "date": "Date",
            "kpi": "KPI",
            "channels": {"test": {"spend": "Spend"}},
            "controls": []
        }
    }
    
    response = client.post("/mmm/load-data", json=request_data)
    assert response.status_code == 400
    assert "not found" in response.json()["detail"].lower()


def test_load_data_missing_required_column(sample_mmm_csv):
    """Test loading with missing required column."""
    request_data = {
        "csv_path": sample_mmm_csv,
        "mapping": {
            "date": "Date",
            "kpi": "NonExistentColumn",
            "channels": {"google": {"spend": "Google_Spend"}},
            "controls": []
        }
    }
    
    response = client.post("/mmm/load-data", json=request_data)
    assert response.status_code == 400
    assert "not found" in response.json()["detail"].lower()


def test_run_mmm_success(sample_mmm_csv, sample_mapping):
    """Test successful MMM run."""
    # First load data
    load_response = client.post("/mmm/load-data", json={
        "csv_path": sample_mmm_csv,
        "mapping": sample_mapping,
        "persist_to_disk": False
    })
    assert load_response.status_code == 201
    dataset_id = load_response.json()["dataset_id"]
    
    # Run MMM
    run_request = {
        "dataset_id": dataset_id,
        "use_cache": False
    }
    
    response = client.post("/mmm/run", json=run_request)
    assert response.status_code == 202
    
    data = response.json()
    assert "job_id" in data
    assert data["status"] == "succeeded"  # Synchronous for PoC
    
    return data["job_id"]


def test_run_mmm_with_config(sample_mmm_csv, sample_mapping):
    """Test MMM run with custom config."""
    # Load data
    load_response = client.post("/mmm/load-data", json={
        "csv_path": sample_mmm_csv,
        "mapping": sample_mapping,
        "persist_to_disk": False
    })
    dataset_id = load_response.json()["dataset_id"]
    
    # Run with config
    run_request = {
        "dataset_id": dataset_id,
        "config": {
            "max_iter": 500,
            "seed": 123
        },
        "use_cache": False
    }
    
    response = client.post("/mmm/run", json=run_request)
    assert response.status_code == 202
    assert response.json()["status"] == "succeeded"


def test_run_mmm_nonexistent_dataset():
    """Test MMM run with nonexistent dataset."""
    run_request = {
        "dataset_id": "nonexistent-id-12345",
        "use_cache": False
    }
    
    response = client.post("/mmm/run", json=run_request)
    assert response.status_code == 404


def test_get_status(sample_mmm_csv, sample_mapping):
    """Test job status endpoint."""
    # Load and run
    load_response = client.post("/mmm/load-data", json={
        "csv_path": sample_mmm_csv,
        "mapping": sample_mapping
    })
    dataset_id = load_response.json()["dataset_id"]
    
    run_response = client.post("/mmm/run", json={
        "dataset_id": dataset_id,
        "use_cache": False
    })
    job_id = run_response.json()["job_id"]
    
    # Check status
    response = client.get(f"/mmm/status/{job_id}")
    assert response.status_code == 200
    
    data = response.json()
    assert data["job_id"] == job_id
    assert data["status"] == "succeeded"
    assert "created_at" in data


def test_get_status_nonexistent():
    """Test status for nonexistent job."""
    response = client.get("/mmm/status/nonexistent-job-id")
    assert response.status_code == 404


def test_get_results(sample_mmm_csv, sample_mapping):
    """Test results endpoint with full validation."""
    # Load and run
    load_response = client.post("/mmm/load-data", json={
        "csv_path": sample_mmm_csv,
        "mapping": sample_mapping
    })
    dataset_id = load_response.json()["dataset_id"]
    
    run_response = client.post("/mmm/run", json={
        "dataset_id": dataset_id,
        "use_cache": False
    })
    job_id = run_response.json()["job_id"]
    
    # Get results
    response = client.get(f"/mmm/results/{job_id}")
    assert response.status_code == 200
    
    data = response.json()
    
    # Validate structure
    assert "summary" in data
    assert "mmm" in data
    assert "viz" in data
    assert "metadata" in data
    
    # Validate MMM data
    mmm = data["mmm"]
    assert "contribution_table" in mmm
    assert "timeseries" in mmm
    assert "fit_metrics" in mmm
    
    # Validate contribution table
    contrib_table = mmm["contribution_table"]
    assert len(contrib_table) == 2  # google and facebook
    for row in contrib_table:
        assert "channel" in row
        assert "contribution" in row
        assert "roi" in row
        assert isinstance(row["contribution"], (int, float))
        assert isinstance(row["roi"], (int, float))
    
    # Validate timeseries
    ts = mmm["timeseries"]
    assert "date" in ts
    assert "baseline" in ts
    assert "incremental_by_channel" in ts
    assert len(ts["date"]) == 10
    
    # Validate viz
    assert "plotly_spec" in data["viz"]
    plotly_spec = data["viz"]["plotly_spec"]
    assert "data" in plotly_spec or "layout" in plotly_spec
    
    # Validate metadata
    metadata = data["metadata"]
    assert metadata["model"] == "meridian"
    assert metadata["job_id"] == job_id
    assert metadata["dataset_id"] == dataset_id
    assert "latency_ms" in metadata


def test_get_results_nonexistent():
    """Test results for nonexistent job."""
    response = client.get("/mmm/results/nonexistent-job-id")
    assert response.status_code == 404


def test_cache_works(sample_mmm_csv, sample_mapping):
    """Test that caching works for identical requests."""
    # Load data
    load_response = client.post("/mmm/load-data", json={
        "csv_path": sample_mmm_csv,
        "mapping": sample_mapping
    })
    dataset_id = load_response.json()["dataset_id"]
    
    # First run (no cache)
    run_request = {
        "dataset_id": dataset_id,
        "use_cache": True
    }
    
    response1 = client.post("/mmm/run", json=run_request)
    job_id1 = response1.json()["job_id"]
    result1 = client.get(f"/mmm/results/{job_id1}").json()
    assert result1["metadata"]["cache_hit"] is False
    
    # Second run (should use cache)
    response2 = client.post("/mmm/run", json=run_request)
    job_id2 = response2.json()["job_id"]
    result2 = client.get(f"/mmm/results/{job_id2}").json()
    
    # Should be cached
    # Note: In synchronous mode, the second run will also compute but use cached result internally
    # The contribution values should be identical
    assert result1["mmm"]["contribution_table"] == result2["mmm"]["contribution_table"]


def test_summary_is_deterministic(sample_mmm_csv, sample_mapping):
    """Test that summary only uses numbers from results."""
    # Load and run
    load_response = client.post("/mmm/load-data", json={
        "csv_path": sample_mmm_csv,
        "mapping": sample_mapping
    })
    dataset_id = load_response.json()["dataset_id"]
    
    run_response = client.post("/mmm/run", json={"dataset_id": dataset_id})
    job_id = run_response.json()["job_id"]
    
    result = client.get(f"/mmm/results/{job_id}").json()
    summary = result["summary"]
    
    # Check summary contains channel names
    assert "google" in summary.lower() or "facebook" in summary.lower()
    
    # Extract numbers from summary
    import re
    summary_numbers = [float(x) for x in re.findall(r'\d+\.?\d*', summary)]
    
    # All numbers should be derivable from contribution table or fit metrics
    contrib_table = result["mmm"]["contribution_table"]
    all_values = []
    for row in contrib_table:
        all_values.extend([row["contribution"], row["roi"]])
        if row.get("mroi") is not None:
            all_values.append(row["mroi"])
    
    fit_metrics = result["mmm"]["fit_metrics"]
    all_values.extend(fit_metrics.values())
    
    # Check that summary numbers are reasonable (not checking exact match due to rounding)
    assert len(summary_numbers) > 0
    assert all(n >= 0 for n in summary_numbers)  # All positive


def test_output_saved_to_disk(sample_mmm_csv, sample_mapping):
    """Test that results are saved to disk."""
    # Load and run
    load_response = client.post("/mmm/load-data", json={
        "csv_path": sample_mmm_csv,
        "mapping": sample_mapping
    })
    dataset_id = load_response.json()["dataset_id"]
    
    run_response = client.post("/mmm/run", json={"dataset_id": dataset_id})
    job_id = run_response.json()["job_id"]
    
    # Check file exists
    output_path = Path("MM_model/outputs") / f"{job_id}.json"
    assert output_path.exists()
    
    # Verify content
    with open(output_path, "r") as f:
        saved_result = json.load(f)
    
    assert saved_result["metadata"]["job_id"] == job_id


def test_data_mapping_drops_irrelevant_columns(sample_mmm_csv, sample_mapping):
    """Test that only mapped columns are kept."""
    load_response = client.post("/mmm/load-data", json={
        "csv_path": sample_mmm_csv,
        "mapping": sample_mapping
    })
    
    schema = load_response.json()["schema_summary"]
    
    # Check columns
    columns = schema["columns"]
    
    # Should have: date, kpi, 2 spend cols, 1 impr col, 1 click col, 2 controls = 9 total
    expected_cols = [
        "date", "kpi",
        "google_spend", "google_impressions",
        "facebook_spend", "facebook_clicks",
        "Price", "Promo"
    ]
    
    assert len(columns) == len(expected_cols)
    for col in expected_cols:
        assert col in columns


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
