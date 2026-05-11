"""Visualization builder for MMM results - creates Plotly JSON specs."""
from __future__ import annotations

from typing import Any, Dict, List

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src.main.app.utils.utils import get_logger

logger = get_logger("mmm_viz_builder")


def build_mmm_viz(mmm_data: Dict[str, Any]) -> Dict[str, Any]:
    """Build Plotly JSON specification for MMM results.
    
    Creates a visualization with:
    1. Stacked area chart showing contributions over time
    2. Bar chart showing ROI by channel
    
    Args:
        mmm_data: MMM result dictionary from output_parser
        
    Returns:
        Plotly JSON spec as dictionary
    """
    logger.info("Building MMM visualization")
    
    contribution_table = mmm_data["contribution_table"]
    timeseries = mmm_data["timeseries"]
    
    # Create subplot figure with 2 rows
    fig = make_subplots(
        rows=2, cols=1,
        subplot_titles=("Marketing Contribution Over Time", "Return on Investment by Channel"),
        specs=[[{"type": "scatter"}], [{"type": "bar"}]],
        vertical_spacing=0.15,
        row_heights=[0.6, 0.4]
    )
    
    # Plot 1: Stacked area chart for contributions over time
    dates = timeseries["date"]
    
    # Add baseline
    fig.add_trace(
        go.Scatter(
            x=dates,
            y=timeseries["baseline"],
            name="Baseline",
            mode="lines",
            stackgroup="one",
            fillcolor="rgba(180,180,180,0.5)",
            line=dict(width=0.5, color="rgba(180,180,180,0.8)")
        ),
        row=1, col=1
    )
    
    # Add channel contributions
    incremental = timeseries.get("incremental_by_channel", {})
    colors = _get_color_palette(len(incremental))
    
    for idx, (channel, values) in enumerate(incremental.items()):
        fig.add_trace(
            go.Scatter(
                x=dates,
                y=values,
                name=channel.replace("_", " ").title(),
                mode="lines",
                stackgroup="one",
                fillcolor=colors[idx],
                line=dict(width=0.5)
            ),
            row=1, col=1
        )
    
    # Plot 2: ROI bar chart
    channels = [item["channel"].replace("_", " ").title() for item in contribution_table]
    rois = [item["roi"] for item in contribution_table]
    
    fig.add_trace(
        go.Bar(
            x=channels,
            y=rois,
            name="ROI",
            marker=dict(
                color=rois,
                colorscale="RdYlGn",
                showscale=True,
                colorbar=dict(title="ROI", x=1.15)
            ),
            text=[f"{roi:.2f}" for roi in rois],
            textposition="outside"
        ),
        row=2, col=1
    )
    
    # Update layout
    fig.update_xaxes(title_text="Date", row=1, col=1)
    fig.update_yaxes(title_text="Contribution", row=1, col=1)
    fig.update_xaxes(title_text="Channel", row=2, col=1)
    fig.update_yaxes(title_text="ROI", row=2, col=1)
    
    fig.update_layout(
        height=800,
        hovermode="x unified",
        template="plotly_white",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        ),
        title={
            "text": "Marketing Mix Model Results",
            "x": 0.5,
            "xanchor": "center"
        }
    )
    
    # Convert to JSON-serializable dict
    plotly_spec = fig.to_dict()
    
    logger.info("MMM visualization created successfully")
    return plotly_spec


def _get_color_palette(n: int) -> List[str]:
    """Get a color palette with n colors."""
    # Predefined color palette
    base_colors = [
        "rgba(31, 119, 180, 0.6)",   # Blue
        "rgba(255, 127, 14, 0.6)",   # Orange
        "rgba(44, 160, 44, 0.6)",    # Green
        "rgba(214, 39, 40, 0.6)",    # Red
        "rgba(148, 103, 189, 0.6)",  # Purple
        "rgba(140, 86, 75, 0.6)",    # Brown
        "rgba(227, 119, 194, 0.6)",  # Pink
        "rgba(127, 127, 127, 0.6)",  # Gray
        "rgba(188, 189, 34, 0.6)",   # Olive
        "rgba(23, 190, 207, 0.6)",   # Cyan
    ]
    
    # Repeat if needed
    colors = []
    while len(colors) < n:
        colors.extend(base_colors)
    
    return colors[:n]
