"""Validate CSV data files before using them in forecasting."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd


def validate_csv(filepath: Path) -> tuple[bool, list[str]]:
    """Validate a CSV file for forecasting.
    
    Args:
        filepath: Path to CSV file
        
    Returns:
        Tuple of (is_valid, list of errors/warnings)
    """
    errors = []
    warnings = []
    
    # Check file exists
    if not filepath.exists():
        return False, [f"File not found: {filepath}"]
    
    # Try to read CSV
    try:
        df = pd.read_csv(filepath)
    except Exception as e:
        return False, [f"Failed to read CSV: {e}"]
    
    # Check required columns
    if 'date' not in df.columns:
        errors.append("❌ Missing required column: 'date'")
    if 'value' not in df.columns:
        errors.append("❌ Missing required column: 'value'")
    
    if errors:
        return False, errors
    
    # Parse dates
    try:
        df['date'] = pd.to_datetime(df['date'])
    except Exception as e:
        errors.append(f"❌ Invalid date format: {e}")
        return False, errors
    
    # Check for nulls
    null_dates = df['date'].isnull().sum()
    if null_dates > 0:
        errors.append(f"❌ Found {null_dates} null/NaN entries in 'date' column")
    
    null_values = df['value'].isnull().sum()
    if null_values > 0:
        errors.append(f"❌ Found {null_values} null/NaN entries in 'value' column")
    
    # Check value is numeric
    try:
        df['value'].astype(float)
    except (ValueError, TypeError) as e:
        errors.append(f"❌ 'value' column must be numeric: {e}")
    
    # Check minimum length
    if len(df) < 3:
        errors.append(f"❌ Series too short: has {len(df)} points, need at least 3")
    elif len(df) < 10:
        warnings.append(f"⚠️  Series is short: {len(df)} points (recommended: 30+)")
    
    # Check date ordering
    if not df['date'].is_monotonic_increasing:
        warnings.append("⚠️  Dates are not in ascending order (will be auto-sorted)")
    
    # Check for duplicates
    dupes = df['date'].duplicated().sum()
    if dupes > 0:
        warnings.append(f"⚠️  Found {dupes} duplicate dates")
    
    # Check for gaps
    if len(df) > 2:
        date_diffs = df['date'].diff().dropna()
        if date_diffs.std() > pd.Timedelta(days=1):
            warnings.append("⚠️  Irregular spacing detected in dates")
    
    # If we got here, basic validation passed
    is_valid = len(errors) == 0
    all_messages = errors + warnings
    
    return is_valid, all_messages


def main():
    """Main validation script."""
    parser = argparse.ArgumentParser(description="Validate CSV data for forecasting")
    parser.add_argument("filepath", help="Path to CSV file")
    parser.add_argument("--verbose", "-v", action="store_true", help="Show data preview")
    
    args = parser.parse_args()
    filepath = Path(args.filepath)
    
    print(f"\n{'='*60}")
    print(f"Validating: {filepath.name}")
    print(f"{'='*60}\n")
    
    is_valid, messages = validate_csv(filepath)
    
    if not messages:
        print("✅ All checks passed!")
    else:
        for msg in messages:
            print(msg)
    
    if is_valid:
        print(f"\n{'='*60}")
        print("✅ CSV is valid and ready to use!")
        print(f"{'='*60}")
        
        if args.verbose:
            df = pd.read_csv(filepath, parse_dates=['date'])
            print(f"\nData Preview:")
            print(f"  Rows: {len(df)}")
            print(f"  Date range: {df['date'].min()} to {df['date'].max()}")
            print(f"  Value range: {df['value'].min():.2f} to {df['value'].max():.2f}")
            print(f"\nFirst 5 rows:")
            print(df.head())
        
        # Show how to use it
        series_id = filepath.stem
        print(f"\n📝 To use this data, copy it to app/data/ and reference it as:")
        print(f"   series_id: '{series_id}'")
        
        return 0
    else:
        print(f"\n{'='*60}")
        print("❌ CSV validation failed!")
        print(f"{'='*60}")
        print("\n📋 Required CSV format:")
        print("   date,value")
        print("   2023-01-01,100.5")
        print("   2023-01-02,102.3")
        print("   ...")
        
        return 1


if __name__ == "__main__":
    sys.exit(main())
