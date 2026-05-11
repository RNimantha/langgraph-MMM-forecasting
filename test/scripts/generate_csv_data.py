from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd


def _generate_series(start: str, periods: int, freq: str, seed: int, trend: float = 0.0) -> pd.DataFrame:
    """Generate synthetic time series data."""
    rng = np.random.default_rng(seed)
    base = 100 + rng.normal(0, 5, size=periods).cumsum()
    seasonal = 10 * np.sin(np.arange(periods) / (7 if freq == "D" else 4))
    trend_component = trend * np.arange(periods)
    values = base + seasonal + trend_component
    idx = pd.date_range(start=start, periods=periods, freq=freq)
    
    df = pd.DataFrame({
        'date': idx,
        'value': values
    })
    return df


def generate_and_save_demo_data():
    """Generate demo data and save as CSV files."""
    # Get the data directory path (relative to script location)
    script_dir = Path(__file__).parent
    data_dir = script_dir.parent / "app" / "data"
    
    # Generate the data
    product_a = _generate_series("2023-01-01", 120, "D", seed=1, trend=0.05)
    product_b = _generate_series("2023-01-01", 60, "W", seed=2, trend=0.2)
    
    # Save to CSV
    product_a_path = data_dir / "product_a_daily.csv"
    product_b_path = data_dir / "product_b_weekly.csv"
    
    product_a.to_csv(product_a_path, index=False)
    product_b.to_csv(product_b_path, index=False)
    
    print(f"Generated CSV files:")
    print(f"  - {product_a_path} ({len(product_a)} rows)")
    print(f"  - {product_b_path} ({len(product_b)} rows)")
    
    # Display sample data
    print("\nSample from product_a_daily:")
    print(product_a.head())
    print("\nSample from product_b_weekly:")
    print(product_b.head())


if __name__ == "__main__":
    generate_and_save_demo_data()
