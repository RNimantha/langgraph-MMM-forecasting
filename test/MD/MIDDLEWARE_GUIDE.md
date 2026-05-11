# Middleware Mode - Quick Start Guide

## What is Middleware Mode?

Middleware mode allows you to run forecasting and MMM pipelines **locally without starting an HTTP server**. Results are saved as JSON files in the `runs/` directory.

This is ideal for:
- **Batch processing**: Run forecasts/MMM on a schedule
- **Integration**: Call from other applications/scripts
- **Offline processing**: No need for HTTP endpoints
- **CI/CD pipelines**: Automated testing and validation

---

## Quick Start

### Option 1: Use the Shell Script (Easiest)

```bash
# Run both forecast and MMM pipelines
./run_middleware.sh both

# Run only forecast
./run_middleware.sh forecast

# Run only MMM
./run_middleware.sh mmm
```

### Option 2: Use the Python Script

```bash
# Run both pipelines
python run_middleware.py both

# Run only forecast
python run_middleware.py forecast

# Run only MMM
python run_middleware.py mmm
```

### Option 3: Set Environment Variables Manually

```bash
export APP_NAME=middleware
export SERIES_ID=product_b_weekly
export FORECAST_HORIZON=12

python main.py
```

---

## Understanding the Output

### Console Output

When you run middleware mode, you'll see:

```
============================================================
🔬 HELIX FORECASTING - MIDDLEWARE MODE
============================================================
Running local pipelines (no HTTP required)...
============================================================

2026-01-19 11:29:25,677 [INFO] middleware_runner - Starting middleware run: 20260119_112925
2026-01-19 11:29:25,680 [INFO] forecast_service_v1 - Forecast request: model=baseline...
2026-01-19 11:29:25,750 [INFO] baseline_adapter - Running baseline forecast...
2026-01-19 11:29:25,755 [INFO] middleware_runner - MMM pipeline starting...
...
============================================================
📊 COMBINED OUTPUT
============================================================
{
  "run_id": "20260119_112925",
  "mode": "middleware",
  "forecast": { ... },
  "mmm": { ... },
  "metadata": { ... }
}
============================================================
✅ Results saved to: runs/20260119_112925.json
============================================================
```

### Output File Structure

Results are saved to `runs/{RUN_ID}.json`:

```json
{
  "run_id": "20260119_112925",
  "mode": "middleware",
  
  "forecast": {
    "status": "success",
    "summary": "Forecast for product_b_weekly using baseline model...",
    "forecast": {
      "points": [
        {"ds": "2023-01-01", "yhat": 100.5, "yhat_lower": 95.2, "yhat_upper": 105.8},
        ...
      ],
      "provenance": {
        "run_id": "...",
        "model_version": "1.0.0",
        ...
      }
    },
    "metadata": {
      "model_used": "baseline",
      "series_id": "product_b_weekly",
      "cache_hit": false
    }
  },
  
  "mmm": {
    "status": "success",
    "summary": "Marketing Mix Model identified 5 channel(s)...",
    "mmm": {
      "contribution_table": [
        {
          "channel": "Channel0",
          "contribution": 1234.56,
          "roi": 2.5,
          "mroi": 0.8
        },
        ...
      ],
      "fit_metrics": {
        "r_squared": 0.85,
        "mape": 0.12
      }
    },
    "metadata": {
      "channels": ["Channel0", "Channel1", ...],
      "stub_mode": true
    }
  },
  
  "metadata": {
    "started_at": "2026-01-19T05:59:25.677410",
    "finished_at": "2026-01-19T05:59:27.123456",
    "latency_ms": 1446.046,
    "output_file": "runs/20260119_112925.json",
    "env_config": { ... }
  }
}
```

---

## Configuration

### Forecast Pipeline

```bash
export SERIES_ID=product_b_weekly     # Required
export FORECAST_MODEL=baseline         # baseline, meridian, robyn
export FORECAST_HORIZON=12             # Number of periods
export FORECAST_FREQUENCY=W            # D, W, M
```

### MMM Pipeline

```bash
export MMM_CSV_PATH=app/data/geo_all_channels.csv

export MMM_MAPPING_JSON='{
  "date": "time",
  "kpi": "conversions",
  "channels": {
    "Channel0": {"spend": "Channel0_spend", "impression": "Channel0_impression"}
  },
  "controls": ["competitor_sales_control", "Promo"]
}'
```

See [ENV_CONFIG.md](ENV_CONFIG.md) for complete documentation.

---

## Examples

### Example 1: Daily Forecast for 30 Days

```bash
export APP_NAME=middleware
export SERIES_ID=product_a_daily
export FORECAST_MODEL=baseline
export FORECAST_HORIZON=30
export FORECAST_FREQUENCY=D

python main.py
```

### Example 2: Weekly Forecast with Meridian

```bash
export APP_NAME=middleware
export SERIES_ID=product_b_weekly
export FORECAST_MODEL=meridian
export FORECAST_HORIZON=8
export FORECAST_FREQUENCY=W

python main.py
```

### Example 3: MMM Analysis Only

```bash
./run_middleware.sh mmm
```

This uses the preconfigured settings in `run_middleware.sh` to analyze the geo_all_channels.csv data.

