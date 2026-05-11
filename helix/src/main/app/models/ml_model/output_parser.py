"""Output parser - converts Meridian outputs to Helix standard format."""
from __future__ import annotations

from typing import Any, Dict, List

from app.ml_model.meridian_runner import MeridianOutput


def parse_meridian_output(
    meridian_output: MeridianOutput,
    dataset_id: str,
    job_id: str
) -> Dict[str, Any]:
    """Convert Meridian output to Helix standard format.
    
    Args:
        meridian_output: MeridianOutput from runner
        dataset_id: Dataset ID
        job_id: Job ID
        
    Returns:
        Standardized dictionary matching Helix response schema
    """
    # Build contribution table
    contribution_table = []
    for channel in meridian_output.contributions.keys():
        contribution_table.append({
            "channel": channel,
            "contribution": float(meridian_output.contributions[channel]),
            "roi": float(meridian_output.roi.get(channel, 0)),
            "mroi": float(meridian_output.mroi[channel]) if meridian_output.mroi.get(channel) is not None else None
        })
    
    # Sort by contribution descending
    contribution_table.sort(key=lambda x: x["contribution"], reverse=True)
    
    # Build timeseries data
    ts_df = meridian_output.timeseries
    timeseries = {
        "date": ts_df["date"].dt.strftime("%Y-%m-%d").tolist(),
        "baseline": ts_df["baseline"].tolist()
    }
    
    # Add channel contributions
    incremental_by_channel = {}
    for col in ts_df.columns:
        if col.endswith("_contribution"):
            channel_name = col.replace("_contribution", "")
            incremental_by_channel[channel_name] = ts_df[col].tolist()
    
    timeseries["incremental_by_channel"] = incremental_by_channel
    
    # Build MMM result
    mmm_result = {
        "contribution_table": contribution_table,
        "timeseries": timeseries,
        "fit_metrics": meridian_output.fit_metrics,
        "model_params": meridian_output.model_params
    }
    
    return {
        "mmm": mmm_result,
        "dataset_id": dataset_id,
        "job_id": job_id
    }
