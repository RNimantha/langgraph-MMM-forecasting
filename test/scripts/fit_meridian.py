"""Fit Meridian model and save artifact."""
from __future__ import annotations

import argparse

from app.data.demo_data import load_series
from app.service.adapters.meridian_adapter import MeridianAdapter
from app.util.utils import get_logger

logger = get_logger("fit_meridian")


def main():
    parser = argparse.ArgumentParser(description="Fit Meridian model")
    parser.add_argument("--series_id", required=True, help="Series ID")
    parser.add_argument("--frequency", required=True, choices=["D", "W", "M"], help="Frequency")
    parser.add_argument("--trend_factor", type=float, default=1.05, help="Trend factor")
    parser.add_argument("--channel_uplift", type=float, default=0.02, help="Channel uplift")
    
    args = parser.parse_args()
    
    logger.info(f"Fitting Meridian model for {args.series_id}")
    
    # Load data
    df = load_series(args.series_id)
    logger.info(f"Loaded {len(df)} data points")
    
    # Create adapter
    adapter = MeridianAdapter()
    
    # Fit model
    artifact_id = adapter.fit(
        df=df,
        series_id=args.series_id,
        frequency=args.frequency,
        trend_factor=args.trend_factor,
        channel_uplift=args.channel_uplift,
    )
    
    logger.info(f"✓ Meridian model fitted successfully")
    logger.info(f"✓ Artifact ID: {artifact_id}")
    logger.info(f"✓ Location: app/artifacts/meridian/{artifact_id}/")
    
    print(f"\nSuccess! Artifact ID: {artifact_id}")
    print(f"Use this artifact_id in forecast requests to load this trained model.")


if __name__ == "__main__":
    main()