### Example 4: Custom Run ID

```bash
export RUN_ID=weekly_forecast_2026w03
export SERIES_ID=product_b_weekly

./run_middleware.sh forecast
```

Output will be saved to: `runs/weekly_forecast_2026w03.json`

---

## Viewing Results

### View JSON Output

```bash
# Pretty print the latest run
cat runs/*.json | tail -n 1 | jq

# View specific run
cat runs/20260119_112925.json | jq

# Extract just the forecast summary
cat runs/20260119_112925.json | jq -r '.forecast.summary'

# Extract MMM contribution table
cat runs/20260119_112925.json | jq '.mmm.mmm.contribution_table'
```

### Process Results Programmatically

```python
import json
from pathlib import Path

# Load latest result
latest_run = sorted(Path('runs').glob('*.json'))[-1]
with open(latest_run) as f:
    result = json.load(f)

# Access forecast data
if result['forecast']:
    forecast_points = result['forecast']['forecast']['points']
    print(f"Forecast has {len(forecast_points)} points")

# Access MMM data
if result['mmm']:
    contrib = result['mmm']['mmm']['contribution_table']
    top_channel = max(contrib, key=lambda x: x['contribution'])
    print(f"Top channel: {top_channel['channel']} with ROI {top_channel['roi']}")
```

---

## Troubleshooting

### No Output Generated

**Problem**: Both `forecast` and `mmm` fields are `null`

**Solution**: Check that you've set the required environment variables:
- For forecast: `SERIES_ID` must be set
- For MMM: `MMM_CSV_PATH` and `MMM_MAPPING_JSON` must be set

### Cache Hits

**Problem**: Results seem cached from previous runs

**Solution**: Clear the cache:
```bash
# Clear forecast cache
curl -X POST http://localhost:8080/clear_cache

# Or restart with fresh cache
rm -rf .state/
```

### CSV Not Found

**Problem**: `MMM_CSV_PATH` file not found

**Solution**: Use absolute or relative path from project root:
```bash
export MMM_CSV_PATH=app/data/geo_all_channels.csv  # Correct
export MMM_CSV_PATH=/full/path/to/file.csv         # Also correct
```

### Invalid JSON Mapping

**Problem**: Error parsing `MMM_MAPPING_JSON`

**Solution**: Ensure valid JSON with proper escaping:
```bash
# Good - single-line JSON
export MMM_MAPPING_JSON='{"date":"time","kpi":"conversions"}'

# Bad - unescaped quotes
export MMM_MAPPING_JSON={"date":"time"}  # Missing outer quotes
```

---

## Integration Examples

### Shell Script Automation

```bash
#!/bin/bash
# weekly_forecast.sh - Run every Monday

export SERIES_ID=product_b_weekly
export FORECAST_HORIZON=4

python main.py

# Email results
cat runs/*.json | tail -n 1 | mail -s "Weekly Forecast" team@example.com
```

### Python Integration

```python
import subprocess
import json
import os

# Set environment
env = os.environ.copy()
env['APP_NAME'] = 'middleware'
env['SERIES_ID'] = 'product_b_weekly'

# Run middleware
subprocess.run(['python', 'main.py'], env=env)

# Load and process results
with open('runs/latest.json') as f:
    results = json.load(f)
    
# Do something with results...
```

### Cron Job

```cron
# Run forecast daily at 6 AM
0 6 * * * cd /path/to/Langgraph && ./run_middleware.sh forecast

# Run MMM weekly on Mondays at 7 AM
0 7 * * 1 cd /path/to/Langgraph && ./run_middleware.sh mmm
```

---

## Advanced Usage

### Custom Output Directory

```bash
export OUTPUT_DIR=results/forecasts
export SERIES_ID=product_b_weekly

python main.py
```

Results saved to: `results/forecasts/{RUN_ID}.json`

### Stub Mode for Testing

```bash
export MERIDIAN_STUB=true  # Use deterministic mock results
export FORECAST_MODEL=meridian

./run_middleware.sh forecast
```

### Multiple Series Processing

```bash
#!/bin/bash
# Process multiple series

for series in product_a_daily product_b_weekly sample_monthly; do
  export SERIES_ID=$series
  export RUN_ID="batch_$(date +%Y%m%d)_$series"
  python main.py
done
```

---

## Comparison: Middleware vs Microservice

| Feature | Middleware | Microservice |
|---------|-----------|--------------|
| HTTP Server | ❌ No | ✅ Yes |
| Interactive | ❌ No | ✅ Yes (API) |
| Batch Processing | ✅ Yes | ❌ Limited |
| Automation | ✅ Easy | ⚠️ Requires HTTP calls |
| Output Format | 📄 JSON files | 📡 HTTP responses |
| Persistence | ✅ Files | ⚠️ Stateless |
| Use Case | Scheduled jobs, CI/CD | Web apps, chatbots |

---

## Next Steps

- See [ENV_CONFIG.md](ENV_CONFIG.md) for all configuration options
- See [README.md](README.md) for general project documentation
- See [QUICKSTART.md](QUICKSTART.md) for microservice mode setup
- See [MMM_COMPLETE.md](MMM_COMPLETE.md) for MMM details
