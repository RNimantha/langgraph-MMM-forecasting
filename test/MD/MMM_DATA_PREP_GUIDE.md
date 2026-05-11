# MMM Data Preparation Guide

## Overview

The MMM data preparation layer is designed to be **robust and production-safe**, handling real-world datasets with:
- Missing or messy columns
- Non-numeric values (commas, currency symbols)
- Duplicate rows
- Invalid dates
- Optional fields that may be null

## Quick Start

### 1. Auto-Suggest Mapping (Recommended for New Datasets)

```bash
curl -X POST http://localhost:8080/mmm/suggest-mapping \
  -H "Content-Type: application/json" \
  -d '{
    "csv_path": "app/data/your_data.csv"
  }'
```

**Response:**
```json
{
  "suggested_mapping": {
    "date": "time",
    "kpi": "conversions",
    "geo": "region",
    "channels": {
      "facebook": {"spend": "facebook_spend", "impressions": "facebook_impressions"},
      "google": {"spend": "google_spend"}
    },
    "controls": ["promo_flag", "competitor_sales"]
  },
  "confidence": {
    "date": 95.0,
    "kpi": 90.0,
    "overall": 80.0
  },
  "message": "✅ High confidence - suggestions look good."
}
```

### 2. Load Data with Mapping

```bash
curl -X POST http://localhost:8080/mmm/load-data \
  -H "Content-Type: application/json" \
  -d '{
    "csv_path": "app/data/your_data.csv",
    "mapping": {
      "date": "time",
      "kpi": "conversions",
      "geo": "region",
      "channels": {
        "facebook": {"spend": "facebook_spend"},
        "google": {"spend": "google_spend"}
      },
      "controls": ["promo_flag"]
    }
  }'
```

**Response:**
```json
{
  "dataset_id": "ds_abc123...",
  "status": "success",
  "message": "Data loaded and prepared successfully (6240 rows, 2 channels)",
  "schema_summary": {
    "rows": 6240,
    "columns": ["date", "geo", "kpi", "facebook_spend", "google_spend", "promo_flag"],
    "date_range": {"start": "2021-01-01", "end": "2023-12-31"},
    "channels": ["facebook", "google"],
    "controls": ["promo_flag"],
    "has_geo": true,
    "columns_used": ["time", "conversions", "region", "facebook_spend", "google_spend", "promo_flag"],
    "columns_dropped": ["extra_col1", "extra_col2"],
    "warnings": [
      "Dropped 2 unnamed/index columns",
      "Control 'competitor_sales': 15.2% missing values"
    ],
    "inferred_frequency": "weekly",
    "strictness": {
      "strict_channels": true,
      "strict_optional": false,
      "strict_controls": false
    }
  }
}
```

## Mapping Structure

### Required Fields

```json
{
  "date": "column_name",     // REQUIRED: Date/time column
  "kpi": "column_name",      // REQUIRED: Target KPI to optimize
  "channels": {              // REQUIRED: At least one channel
    "channel_name": {
      "spend": "column_name" // REQUIRED for each channel
    }
  }
}
```

### Optional Fields

```json
{
  "geo": "column_name",                    // Optional: Geography/region
  "channels": {
    "channel_name": {
      "spend": "column_name",              // Required
      "impressions": "column_name",        // Optional (can be null)
      "clicks": "column_name"              // Optional (can be null)
    }
  },
  "controls": ["col1", "col2"],            // Optional: Control variables
  "options": {                             // Optional: Strictness settings
    "strict_channels": true,               // Error if channel spend missing
    "strict_optional": false,              // Error if impressions/clicks missing
    "strict_controls": false               // Error if control variables missing
  }
}
```

## Strictness Options

Control how the system handles missing columns:

### Default Behavior (Recommended)

```json
{
  "options": {
    "strict_channels": true,    // ✅ Error if mapped channel spend is missing
    "strict_optional": false,   // ⚠️ Warn if impressions/clicks are missing
    "strict_controls": false    // ⚠️ Warn if control variables are missing
  }
}
```

### Strict Mode (All Required)

```json
{
  "options": {
    "strict_channels": true,
    "strict_optional": true,    // ❌ Error if any impressions/clicks missing
    "strict_controls": true     // ❌ Error if any controls missing
  }
}
```

### Lenient Mode (Best Effort)

```json
{
  "options": {
    "strict_channels": false,   // ⚠️ Warn if channel spend missing
    "strict_optional": false,
    "strict_controls": false
  }
}
```

## Data Cleaning Features

### Automatic Cleaning

The system automatically:

1. **Drops unnamed/index columns** (e.g., `Unnamed: 0`, empty column names)
2. **Parses dates** with `pd.to_datetime(errors='coerce')`
3. **Cleans numeric values**:
   - Removes: `$`, `£`, `€`, `¥`, commas, spaces
   - Converts: `"1,234.56"` → `1234.56`
   - Converts: `"$2,345.67"` → `2345.67`
4. **Fills missing values**:
   - Spend/impressions/clicks: filled with `0`
   - KPI: rows with null KPI are dropped
5. **Removes duplicates** by (geo, date) or (date), keeping last occurrence
6. **Sorts data** by date (and geo if present)

### Example: Messy Data Handling

**Input CSV:**
```csv
,date,sales,fb_spend,extra_col
0,2023-01-01,"1,234.56","$500.00",unused
1,2023-01-01,"1,345.67","$550.00",unused
2,2023-01-02,"1,456.78","  600  ",unused
```

**After Cleaning:**
- Unnamed column dropped
- Duplicate date removed (kept last)
- Numeric values parsed correctly
- `extra_col` dropped (not in mapping)
- Sorted by date

## Warnings and Validation

### Warning Examples

