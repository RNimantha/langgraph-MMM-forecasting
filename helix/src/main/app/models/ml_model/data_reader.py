"""Data reader for MMM - robust, production-safe data preparation with flexible column mapping."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
import numpy as np

from src.main.app.utils.errors import ValidationError
from src.main.app.utils.utils import get_logger

logger = get_logger("mmm_data_reader")


@dataclass
class PreparedDataset:
    """Prepared dataset for MMM."""
    df: pd.DataFrame
    meta: Dict[str, Any]
    dataset_hash: str


def _clean_numeric_string(series: pd.Series) -> pd.Series:
    """Clean numeric strings: remove commas, currency symbols, spaces."""
    if series.dtype == 'object':
        # Remove currency symbols, commas, spaces
        cleaned = series.astype(str).str.replace(r'[$£€¥,\s]', '', regex=True)
        # Replace empty strings with NaN
        cleaned = cleaned.replace(['', 'nan', 'None', 'null'], np.nan)
        return pd.to_numeric(cleaned, errors='coerce')
    return pd.to_numeric(series, errors='coerce')


def _infer_frequency(dates: pd.Series) -> str:
    """Infer time frequency from date series."""
    if len(dates) < 2:
        return "unknown"
    
    diffs = dates.sort_values().diff().dropna()
    if len(diffs) == 0:
        return "unknown"
    
    median_diff = diffs.median().days
    
    if median_diff <= 1:
        return "daily"
    elif 6 <= median_diff <= 8:
        return "weekly"
    elif 28 <= median_diff <= 31:
        return "monthly"
    elif 88 <= median_diff <= 93:
        return "quarterly"
    else:
        return f"custom ({median_diff} days)"


def _detect_unnamed_columns(df: pd.DataFrame) -> List[str]:
    """Detect and return unnamed/index columns to drop."""
    unnamed_cols = []
    for col in df.columns:
        if (isinstance(col, str) and 
            (col.startswith('Unnamed:') or col == '' or col.strip() == '')):
            unnamed_cols.append(col)
    return unnamed_cols


def load_and_prepare(
    csv_path: str,
    mapping: Dict[str, Any],
    delimiter: str = ",",
    encoding: str = "utf-8"
) -> PreparedDataset:
    """Load CSV and prepare for MMM with robust validation and cleaning.
    
    Args:
        csv_path: Path to CSV file
        mapping: Column mapping dictionary with structure:
            {
                "date": "DateColumnName",
                "geo": "GeoColumnName" (optional, can be None),
                "kpi": "KPIColumnName",
                "channels": {
                    "channel_name": {
                        "spend": "SpendColName",
                        "impressions": "ImprColName" (optional, can be None),
                        "clicks": "ClicksColName" (optional, can be None)
                    },
                    ...
                },
                "controls": ["Control1", "Control2", ...] (optional),
                "_options": {  (optional)
                    "strict_channels": true/false,
                    "strict_optional": true/false,
                    "strict_controls": true/false
                }
            }
        delimiter: CSV delimiter
        encoding: File encoding
        
    Returns:
        PreparedDataset with standardized DataFrame and metadata
        
    Raises:
        ValidationError: If validation fails
    """
    logger.info(f"Loading data from {csv_path}")
    
    # Parse options
    options = mapping.get("_options", {})
    strict_channels = options.get("strict_channels", True)
    strict_optional = options.get("strict_optional", False)
    strict_controls = options.get("strict_controls", False)
    
    warnings = []
    
    # Check file exists
    if not Path(csv_path).exists():
        raise ValidationError(f"File not found: {csv_path}")
    
    # Load CSV
    try:
        df = pd.read_csv(csv_path, delimiter=delimiter, encoding=encoding)
    except Exception as e:
        raise ValidationError(f"Failed to read CSV: {e}")
    
    logger.info(f"Loaded {len(df)} rows, {len(df.columns)} columns")
    
    # Drop unnamed/index columns
    unnamed_cols = _detect_unnamed_columns(df)
    if unnamed_cols:
        df = df.drop(columns=unnamed_cols)
        warnings.append(f"Dropped {len(unnamed_cols)} unnamed/index columns")
        logger.info(f"Dropped unnamed columns: {unnamed_cols}")
    
    # ============================================================================
    # STEP 1: Validate mapping structure
    # ============================================================================
    
    if not isinstance(mapping, dict):
        raise ValidationError("Mapping must be a dictionary")
    
    if "date" not in mapping or not mapping["date"]:
        raise ValidationError("Mapping must include non-empty 'date' field")
    
    if "kpi" not in mapping or not mapping["kpi"]:
        raise ValidationError("Mapping must include non-empty 'kpi' field")
    
    if "channels" not in mapping or not mapping["channels"]:
        raise ValidationError("Mapping must include at least one channel in 'channels'")
    
    if not isinstance(mapping["channels"], dict):
        raise ValidationError("'channels' must be a dictionary")
    
    # Validate each channel has spend
    for channel_name, channel_cols in mapping["channels"].items():
        if not isinstance(channel_cols, dict):
            raise ValidationError(f"Channel '{channel_name}' mapping must be a dict")
        if "spend" not in channel_cols or not channel_cols["spend"]:
            raise ValidationError(f"Channel '{channel_name}' must have non-empty 'spend' mapping")
    
    # ============================================================================
    # STEP 2: Build output dataframe with validation
    # ============================================================================
    
    output_df = pd.DataFrame()
    columns_used = set()
    
    # --- Date column (REQUIRED) ---
    date_col = mapping["date"]
    if date_col not in df.columns:
        raise ValidationError(f"Required date column '{date_col}' not found in CSV. Available columns: {list(df.columns)}")
    
    try:
        parsed_dates = pd.to_datetime(df[date_col], errors='coerce')
        nat_count = parsed_dates.isna().sum()
        
        if nat_count > 0:
            warnings.append(f"Date column '{date_col}': {nat_count} invalid dates will be dropped")
            logger.warning(f"Found {nat_count} invalid dates in '{date_col}'")
        
        output_df["date"] = parsed_dates
        columns_used.add(date_col)
        
    except Exception as e:
        raise ValidationError(f"Failed to parse date column '{date_col}': {e}")
    
    # --- KPI column (REQUIRED) ---
    kpi_col = mapping["kpi"]
    if kpi_col not in df.columns:
        raise ValidationError(f"Required KPI column '{kpi_col}' not found in CSV. Available columns: {list(df.columns)}")
    
    try:
        output_df["kpi"] = _clean_numeric_string(df[kpi_col])
        kpi_nan_count = output_df["kpi"].isna().sum()
        
        if kpi_nan_count > 0:
            warnings.append(f"KPI column '{kpi_col}': {kpi_nan_count} non-numeric/missing values will be dropped")
            logger.warning(f"Found {kpi_nan_count} invalid KPI values in '{kpi_col}'")
        
        columns_used.add(kpi_col)
        
    except Exception as e:
        raise ValidationError(f"Failed to convert KPI column '{kpi_col}' to numeric: {e}")
    
    # --- Geo column (OPTIONAL) ---
    has_geo = False
    geo_col = mapping.get("geo")
    
    if geo_col:
        if geo_col not in df.columns:
            msg = f"Geo column '{geo_col}' not found in CSV"
            if strict_optional:
                raise ValidationError(msg)
            warnings.append(msg)
            logger.warning(msg)
        else:
            output_df["geo"] = df[geo_col].astype(str).fillna("unknown")
            columns_used.add(geo_col)
            has_geo = True
    
    # --- Channels (AT LEAST ONE SPEND REQUIRED) ---
    channels_mapped = []
    valid_spend_count = 0
    
    for channel_name, channel_cols in mapping["channels"].items():
        # Spend (required for each channel)
        spend_col = channel_cols["spend"]
        
        if not spend_col or spend_col not in df.columns:
            msg = f"Spend column '{spend_col}' for channel '{channel_name}' not found"
            if strict_channels:
                raise ValidationError(msg)
            warnings.append(msg)
            logger.warning(msg)
            continue
        
        try:
            spend_series = _clean_numeric_string(df[spend_col])
            output_df[f"{channel_name}_spend"] = spend_series.fillna(0)
            columns_used.add(spend_col)
            channels_mapped.append(channel_name)
            valid_spend_count += 1
            
            spend_nan_pct = spend_series.isna().sum() / len(spend_series) * 100
            if spend_nan_pct > 10:
                warnings.append(f"Channel '{channel_name}' spend: {spend_nan_pct:.1f}% missing values (filled with 0)")
            
        except Exception as e:
            msg = f"Failed to process spend for channel '{channel_name}': {e}"
            if strict_channels:
                raise ValidationError(msg)
            warnings.append(msg)
            logger.warning(msg)
            continue
        
        # Impressions (optional)
        impr_col = channel_cols.get("impressions")
        if impr_col and impr_col in df.columns:
            try:
                impr_series = _clean_numeric_string(df[impr_col])
                output_df[f"{channel_name}_impressions"] = impr_series.fillna(0)
                columns_used.add(impr_col)
            except Exception as e:
                warnings.append(f"Failed to process impressions for '{channel_name}': {e}")
        elif impr_col:
            msg = f"Impressions column '{impr_col}' for channel '{channel_name}' not found"
            if strict_optional:
                raise ValidationError(msg)
            warnings.append(msg)
        
        # Clicks (optional)
        clicks_col = channel_cols.get("clicks")
        if clicks_col and clicks_col in df.columns:
            try:
                clicks_series = _clean_numeric_string(df[clicks_col])
                output_df[f"{channel_name}_clicks"] = clicks_series.fillna(0)
                columns_used.add(clicks_col)
            except Exception as e:
                warnings.append(f"Failed to process clicks for '{channel_name}': {e}")
        elif clicks_col:
            msg = f"Clicks column '{clicks_col}' for channel '{channel_name}' not found"
            if strict_optional:
                raise ValidationError(msg)
            warnings.append(msg)
    
    # Validate at least one valid spend column
    if valid_spend_count == 0:
        raise ValidationError("No valid channel spend columns found. At least one channel with valid spend data is required.")
    
    # --- Control variables (OPTIONAL) ---
    controls_included = []
    control_list = mapping.get("controls", [])
    
    if control_list:
        for control in control_list:
            if not control or control not in df.columns:
                msg = f"Control column '{control}' not found"
                if strict_controls:
                    raise ValidationError(msg)
                warnings.append(msg)
                logger.warning(msg)
                continue
            
            try:
                control_series = _clean_numeric_string(df[control])
                output_df[control] = control_series
                columns_used.add(control)
                controls_included.append(control)
                
                control_nan_pct = control_series.isna().sum() / len(control_series) * 100
                if control_nan_pct > 20:
                    warnings.append(f"Control '{control}': {control_nan_pct:.1f}% missing values")
                
            except Exception as e:
                msg = f"Failed to process control '{control}': {e}"
                if strict_controls:
                    raise ValidationError(msg)
                warnings.append(msg)
                logger.warning(msg)
    
    # ============================================================================
    # STEP 3: Data cleaning
    # ============================================================================
    
    initial_len = len(output_df)
    
    # Drop rows with invalid dates or null KPI
    output_df = output_df.dropna(subset=["date", "kpi"])
    
    if len(output_df) < initial_len:
        rows_dropped = initial_len - len(output_df)
        warnings.append(f"Dropped {rows_dropped} rows with null date/KPI")
        logger.warning(f"Dropped {rows_dropped} rows with null date/KPI")
    
    # Check if too many rows were dropped
    if len(output_df) < 3:
        raise ValidationError(
            f"Dataset too small after cleaning: {len(output_df)} rows remaining "
            f"(need at least 3). Original had {initial_len} rows."
        )
    
    if len(output_df) < initial_len * 0.5:
        warnings.append(f"Warning: Dropped >50% of rows during cleaning ({initial_len} → {len(output_df)})")
    
    # Sort by date (and geo if present)
    if has_geo:
        output_df = output_df.sort_values(["geo", "date"]).reset_index(drop=True)
    else:
        output_df = output_df.sort_values("date").reset_index(drop=True)
    
    # De-duplication
    dup_subset = ["geo", "date"] if has_geo else ["date"]
    dup_count = output_df.duplicated(subset=dup_subset).sum()
    
    if dup_count > 0:
        output_df = output_df.drop_duplicates(subset=dup_subset, keep='last').reset_index(drop=True)
        warnings.append(f"Removed {dup_count} duplicate rows (kept last occurrence)")
        logger.warning(f"Removed {dup_count} duplicates based on {dup_subset}")
    
    # ============================================================================
    # STEP 4: Metadata and summary
    # ============================================================================
    
    # Infer frequency
    inferred_freq = _infer_frequency(output_df["date"])
    
    # Create dataset hash
    hash_input = f"{csv_path}:{output_df['date'].min()}:{output_df['date'].max()}:{len(output_df)}:{','.join(channels_mapped)}"
    dataset_hash = hashlib.sha256(hash_input.encode()).hexdigest()[:16]
    
    # Columns dropped
    columns_dropped = [c for c in df.columns if c not in columns_used and c not in unnamed_cols]
    
    # Create metadata
    meta = {
        "source_file": csv_path,
        "rows": len(output_df),
        "columns": list(output_df.columns),
        "date_range": {
            "start": output_df["date"].min().isoformat(),
            "end": output_df["date"].max().isoformat()
        },
        "channels": channels_mapped,
        "controls": controls_included,
        "has_geo": has_geo,
        "columns_used": list(columns_used),
        "columns_dropped": columns_dropped,
        "warnings": warnings,
        "inferred_frequency": inferred_freq,
        "strictness": {
            "strict_channels": strict_channels,
            "strict_optional": strict_optional,
            "strict_controls": strict_controls
        }
    }
    
    logger.info(
        f"Prepared dataset: {len(output_df)} rows, {len(channels_mapped)} channels, "
        f"frequency={inferred_freq}, warnings={len(warnings)}"
    )
    
    if warnings:
        logger.info(f"Warnings during preparation: {'; '.join(warnings[:5])}...")
    
    return PreparedDataset(df=output_df, meta=meta, dataset_hash=dataset_hash)


def suggest_mapping(csv_path: str, delimiter: str = ",", encoding: str = "utf-8") -> Dict[str, Any]:
    """Suggest column mapping for a CSV file (best-effort auto-detection).
    
    Args:
        csv_path: Path to CSV file
        delimiter: CSV delimiter
        encoding: File encoding
        
    Returns:
        Suggested mapping dictionary
        
    Raises:
        ValidationError: If file cannot be read
    """
    logger.info(f"Analyzing CSV for auto-mapping: {csv_path}")
    
    if not Path(csv_path).exists():
        raise ValidationError(f"File not found: {csv_path}")
    
    try:
        df = pd.read_csv(csv_path, delimiter=delimiter, encoding=encoding, nrows=100)
    except Exception as e:
        raise ValidationError(f"Failed to read CSV: {e}")
    
    # Drop unnamed columns for analysis
    unnamed_cols = _detect_unnamed_columns(df)
    if unnamed_cols:
        df = df.drop(columns=unnamed_cols)
    
    columns = df.columns.tolist()
    suggestions = {
        "date": None,
        "kpi": None,
        "geo": None,
        "channels": {},
        "controls": [],
        "_confidence": {}
    }
    
    # --- Detect date column ---
    date_patterns = ['date', 'time', 'day', 'week', 'month', 'year', 'period']
    for col in columns:
        col_lower = str(col).lower()
        if any(pattern in col_lower for pattern in date_patterns):
            try:
                parsed = pd.to_datetime(df[col], errors='coerce')
                valid_pct = (1 - parsed.isna().sum() / len(parsed)) * 100
                if valid_pct > 50:
                    suggestions["date"] = col
                    suggestions["_confidence"]["date"] = valid_pct
                    break
            except:
                pass
    
    # --- Detect KPI column ---
    kpi_patterns = ['conversion', 'sales', 'revenue', 'kpi', 'orders', 'transactions', 'target', 'goal']
    for col in columns:
        col_lower = str(col).lower()
        if any(pattern in col_lower for pattern in kpi_patterns):
            try:
                numeric = pd.to_numeric(df[col], errors='coerce')
                valid_pct = (1 - numeric.isna().sum() / len(numeric)) * 100
                if valid_pct > 50:
                    suggestions["kpi"] = col
                    suggestions["_confidence"]["kpi"] = valid_pct
                    break
            except:
                pass
    
    # --- Detect geo column ---
    geo_patterns = ['geo', 'region', 'country', 'store', 'location', 'market', 'territory']
    for col in columns:
        col_lower = str(col).lower()
        if any(pattern in col_lower for pattern in geo_patterns):
            suggestions["geo"] = col
            suggestions["_confidence"]["geo"] = 80.0  # Heuristic
            break
    
    # --- Detect channels ---
    # Group columns by prefix (e.g., "facebook_spend", "facebook_impressions")
    channel_groups = {}
    
    for col in columns:
        col_lower = str(col).lower()
        
        # Check for _spend suffix
        if '_spend' in col_lower or 'spend_' in col_lower:
            channel_name = re.sub(r'[_\s]*(spend|cost|budget)[_\s]*', '', col_lower, flags=re.IGNORECASE).strip('_')
            if channel_name and channel_name not in ['total', 'sum', 'all']:
                if channel_name not in channel_groups:
                    channel_groups[channel_name] = {}
                channel_groups[channel_name]['spend'] = col
        
        # Check for impressions
        elif 'impression' in col_lower or 'impr' in col_lower:
            channel_name = re.sub(r'[_\s]*(impression|impr)[s]?[_\s]*', '', col_lower, flags=re.IGNORECASE).strip('_')
            if channel_name:
                if channel_name not in channel_groups:
                    channel_groups[channel_name] = {}
                channel_groups[channel_name]['impressions'] = col
        
        # Check for clicks
        elif 'click' in col_lower:
            channel_name = re.sub(r'[_\s]*click[s]?[_\s]*', '', col_lower, flags=re.IGNORECASE).strip('_')
            if channel_name:
                if channel_name not in channel_groups:
                    channel_groups[channel_name] = {}
                channel_groups[channel_name]['clicks'] = col
    
    # Only include channels that have at least spend
    for channel_name, cols in channel_groups.items():
        if 'spend' in cols:
            suggestions["channels"][channel_name] = cols
    
    # --- Detect control variables ---
    control_patterns = ['control', 'promo', 'price', 'competitor', 'sentiment', 'holiday', 'population', 'seasonality']
    for col in columns:
        col_lower = str(col).lower()
        if any(pattern in col_lower for pattern in control_patterns):
            # Avoid adding channel-related columns as controls
            if col not in [v for ch in channel_groups.values() for v in ch.values()]:
                suggestions["controls"].append(col)
    
    # Calculate overall confidence
    confidence_score = 0
    if suggestions["date"]:
        confidence_score += 30
    if suggestions["kpi"]:
        confidence_score += 30
    if suggestions["channels"]:
        confidence_score += 30
    if suggestions["geo"]:
        confidence_score += 10
    
    suggestions["_confidence"]["overall"] = min(confidence_score, 100)
    
    logger.info(
        f"Auto-mapping suggestions: date={suggestions['date']}, kpi={suggestions['kpi']}, "
        f"channels={len(suggestions['channels'])}, confidence={suggestions['_confidence']['overall']}%"
    )
    
    return suggestions
