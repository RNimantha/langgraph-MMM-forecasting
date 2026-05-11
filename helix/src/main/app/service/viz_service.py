"""Visualization service for creating Plotly specs."""
from __future__ import annotations

from typing import Any, Dict

from src.main.app.graphs_orchestration.tools.contracts_v1 import ForecastResultV1, VizResultV1
from src.main.app.utils.utils import get_logger

logger = get_logger("viz_service")


def create_forecast_viz(forecast: ForecastResultV1, series_id: str) -> VizResultV1:
    """Create a Plotly visualization spec for forecast results.
    
    Args:
        forecast: ForecastResultV1
        series_id: Series identifier for title
        
    Returns:
        VizResultV1 with Plotly JSON spec
    """
    logger.info(f"Creating visualization for {series_id}")
    
    # Extract dates and values
    dates = [p.ds.strftime("%Y-%m-%d") for p in forecast.points]
    yhats = [p.yhat for p in forecast.points]
    yhat_lowers = [p.yhat_lower for p in forecast.points if p.yhat_lower is not None]
    yhat_uppers = [p.yhat_upper for p in forecast.points if p.yhat_upper is not None]
    
    # Build Plotly spec
    traces = []
    
    # Main forecast line
    traces.append({
        "type": "scatter",
        "mode": "lines+markers",
        "name": "Forecast",
        "x": dates,
        "y": yhats,
        "line": {"color": "blue", "width": 2},
        "marker": {"size": 6},
    })
    
    # Confidence interval (if available)
    if yhat_lowers and yhat_uppers and len(yhat_lowers) == len(dates):
        # Upper bound
        traces.append({
            "type": "scatter",
            "mode": "lines",
            "name": "Upper CI",
            "x": dates,
            "y": yhat_uppers,
            "line": {"color": "rgba(0,100,200,0.2)", "width": 0},
            "showlegend": False,
        })
        
        # Lower bound with fill
        traces.append({
            "type": "scatter",
            "mode": "lines",
            "name": "Lower CI",
            "x": dates,
            "y": yhat_lowers,
            "fill": "tonexty",
            "fillcolor": "rgba(0,100,200,0.2)",
            "line": {"color": "rgba(0,100,200,0.2)", "width": 0},
            "showlegend": False,
        })
    
    # Layout
    layout = {
        "title": f"Forecast for {series_id}",
        "xaxis": {
            "title": "Date",
            "showgrid": True,
        },
        "yaxis": {
            "title": "Value",
            "showgrid": True,
        },
        "hovermode": "x unified",
        "template": "plotly_white",
    }
    
    plotly_spec = {
        "data": traces,
        "layout": layout,
    }
    
    return VizResultV1(plotly_spec=plotly_spec)
