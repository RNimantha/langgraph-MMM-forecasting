#!/usr/bin/env python3
"""
Test script to verify real Meridian integration works.
"""
import os
import sys
from pathlib import Path

# Add project root to path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Ensure we're NOT in stub mode
os.environ["MERIDIAN_STUB"] = "false"

import pandas as pd
from MM_model.data_reader import load_and_prepare
from MM_model.meridian_runner import run_meridian, MeridianConfig
from MM_model.output_parser import parse_meridian_output
from MM_model.viz_builder import build_mmm_viz


def test_real_meridian():
    print("=" * 60)
    print("REAL MERIDIAN INTEGRATION TEST")
    print("=" * 60)
    
    # 1. Load data
    csv_path = ROOT / "app" / "data" / "geo_all_channels.csv"
    
    if not csv_path.exists():
        print(f"❌ Data file not found: {csv_path}")
        sys.exit(1)
    
    print(f"\n✓ Loading data from: {csv_path}")
    
    mapping = {
        "date": "time",
        "geo": "geo",
        "kpi": "conversions",
        "channels": {
            "channel0": {"spend": "Channel0_spend"},
            "channel1": {"spend": "Channel1_spend"},
            "channel2": {"spend": "Channel2_spend"}
        },
        "controls": ["competitor_sales_control", "sentiment_score_control"]
    }
    
    try:
        prepared_dataset = load_and_prepare(str(csv_path), mapping)
        print(f"✓ Dataset prepared: {len(prepared_dataset.df)} rows, {len(prepared_dataset.meta['channels'])} channels")
        print(f"  Channels: {', '.join(prepared_dataset.meta['channels'])}")
    except Exception as e:
        print(f"❌ Data loading failed: {e}")
        sys.exit(1)
    
    # 2. Run real Meridian model
    print("\n" + "=" * 60)
    print("RUNNING REAL MERIDIAN MODEL...")
    print("=" * 60)
    
    config = MeridianConfig(
        max_iter=1000,  # Reduced for testing speed
        seed=42
    )
    
    try:
        meridian_output = run_meridian(
            df=prepared_dataset.df,
            meta=prepared_dataset.meta,
            config=config
        )
        print(f"\n✓ Meridian model completed successfully!")
        print(f"  Model params: {meridian_output.model_params.get('real_meridian', False)}")
    except Exception as e:
        print(f"❌ Meridian model failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    # 3. Parse output
    print("\n" + "=" * 60)
    print("MODEL RESULTS")
    print("=" * 60)
    
    print("\nContributions:")
    for channel, contrib in meridian_output.contributions.items():
        roi_val = meridian_output.roi[channel]
        mroi_val = meridian_output.mroi[channel]
        print(f"  {channel:20} | Contribution: {contrib:>10,.2f} | ROI: {roi_val:>6.2f} | mROI: {mroi_val:>6.2f}")
    
    print(f"\nFit Metrics:")
    for metric, value in meridian_output.fit_metrics.items():
        print(f"  {metric:15} : {value:.4f}")
    
    # 4. Convert to Helix schema
    parsed_output = parse_meridian_output(meridian_output, "test_dataset", "test_job")
    helix_output = parsed_output['mmm']
    print(f"\n✓ Converted to Helix schema: {len(helix_output['contribution_table'])} channels")
    
    # 5. Build viz
    viz_spec = build_mmm_viz(meridian_output)
    print(f"✓ Built visualization with {len(viz_spec.get('data', []))} traces")
    
    print("\n" + "=" * 60)
    print("✅ REAL MERIDIAN INTEGRATION TEST PASSED!")
    print("=" * 60)
    print(f"\nModel used REAL Meridian: {meridian_output.model_params.get('real_meridian', False)}")
    print(f"Number of channels: {len(meridian_output.contributions)}")
    print(f"Time periods: {len(meridian_output.timeseries)}")


if __name__ == "__main__":
    test_real_meridian()
