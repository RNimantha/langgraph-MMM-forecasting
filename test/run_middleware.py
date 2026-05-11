#!/usr/bin/env python3
"""
Helix Forecasting - Middleware Runner (Python version)
Alternative to run_middleware.sh for cross-platform compatibility
"""
import os
import sys
import json
import subprocess
from datetime import datetime
from pathlib import Path


def set_env_vars(run_mode: str):
    """Set environment variables for middleware execution."""
    
    # Common settings
    os.environ["APP_MODE"] = "middleware"
    os.environ["OUTPUT_DIR"] = "runs"
    
    # Generate run ID
    if "RUN_ID" not in os.environ:
        os.environ["RUN_ID"] = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Forecast settings (always set for reference)
    forecast_settings = {
        "SERIES_ID": "product_b_weekly",
        "FORECAST_MODEL": "baseline",
        "FORECAST_HORIZON": "12",
        "FORECAST_FREQUENCY": "W",
    }
    
    # MMM settings (always set for reference)
    mmm_mapping = {
        "date": "time",
        "kpi": "conversions",
        "channels": {
            "Channel0": {
                "spend": "Channel0_spend",
                "impression": "Channel0_impression"
            },
            "Channel1": {
                "spend": "Channel1_spend",
                "impression": "Channel1_impression"
            },
            "Channel2": {
                "spend": "Channel2_spend",
                "impression": "Channel2_impression"
            },
            "Channel3": {
                "spend": "Channel3_spend",
                "impression": "Channel3_impression"
            },
            "Channel4": {
                "spend": "Channel4_spend",
                "impression": "Channel4_impression"
            }
        },
        "controls": ["competitor_sales_control", "sentiment_score_control", "Promo"],
        "geo": "geo"
    }
    
    mmm_config = {
        "roi_calibration": None,
        "prior_distribution": "normal",
        "max_iter": 1000,
        "seed": 42
    }
    
    mmm_settings = {
        "MMM_CSV_PATH": "app/data/geo_all_channels.csv",
        "MMM_MAPPING_JSON": json.dumps(mmm_mapping),
        "MMM_CONFIG_JSON": json.dumps(mmm_config),
    }
    
    # Apply settings based on run mode
    if run_mode == "forecast":
        print("🔬 Running FORECAST pipeline only...")
        for key, value in forecast_settings.items():
            os.environ[key] = value
    
    elif run_mode == "mmm":
        print("📊 Running MMM pipeline only...")
        for key, value in mmm_settings.items():
            os.environ[key] = value
    
    elif run_mode == "both":
        print("🚀 Running BOTH pipelines (Forecast + MMM)...")
        for key, value in forecast_settings.items():
            os.environ[key] = value
        for key, value in mmm_settings.items():
            os.environ[key] = value
    
    else:
        print(f"❌ Error: Unknown run mode '{run_mode}'")
        print("Usage: python run_middleware.py [forecast|mmm|both]")
        print("")
        print("Examples:")
        print("  python run_middleware.py forecast    # Run forecast only")
        print("  python run_middleware.py mmm         # Run MMM only")
        print("  python run_middleware.py both        # Run both pipelines (default)")
        sys.exit(1)


def display_config(run_mode: str):
    """Display current configuration."""
    print("=" * 60)
    print("🔬 HELIX FORECASTING - MIDDLEWARE RUNNER")
    print("=" * 60)
    print(f"Run ID:       {os.environ.get('RUN_ID', 'N/A')}")
    print(f"Mode:         {run_mode}")
    print(f"Output Dir:   {os.environ.get('OUTPUT_DIR', 'runs')}")
    print("")
    
    if run_mode in ["forecast", "both"]:
        print("📈 Forecast Settings:")
        print(f"  Series:     {os.environ.get('SERIES_ID', 'N/A')}")
        print(f"  Model:      {os.environ.get('FORECAST_MODEL', 'N/A')}")
        print(f"  Horizon:    {os.environ.get('FORECAST_HORIZON', 'N/A')}")
        print(f"  Frequency:  {os.environ.get('FORECAST_FREQUENCY', 'N/A')}")
        print("")
    
    if run_mode in ["mmm", "both"]:
        print("📊 MMM Settings:")
        print(f"  CSV Path:   {os.environ.get('MMM_CSV_PATH', 'N/A')}")
        print(f"  KPI:        conversions")
        print(f"  Channels:   5 (Channel0-4)")
        print(f"  Controls:   3 (competitor_sales, sentiment, Promo)")
        print("")
    
    print("=" * 60)
    print("")


def main():
    """Main entry point."""
    # Get run mode from command line
    run_mode = sys.argv[1] if len(sys.argv) > 1 else "both"
    
    # Set environment variables
    set_env_vars(run_mode)
    
    # Display configuration
    display_config(run_mode)
    
    # Run main application
    import subprocess
    
    try:
        subprocess.run([sys.executable, "app/main.py"], check=True)
    except Exception as e:
        print(f"\n❌ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
