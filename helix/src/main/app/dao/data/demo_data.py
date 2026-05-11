from __future__ import annotations

import hashlib
from datetime import datetime
from pathlib import Path
from typing import Dict, List

import pandas as pd

from src.main.app.graphs_orchestration.tools.base import TimeSeriesPoint


def validate_csv_data(df: pd.DataFrame, filename: str) -> List[str]:
    """Validate CSV data format and quality.
    
    Args:
        df: DataFrame to validate
        filename: Name of the CSV file (for error messages)
        
    Returns:
        List of validation errors (empty if valid)
    """
    errors = []
    
    # Check required columns
    if 'date' not in df.columns:
        errors.append(f"{filename}: Missing 'date' column")
    if 'value' not in df.columns:
        errors.append(f"{filename}: Missing 'value' column")
    
    if errors:
        return errors
    
    # Check for nulls
    if df['date'].isnull().any():
        errors.append(f"{filename}: 'date' column contains null/NaN entries")
    if df['value'].isnull().any():
        errors.append(f"{filename}: 'value' column contains null/NaN entries")
    
    # Check value is numeric
    try:
        df['value'].astype(float)
    except (ValueError, TypeError):
        errors.append(f"{filename}: 'value' column must contain numeric values")
    
    # Check minimum length
    if len(df) < 3:
        errors.append(f"{filename}: Series must have at least 3 data points (has {len(df)})")
    
    # Check date ordering (sort if not ordered, but warn)
    if not df['date'].is_monotonic_increasing:
        # Auto-fix by sorting
        df.sort_values('date', inplace=True)
        errors.append(f"{filename}: WARNING - Dates were not in ascending order (auto-sorted)")
    
    return errors


def load_demo_series() -> Dict[str, pd.Series]:
    """Load all CSV files from data directory.
    
    This function automatically discovers and loads all CSV files in app/data/.
    Each CSV must have 'date' and 'value' columns.
    
    Returns:
        Dictionary mapping series_id to pd.Series
    """
    data_dir = Path(__file__).parent
    data = {}
    validation_errors = []
    
    # Auto-discover and load all CSV files
    csv_files = sorted(data_dir.glob("*.csv"))
    
    if not csv_files:
        raise FileNotFoundError(f"No CSV files found in {data_dir}")
    
    for csv_file in csv_files:
        series_id = csv_file.stem  # filename without .csv extension
        
        try:
            # Read CSV
            df = pd.read_csv(csv_file, parse_dates=['date'])
            
            # Validate
            errors = validate_csv_data(df, csv_file.name)
            if errors:
                # Collect errors but continue loading other files
                validation_errors.extend(errors)
                # Skip files with critical errors
                critical_errors = [e for e in errors if "Missing" in e or "must contain" in e or "must have at least" in e]
                if critical_errors:
                    continue
            
            # Convert to Series
            series = pd.Series(df['value'].values, index=df['date'])
            data[series_id] = series
            
        except Exception as e:
            validation_errors.append(f"{csv_file.name}: Failed to load - {str(e)}")
            continue
    
    # Log validation warnings/errors
    if validation_errors:
        import logging
        logger = logging.getLogger(__name__)
        for error in validation_errors:
            if "WARNING" in error:
                logger.warning(error)
            else:
                logger.error(error)
    
    if not data:
        raise ValueError(f"No valid CSV files could be loaded. Errors: {validation_errors}")
    
    return data


def load_series(series_id: str) -> pd.DataFrame:
    """Load a series as DataFrame with 'ds' and 'y' columns."""
    data_map = load_demo_series()
    
    if series_id not in data_map:
        raise ValueError(f"Series '{series_id}' not found. Available: {list(data_map.keys())}")
    
    series = data_map[series_id]
    df = pd.DataFrame({
        'ds': series.index,
        'y': series.values
    })
    return df


def get_data_hash(series_id: str) -> str:
    """Compute a stable hash of the series data."""
    df = load_series(series_id)
    
    # Create a stable representation
    data_str = f"{series_id}:{df['ds'].min()}:{df['ds'].max()}:{len(df)}:{df['y'].sum():.6f}"
    
    # Hash it
    return hashlib.sha256(data_str.encode('utf-8')).hexdigest()[:16]


def get_series(series_id: str | None, frequency: str) -> List[TimeSeriesPoint]:
    """Get series as list of TimeSeriesPoint (legacy interface)."""
    if not series_id:
        series_id = "product_b_weekly" if frequency.upper().startswith("W") else "product_a_daily"
    
    df = load_series(series_id)
    
    # Convert to TimeSeriesPoint list
    return [
        TimeSeriesPoint(date=row['ds'].to_pydatetime() if hasattr(row['ds'], 'to_pydatetime') else row['ds'], value=float(row['y']))
        for _, row in df.iterrows()
    ]
