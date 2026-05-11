"""API tests for v1 endpoints."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.controller.controller_v1 import app


@pytest.fixture
def client():
    """Test client fixture."""
    return TestClient(app)


def test_health_endpoint(client):
    """Test health endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data


def test_models_endpoint(client):
    """Test models listing endpoint."""
    response = client.get("/models")
    assert response.status_code == 200
    data = response.json()
    assert "models" in data
    assert len(data["models"]) >= 1  # At least baseline


def test_chat_endpoint_baseline(client):
    """Test chat endpoint with baseline model."""
    response = client.post(
        "/chat",
        json={
            "message": "Forecast weekly sales for next 6 weeks",
            "series_id": "product_b_weekly",
            "horizon": 6,
            "frequency": "W",
            "model": "baseline",
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    
    # Check response structure
    assert "summary" in data
    assert "forecast" in data
    assert "viz" in data
    assert "metadata" in data
    
    # Check forecast
    assert len(data["forecast"]["points"]) == 6
    assert len(data["forecast"]["table"]) == 6
    assert "provenance" in data["forecast"]
    assert "cache" in data["forecast"]
    
    # Check viz
    assert "plotly_spec" in data["viz"]
    
    # Check metadata
    assert data["metadata"]["model_used"] == "baseline"
    assert data["metadata"]["horizon"] == 6


def test_chat_endpoint_meridian(client):
    """Test chat endpoint with Meridian model."""
    response = client.post(
        "/chat",
        json={
            "message": "Use Meridian to forecast",
            "series_id": "product_b_weekly",
            "horizon": 4,
            "frequency": "W",
            "model": "meridian",
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["metadata"]["model_used"] == "meridian"


def test_chat_endpoint_validation_error(client):
    """Test chat endpoint with invalid input."""
    response = client.post(
        "/chat",
        json={
            "message": "Forecast",
            "series_id": "nonexistent_series",
            "horizon": 4,
            "frequency": "W",
            "model": "baseline",
        }
    )
    
    # Should return error (400 or 500)
    assert response.status_code in [400, 500]


def test_clear_cache_endpoint(client):
    """Test cache clearing endpoint."""
    response = client.post("/clear_cache")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
