# MMM Meridian API Usage Guide

## Overview

The Helix Forecasting system now includes **Marketing Mix Modeling (MMM)** capabilities powered by Google Meridian. This guide explains how to use the MMM API endpoints.

## Key Features

- **Flexible Data Mapping**: Map any CSV columns to MMM requirements
- **Multi-Channel Attribution**: Analyze contribution and ROI across marketing channels
- **Caching**: Automatic result caching for identical requests
- **Deterministic Summaries**: AI-generated summaries grounded only in actual results
- **Stub Mode**: Test without Meridian library installed

---

## API Endpoints

### 1. POST `/mmm/load-data`

Load and prepare CSV data for MMM analysis.

**Request Body:**

```json
{
  "csv_path": "/path/to/data.csv",
  "mapping": {
    "date": "DateColumnName",
    "kpi": "KPIColumnName",
    "geo": "GeoColumnName",  // Optional
    "channels": {
      "google_search": {
        "spend": "GSearch_Spend",
        "impressions": "GSearch_Impr",  // Optional
        "clicks": "GSearch_Clicks"      // Optional
      },
      "facebook": {
        "spend": "FB_Spend",
        "impressions": "FB_Impr"
      }
    },
    "controls": ["PriceIndex", "PromoFlag", "HolidayFlag"]  // Optional
  },
  "delimiter": ",",
  "encoding": "utf-8",
  "persist_to_disk": true
}
```

**Response:**

```json
{
  "dataset_id": "a1b2c3d4-...",
  "status": "success",
  "message": "Data loaded and prepared successfully (52 rows, 3 channels)",
  "schema_summary": {
    "rows": 52,
    "columns": ["date", "kpi", "google_search_spend", "facebook_spend", "..."],
    "date_range": {
      "start": "2023-01-01",
      "end": "2023-12-31"
    },
    "channels": ["google_search", "facebook"],
    "controls": ["PriceIndex"],
    "has_geo": false,
    "dataset_hash": "a1b2c3..."
  }
}
```

**curl Example:**

```bash
curl -X POST "http://localhost:8000/mmm/load-data" \
  -H "Content-Type: application/json" \
  -d '{
    "csv_path": "/path/to/marketing_data.csv",
    "mapping": {
      "date": "Week",
      "kpi": "Revenue",
      "channels": {
        "google": {
          "spend": "Google_Spend_USD",
          "impressions": "Google_Impressions"
        },
        "facebook": {
          "spend": "FB_Spend_USD",
          "clicks": "FB_Clicks"
        }
      },
      "controls": ["Seasonality", "Promotion"]
    }
  }'
```

---

### 2. POST `/mmm/run`

Run Meridian MMM model on prepared dataset.

**Request Body:**

```json
{
  "dataset_id": "a1b2c3d4-...",
  "config": {
    "roi_calibration": {
      "google_search": 2.5,
      "facebook": 3.0
    },
    "prior_distribution": "normal",
    "max_iter": 1000,
    "seed": 42,
    "extra_params": {}
  },
  "use_cache": true
}
```

**Response:**

```json
{
  "job_id": "e5f6g7h8-...",
  "status": "succeeded",
  "message": "Model completed successfully",
  "estimated_time_seconds": null
}
```

**curl Example:**

```bash
# Run with default config
curl -X POST "http://localhost:8000/mmm/run" \
  -H "Content-Type: application/json" \
  -d '{
    "dataset_id": "a1b2c3d4-...",
    "use_cache": true
  }'

# Run with custom config
curl -X POST "http://localhost:8000/mmm/run" \
  -H "Content-Type: application/json" \
  -d '{
    "dataset_id": "a1b2c3d4-...",
    "config": {
      "max_iter": 500,
      "seed": 123
    },
    "use_cache": false
  }'
```

---

### 3. GET `/mmm/status/{job_id}`

Check the status of an MMM job.

**Response:**

```json
{
  "job_id": "e5f6g7h8-...",
  "status": "succeeded",
  "message": "Completed successfully",
  "progress_percent": 100,
  "created_at": "2026-01-14T10:30:00",
  "completed_at": "2026-01-14T10:30:05"
}
```

