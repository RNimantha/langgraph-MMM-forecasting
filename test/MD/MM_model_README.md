# MM_model - Marketing Mix Modeling Module

This module provides Google Meridian MMM integration for the Helix Forecasting system.

## Structure

```
MM_model/
├── __init__.py              # Package initialization
├── data_reader.py           # CSV loading & column mapping
├── dataset_store.py         # Dataset registry (memory + disk)
├── meridian_runner.py       # Meridian model runner (+ stub mode)
├── output_parser.py         # Convert outputs to Helix format
├── viz_builder.py           # Plotly visualization builder
├── artifacts/               # Prepared datasets (.parquet + meta.json)
├── outputs/                 # Job results (.json)
└── sample_marketing_data.csv # Example dataset
```

## Quick Start

### 1. Set Stub Mode (if Meridian not installed)

```bash
export MERIDIAN_STUB=true
```

### 2. Use the API

```bash
# Load data
curl -X POST "http://localhost:8000/mmm/load-data" \
  -H "Content-Type: application/json" \
  -d '{
    "csv_path": "MM_model/sample_marketing_data.csv",
    "mapping": {
      "date": "Week",
      "kpi": "Revenue",
      "channels": {
        "google": {"spend": "Google_Spend"},
        "facebook": {"spend": "Facebook_Spend"}
      }
    }
  }'
```

### 3. Or Use the Demo Script

```bash
python scripts/demo_mmm.py
```

## Module Components

### data_reader.py

Loads CSV files and applies flexible column mapping:
- Validates required columns
- Converts data types
- Handles missing values
- Generates dataset hash

### dataset_store.py

Manages prepared datasets:
- In-memory registry
- Optional disk persistence (parquet)
- Metadata tracking

### meridian_runner.py

Runs Meridian model:
- Real Meridian integration (when library available)
- Deterministic stub mode (for testing)
- Configurable parameters

### output_parser.py

Converts raw Meridian outputs to Helix standard format:
- Contribution table
- Timeseries decomposition
- Fit metrics

### viz_builder.py

Creates Plotly visualizations:
- Stacked area chart (contributions over time)
- Bar chart (ROI by channel)
- Returns JSON spec

## Data Format

### Input CSV Requirements

**Required columns:**
- Date (any parseable format)
- KPI (numeric)
- At least 1 channel spend (numeric)

**Optional columns:**
- Geo
- Channel impressions/clicks
- Control variables

### Example CSV

```csv
Week,Revenue,Google_Spend,Facebook_Spend,TV_Spend,Price,Promo
2023-01-01,5000,500,400,1000,10.99,0
2023-01-08,5200,520,420,1050,10.99,0
...
```

### Column Mapping Example

```json
{
  "date": "Week",
  "kpi": "Revenue",
  "channels": {
    "google": {
      "spend": "Google_Spend",
      "impressions": "Google_Impressions"
    },
    "facebook": {
      "spend": "Facebook_Spend",
      "clicks": "Facebook_Clicks"
    }
  },
  "controls": ["Price", "Promo"]
}
```

## Stub Mode

When `MERIDIAN_STUB=true`:
- Generates deterministic results
- Based on spend proportions
- Includes realistic ROI/mROI values
- Useful for testing and CI/CD

## Output Format

Results follow Helix response schema:

```json
{
  "summary": "Plain-English summary",
  "mmm": {
    "contribution_table": [...],
    "timeseries": {...},
    "fit_metrics": {...}
  },
  "viz": {"plotly_spec": {...}},
  "metadata": {...}
}
```

## Artifacts

Prepared datasets are saved to `artifacts/`:
- `{dataset_id}.parquet` - Data file
- `{dataset_id}_meta.json` - Metadata

Job results are saved to `outputs/`:
- `{job_id}.json` - Complete results

## See Also

- `../MMM_API_USAGE.md` - Complete API documentation
- `../MMM_IMPLEMENTATION_SUMMARY.md` - Implementation details
- `../scripts/demo_mmm.py` - Demo script
- `../tests/test_mmm_endpoints.py` - Test examples