```json
{
  "warnings": [
    "Dropped 1 unnamed/index columns",
    "Date column 'time': 5 invalid dates will be dropped",
    "Channel 'facebook' spend: 12.3% missing values (filled with 0)",
    "Control 'promo_flag' not found",
    "Removed 3 duplicate rows (kept last occurrence)",
    "Warning: Dropped >50% of rows during cleaning (1000 → 450)"
  ]
}
```

### Error Examples

```json
{
  "detail": "Required date column 'time' not found in CSV. Available columns: ['date', 'sales', ...]"
}
```

```json
{
  "detail": "Required KPI column 'conversions' not found in CSV. Available columns: [...]"
}
```

```json
{
  "detail": "No valid channel spend columns found. At least one channel with valid spend data is required."
}
```

```json
{
  "detail": "Dataset too small after cleaning: 2 rows remaining (need at least 3). Original had 100 rows."
}
```

## Frequency Inference

The system automatically infers data frequency:

| Median Gap | Inferred Frequency |
|------------|-------------------|
| ≤ 1 day | `daily` |
| 6-8 days | `weekly` |
| 28-31 days | `monthly` |
| 88-93 days | `quarterly` |
| Other | `custom (X days)` |

## Complete Example

### Your CSV (`marketing_data.csv`):
```csv
Unnamed: 0,Week,Revenue,FB_Spend,Google_Spend,TV_Budget,Region,Holiday_Flag,Competitor_Price
0,2023-01-01,"$10,000","1,234.56","2,345.67","5,000",US,1,99.99
1,2023-01-08,"$11,000","1,345.67","2,456.78","5,500",US,0,98.99
2,2023-01-15,"$12,000","1,456.78","2,567.89","6,000",US,0,97.99
```

### Step 1: Get Suggestions

```bash
curl -X POST http://localhost:8080/mmm/suggest-mapping \
  -H "Content-Type: application/json" \
  -d '{"csv_path": "marketing_data.csv"}'
```

### Step 2: Load Data

```bash
curl -X POST http://localhost:8080/mmm/load-data \
  -H "Content-Type: application/json" \
  -d '{
    "csv_path": "marketing_data.csv",
    "mapping": {
      "date": "Week",
      "kpi": "Revenue",
      "geo": "Region",
      "channels": {
        "facebook": {"spend": "FB_Spend"},
        "google": {"spend": "Google_Spend"},
        "tv": {"spend": "TV_Budget"}
      },
      "controls": ["Holiday_Flag", "Competitor_Price"]
    }
  }'
```

### Step 3: Review Response

```json
{
  "dataset_id": "ds_xyz789...",
  "status": "success",
  "message": "Data loaded and prepared successfully (3 rows, 3 channels)",
  "schema_summary": {
    "rows": 3,
    "columns": ["date", "geo", "kpi", "facebook_spend", "google_spend", "tv_spend", "Holiday_Flag", "Competitor_Price"],
    "date_range": {"start": "2023-01-01", "end": "2023-01-15"},
    "channels": ["facebook", "google", "tv"],
    "controls": ["Holiday_Flag", "Competitor_Price"],
    "has_geo": true,
    "columns_used": ["Week", "Revenue", "Region", "FB_Spend", "Google_Spend", "TV_Budget", "Holiday_Flag", "Competitor_Price"],
    "columns_dropped": [],
    "warnings": [
      "Dropped 1 unnamed/index columns"
    ],
    "inferred_frequency": "weekly",
    "strictness": {
      "strict_channels": true,
      "strict_optional": false,
      "strict_controls": false
    }
  }
}
```

## Best Practices

### 1. Always Review Warnings

Check the `warnings` array in the response:
- High percentage of missing values
- Many rows dropped
- Columns not found

### 2. Use Auto-Suggest First

For new datasets, use `/mmm/suggest-mapping` to get a starting point, then refine.

### 3. Start with Default Strictness

Use default strictness settings first. Only enable strict mode if you need validation.

### 4. Check Inferred Frequency

Verify the `inferred_frequency` matches your expectation (daily/weekly/monthly).

### 5. Monitor Columns Dropped

Review `columns_dropped` to ensure no important data was excluded.

## Troubleshooting

### Problem: "Date column not found"

**Solution:** Check exact column name (case-sensitive):
```bash
# List columns first
head -1 your_data.csv
```

### Problem: "No valid channel spend columns found"

**Solution:** Ensure at least one channel has a valid spend column that exists in the CSV.

### Problem: "Dataset too small after cleaning"

**Solution:** 
- Check warnings for why rows were dropped
- Verify date column is parseable
- Ensure KPI column has numeric values

### Problem: High percentage of missing values

**Solution:**
- Review data quality
- Consider using different columns
- Fill missing values in source data

## API Reference

### POST /mmm/suggest-mapping

Auto-detect column mapping.

**Request:**
```json
{
  "csv_path": "path/to/file.csv",
  "delimiter": ",",
  "encoding": "utf-8"
}
```

**Response:**
```json
{
  "suggested_mapping": {...},
  "confidence": {...},
  "message": "..."
}
```

### POST /mmm/load-data

Load and prepare data with mapping.

**Request:**
```json
{
  "csv_path": "path/to/file.csv",
  "mapping": {...},
  "delimiter": ",",
  "encoding": "utf-8",
  "persist_to_disk": true
}
```

**Response:**
```json
{
  "dataset_id": "...",
  "status": "success",
  "message": "...",
  "schema_summary": {...}
}
```

---

**For more information, see:**
- `MMM_API_USAGE.md` - Complete API documentation
- `REAL_MERIDIAN_INTEGRATION.md` - Meridian model details
- `tests/test_data_reader_robust.py` - Test examples