**curl Example:**

```bash
curl -X GET "http://localhost:8000/mmm/status/e5f6g7h8-..."
```

---

### 4. GET `/mmm/results/{job_id}`

Get the results of a completed MMM job.

**Response:**

```json
{
  "summary": "Marketing Mix Model identified 2 channel(s) contributing to KPI. Top channel: Google with 4523.45 contribution (62.3% of total incremental). High-performing channels (ROI > 2.0): Google, Facebook. Model fit: R² = 0.872.",
  "mmm": {
    "contribution_table": [
      {
        "channel": "google",
        "contribution": 4523.45,
        "roi": 2.85,
        "mroi": 2.42
      },
      {
        "channel": "facebook",
        "contribution": 2731.22,
        "roi": 3.15,
        "mroi": 2.68
      }
    ],
    "timeseries": {
      "date": ["2023-01-01", "2023-01-08", "..."],
      "baseline": [1000.0, 1010.0, "..."],
      "incremental_by_channel": {
        "google": [120.5, 135.2, "..."],
        "facebook": [85.3, 92.1, "..."]
      }
    },
    "fit_metrics": {
      "r_squared": 0.872,
      "mape": 0.085,
      "nrmse": 0.12
    },
    "model_params": {
      "stub_mode": true,
      "channels": ["google", "facebook"]
    }
  },
  "viz": {
    "plotly_spec": {
      "data": [...],
      "layout": {...}
    }
  },
  "metadata": {
    "model": "meridian",
    "dataset_id": "a1b2c3d4-...",
    "job_id": "e5f6g7h8-...",
    "cache_hit": false,
    "latency_ms": 52.3,
    "completed_at": "2026-01-14T10:30:05"
  }
}
```

**curl Example:**

```bash
curl -X GET "http://localhost:8000/mmm/results/e5f6g7h8-..."
```

---

## Complete Workflow Example

### Step 1: Prepare Your CSV Data

Your CSV should have:
- **Date column**: Dates or timestamps
- **KPI column**: Target metric (revenue, conversions, etc.)
- **Channel columns**: Spend, impressions, clicks for each marketing channel
- **Control columns** (optional): Seasonality, promotions, holidays, etc.

Example CSV (`marketing_data.csv`):

```csv
Week,Revenue,Google_Spend,Google_Impr,FB_Spend,FB_Clicks,Price,Holiday
2023-01-01,5000,500,50000,400,2000,10.99,0
2023-01-08,5200,520,52000,420,2100,10.99,0
2023-01-15,5100,510,51000,410,2050,10.99,1
...
```

### Step 2: Load Data

```bash
DATASET_ID=$(curl -s -X POST "http://localhost:8000/mmm/load-data" \
  -H "Content-Type: application/json" \
  -d '{
    "csv_path": "/path/to/marketing_data.csv",
    "mapping": {
      "date": "Week",
      "kpi": "Revenue",
      "channels": {
        "google": {
          "spend": "Google_Spend",
          "impressions": "Google_Impr"
        },
        "facebook": {
          "spend": "FB_Spend",
          "clicks": "FB_Clicks"
        }
      },
      "controls": ["Price", "Holiday"]
    }
  }' | jq -r '.dataset_id')

echo "Dataset ID: $DATASET_ID"
```

### Step 3: Run MMM Model

```bash
JOB_ID=$(curl -s -X POST "http://localhost:8000/mmm/run" \
  -H "Content-Type: application/json" \
  -d "{
    \"dataset_id\": \"$DATASET_ID\",
    \"use_cache\": true
  }" | jq -r '.job_id')

echo "Job ID: $JOB_ID"
```

### Step 4: Check Status (if needed)

```bash
curl -X GET "http://localhost:8000/mmm/status/$JOB_ID" | jq
```

### Step 5: Get Results

```bash
curl -X GET "http://localhost:8000/mmm/results/$JOB_ID" | jq
```

---

## Configuration Options

### Meridian Config Parameters

- **`roi_calibration`**: Dict of channel -> expected ROI (for prior calibration)
- **`prior_distribution`**: "normal" (default) or other distribution types
- **`max_iter`**: Maximum iterations (100-10000, default 1000)
- **`seed`**: Random seed for reproducibility (default 42)
- **`extra_params`**: Additional model-specific parameters

