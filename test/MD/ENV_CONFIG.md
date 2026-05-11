# Environment Variables Configuration

This document describes all environment variables used by the Helix Forecasting application.

## Application Mode

### `APP_NAME`
**Required**: Yes (defaults to `middleware`)  
**Options**: `microservice`, `middleware`  
**Description**: Determines how the application runs
- `microservice`: Starts FastAPI server for HTTP API endpoints
- `middleware`: Runs local pipelines and outputs JSON to files

**Example**:
```bash
export APP_NAME=middleware
```

---

## Microservice Mode Settings

Only used when `APP_NAME=microservice`

### `HOST`
**Default**: `0.0.0.0`  
**Description**: Host address for FastAPI server

### `PORT`
**Default**: `8080`  
**Description**: Port number for FastAPI server

### `RELOAD`
**Default**: `false`  
**Description**: Enable auto-reload on code changes (development only)

**Example**:
```bash
export APP_NAME=microservice
export HOST=0.0.0.0
export PORT=8080
export RELOAD=true
```

---

## Middleware Mode Settings

### `OUTPUT_DIR`
**Default**: `runs`  
**Description**: Directory where middleware output JSON files are saved

### `RUN_ID`
**Default**: Auto-generated timestamp (e.g., `20260119_120000`)  
**Description**: Unique identifier for the middleware run

**Example**:
```bash
export OUTPUT_DIR=runs
export RUN_ID=custom_run_001
```

---

## Forecast Pipeline Configuration

### `SERIES_ID`
**Required**: Yes (for forecast pipeline)  
**Options**: `product_a_daily`, `product_b_weekly`, `sample_monthly`, or custom  
**Description**: Time series identifier to forecast

### `FORECAST_MODEL`
**Default**: `baseline`  
**Options**: `baseline`, `meridian`, `robyn`  
**Description**: Forecasting model to use

### `FORECAST_HORIZON`
**Default**: `12`  
**Description**: Number of periods to forecast

### `FORECAST_FREQUENCY`
**Default**: `W`  
**Options**: `D` (Daily), `W` (Weekly), `M` (Monthly)  
**Description**: Time series frequency

**Example**:
```bash
export SERIES_ID=product_b_weekly
export FORECAST_MODEL=baseline
export FORECAST_HORIZON=12
export FORECAST_FREQUENCY=W
```

---

## MMM Pipeline Configuration

### `MMM_CSV_PATH`
**Required**: Yes (for MMM pipeline)  
**Description**: Path to CSV file containing marketing data

**Example**:
```bash
export MMM_CSV_PATH=app/data/geo_all_channels.csv
```

### `MMM_MAPPING_JSON`
**Required**: Yes (for MMM pipeline)  
**Format**: JSON string  
**Description**: Maps CSV columns to MMM requirements

**Structure**:
```json
{
  "date": "column_name_for_date",
  "kpi": "column_name_for_kpi",
  "channels": {
    "channel_name": {
      "spend": "column_for_spend",
      "impression": "column_for_impressions"
    }
  },
  "controls": ["control_var_1", "control_var_2"],
  "geo": "geo_column" 
}
```

**Example for geo_all_channels.csv**:
```bash
export MMM_MAPPING_JSON='{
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
}'
```

### `MMM_CONFIG_JSON`
**Required**: No  
**Format**: JSON string  
**Description**: MMM model configuration parameters

**Structure**:
```json
{
  "roi_calibration": null,
  "prior_distribution": "normal",
  "max_iter": 1000,
  "seed": 42,
  "extra_params": {}
}
```

**Example**:
```bash
export MMM_CONFIG_JSON='{"roi_calibration":null,"prior_distribution":"normal","max_iter":1000,"seed":42}'
```

---

## Optional Settings

### `MERIDIAN_STUB`
**Default**: `false`  
**Options**: `true`, `false`  
**Description**: Use stub mode for Meridian (generates deterministic mock results without real Meridian library)

**Example**:
```bash
export MERIDIAN_STUB=true
```

### Redis Cache Settings

```bash
export REDIS_HOST=localhost
export REDIS_PORT=6379
export REDIS_DB=0
export REDIS_PASSWORD=your_password
```

### Logging

```bash
export LOG_LEVEL=INFO  # DEBUG, INFO, WARNING, ERROR
```

---

## Complete Examples

### Run Forecast Only

```bash
export APP_NAME=middleware
export SERIES_ID=product_b_weekly
export FORECAST_MODEL=baseline
export FORECAST_HORIZON=12
export FORECAST_FREQUENCY=W

python main.py
```

### Run MMM Only

```bash
export APP_NAME=middleware
export MMM_CSV_PATH=app/data/geo_all_channels.csv
export MMM_MAPPING_JSON='{"date":"time","kpi":"conversions","channels":{"Channel0":{"spend":"Channel0_spend"}},"controls":[]}'

python main.py
```

### Run Both Pipelines

```bash
export APP_NAME=middleware
export SERIES_ID=product_b_weekly
export MMM_CSV_PATH=app/data/geo_all_channels.csv
export MMM_MAPPING_JSON='{"date":"time","kpi":"conversions","channels":{"Channel0":{"spend":"Channel0_spend"}},"controls":[]}'

python main.py
```

### Run Microservice (API Server)

```bash
export APP_NAME=microservice
export PORT=8080
export RELOAD=true

python main.py
```

---

## Quick Start Scripts

Instead of setting environment variables manually, use the provided helper scripts:

### Shell Script (Linux/Mac)
```bash
# Run both pipelines
./run_middleware.sh both

# Run forecast only
./run_middleware.sh forecast

# Run MMM only
./run_middleware.sh mmm
```

### Python Script (Cross-platform)
```bash
# Run both pipelines
python run_middleware.py both

# Run forecast only
python run_middleware.py forecast

# Run MMM only
python run_middleware.py mmm
```
