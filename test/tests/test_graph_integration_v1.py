"""Integration tests for LangGraph DAG v1."""
from __future__ import annotations

import pytest

from app.service.graph_service_v1 import run_graph_v1


def test_graph_baseline_forecast():
    """Test full graph execution with baseline."""
    state = run_graph_v1(
        message="Forecast weekly sales for next 8 weeks",
        series_id="product_b_weekly",
        horizon=8,
        frequency="W",
        model="baseline",
    )
    
    # Check state
    assert state.tool_result is not None
    assert len(state.tool_result.points) == 8
    assert state.response_text != ""
    assert "forecast" in state.response_text.lower() or "trend" in state.response_text.lower()
    assert len(state.errors) == 0
    
    # Check debug info
    assert "route" in state.debug
    assert "latency_ms" in state.debug


def test_graph_meridian_forecast():
    """Test full graph execution with Meridian."""
    state = run_graph_v1(
        message="Use Meridian to forecast for 6 weeks",
        series_id="product_b_weekly",
        horizon=6,
        frequency="W",
        model="meridian",
    )
    
    assert state.tool_result is not None
    assert len(state.tool_result.points) == 6
    assert state.response_text != ""
    assert len(state.errors) == 0


def test_graph_robyn_forecast():
    """Test full graph execution with Robyn."""
    state = run_graph_v1(
        message="Use Robyn to forecast for 5 weeks",
        series_id="product_b_weekly",
        horizon=5,
        frequency="W",
        model="robyn",
    )
    
    assert state.tool_result is not None
    assert len(state.tool_result.points) == 5
    assert state.response_text != ""
    assert len(state.errors) == 0


def test_graph_with_thread_id():
    """Test graph execution with thread_id for persistence."""
    thread_id = "test_thread_123"
    
    state = run_graph_v1(
        message="Forecast for 4 weeks",
        series_id="product_b_weekly",
        horizon=4,
        frequency="W",
        model="baseline",
        thread_id=thread_id,
    )
    
    assert state.tool_result is not None
    assert state.debug.get("thread_id") == thread_id


def test_graph_viz_generation():
    """Test that visualization is generated."""
    state = run_graph_v1(
        message="Forecast for 4 weeks",
        series_id="product_b_weekly",
        horizon=4,
        frequency="W",
        model="baseline",
    )
    
    # Check viz was generated
    assert "viz_result" in state.debug
    viz_data = state.debug["viz_result"]
    assert "plotly_spec" in viz_data
    assert "data" in viz_data["plotly_spec"]
    assert "layout" in viz_data["plotly_spec"]