---

## Stub Mode for Testing

If the Meridian library is not installed, set:

```bash
export MERIDIAN_STUB=true
```

In stub mode:
- Returns **deterministic** fake results based on spend proportions
- Useful for CI/CD pipelines and development
- Results are mathematically consistent but not real model outputs

---

## Data Requirements

### Required Columns
- **Date**: Must be parseable as datetime
- **KPI**: Numeric target variable
- **At least 1 channel spend**: Numeric spend data

### Optional Columns
- **Geo**: Geographic identifier (for geo-level modeling)
- **Channel impressions/clicks**: Additional media metrics
- **Controls**: External factors (price, promotions, seasonality, holidays)

### Validation Rules
- Minimum 3 data points after cleaning
- No nulls in date or KPI columns
- All spend/metric columns must be numeric
- Dates must be sortable

---

## Caching

Results are automatically cached based on:
- Dataset ID
- Model configuration

**Cache layers:**
- **L1 (Memory)**: Fast, lost on restart
- **L2 (Redis)**: Persistent, 1-hour TTL

To bypass cache:
```json
{
  "use_cache": false
}
```

---

## Output Files

Results are saved to:
```
MM_model/outputs/{job_id}.json
```

Prepared datasets (if persist enabled):
```
MM_model/artifacts/{dataset_id}.parquet
MM_model/artifacts/{dataset_id}_meta.json
```

---

## Error Handling

### Common Errors

**400 Bad Request**
- Missing required columns
- Invalid data format
- Meridian library not installed (set `MERIDIAN_STUB=true`)

**404 Not Found**
- Dataset ID or Job ID not found

**500 Internal Server Error**
- Model run failure
- File I/O errors

---

## Integration with Existing /chat Endpoint

MMM results follow the same **Helix response format** as forecasting:
- `summary`: Grounded narrative
- `mmm`: Structured data
- `viz`: Plotly JSON spec
- `metadata`: Job info

This allows seamless integration into your existing Helix workflows.

---

## Tips & Best Practices

1. **Date Frequency**: Use consistent intervals (weekly recommended for MMM)
2. **Data Quality**: Clean your data before loading (handle outliers, nulls)
3. **Channel Naming**: Use descriptive, consistent names (e.g., "google_search", not "GS")
4. **Controls**: Include relevant external factors for better model fit
5. **ROI Calibration**: Use known ROI values to improve model accuracy
6. **Caching**: Enable caching for repeated analysis

---

## Support & Troubleshooting

For issues or questions:
1. Check logs: `docker-compose logs app`
2. Verify data format matches mapping
3. Ensure MERIDIAN_STUB=true if library not installed
4. Review test examples in `tests/test_mmm_endpoints.py`

---

## Example: Full Python Script

```python
import requests
import json

BASE_URL = "http://localhost:8000"

# 1. Load data
load_response = requests.post(f"{BASE_URL}/mmm/load-data", json={
    "csv_path": "/path/to/data.csv",
    "mapping": {
        "date": "Week",
        "kpi": "Revenue",
        "channels": {
            "google": {"spend": "Google_Spend"},
            "facebook": {"spend": "FB_Spend"}
        },
        "controls": []
    }
})
dataset_id = load_response.json()["dataset_id"]
print(f"Dataset loaded: {dataset_id}")

# 2. Run MMM
run_response = requests.post(f"{BASE_URL}/mmm/run", json={
    "dataset_id": dataset_id,
    "use_cache": True
})
job_id = run_response.json()["job_id"]
print(f"Job started: {job_id}")

# 3. Get results
results = requests.get(f"{BASE_URL}/mmm/results/{job_id}").json()
print(f"Summary: {results['summary']}")
print(f"Top channel: {results['mmm']['contribution_table'][0]['channel']}")
```

---

## Next Steps

- Explore visualization specs with Plotly
- Integrate MMM results into dashboards
- Use multi-geo modeling (set "geo" mapping)
- Experiment with ROI calibration
- Schedule periodic MMM runs for updated insights
