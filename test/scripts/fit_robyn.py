"""Fit Robyn model and save artifact."""
from __future__ import annotations

import argparse

from app.data.demo_data import load_series
from app.service.adapters.robyn_adapter import RobynAdapter
from app.util.utils import get_logger

logger = get_logger("fit_robyn")


def main():
    parser = argparse.ArgumentParser(description="Fit Robyn model")
    parser.add_argument("--series_id", required=True, help="Series ID")
    parser.add_argument("--frequency", required=True, choices=["D", "W", "M"], help="Frequency")
    parser.add_argument("--spend_multiplier", type=float, default=1.1, help="Spend multiplier")
    parser.add_argument("--decay", type=float, default=0.02, help="Decay rate")
    
    args = parser.parse_args()
    
    logger.info(f"Fitting Robyn model for {args.series_id}")
    
    # Load data
    df = load_series(args.series_id)
    logger.info(f"Loaded {len(df)} data points")
    
    # Create adapter
    adapter = RobynAdapter()
    
    # Fit model
    artifact_id = adapter.fit(
        df=df,
        series_id=args.series_id,
        frequency=args.frequency,
        spend_multiplier=args.spend_multiplier,
        decay=args.decay,
    )
    
    logger.info(f"✓ Robyn model fitted successfully")
    logger.info(f"✓ Artifact ID: {artifact_id}")
    logger.info(f"✓ Location: app/artifacts/robyn/{artifact_id}/")
    
    print(f"\nSuccess! Artifact ID: {artifact_id}")
    print(f"Use this artifact_id in forecast requests to load this trained model.")


if __name__ == "__main__":
    main()
