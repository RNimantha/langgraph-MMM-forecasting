# Helix Forecasting - Run Modes

## Overview

The Helix Forecasting system supports **two run modes** controlled by the `APP_NAME` environment variable:

1. **Microservice Mode** - HTTP API server (default)
2. **Middleware Mode** - Local pipeline execution

---

## 🚀 Microservice Mode

**Purpose:** Start a FastAPI server that exposes HTTP endpoints for forecasting and MMM.

### Usage

```bash
# Default mode (no APP_NAME needed)
python main.py

# Or explicitly
APP_NAME=microservice python main.py

# With custom host/port
APP_NAME=microservice HOST=0.0.0.0 PORT=8080 python main.py

# With auto-reload for development
APP_NAME=microservice RELOAD=true python main.py
```

### Available Endpoints

- `POST /chat` - Forecast with LangGraph pipeline
- `POST /mmm/load-data` - Load MMM data
- `POST /mmm/run` - Run MMM model
- `GET /mmm/status/{job_id}` - Check MMM job status
- `GET /mmm/results/{job_id}` - Get MMM results
- `GET /health` - Health check
- `GET /models` - List available models

### Configuration

```bash
# env.example
APP_NAME=microservice
HOST=0.0.0.0
PORT=8000
RELOAD=false
REDIS_URL=redis://localhost:6379/0
MERIDIAN_STUB=true
```

---

## 🔬 Middleware Mode

**Purpose:** Execute forecast and MMM pipelines locally without HTTP, output combined JSON.

### Usage

```bash
# Basic usage
APP_NAME=middleware python main.py

# With configuration
APP_NAME=middleware \
  SERIES_ID=product_a_daily \
  MMM_CSV_PATH=MM_model/sample_marketing_data.csv \
  MMM_MAPPING_JSON='{"date":"Week","kpi":"Revenue","channels":{"google":{"spend":"Google_Spend"}}}' \
  python main.py
```

### Configuration

#### Required Variables

```bash
# Forecast pipeline (optional - skip if not needed)
SERIES_ID=product_a_daily          # Time series to forecast
FORECAST_MODEL=baseline             # Model: baseline, meridian, robyn
FORECAST_HORIZON=12                 # Number of periods
FORECAST_FREQUENCY=W                # D (daily), W (weekly), M (monthly)

# MMM pipeline (optional - skip if not needed)
MMM_CSV_PATH=data/marketing.csv    # Path to MMM data CSV
MMM_MAPPING_JSON='{"date":"Week","kpi":"Revenue","channels":{"google":{"spend":"Google_Spend"},"facebook":{"spend":"FB_Spend"}},"controls":["Price"]}'
```

#### Optional Variables

```bash
OUTPUT_DIR=runs                     # Where to save results (default: runs/)
RUN_ID=20240114_120000             # Custom run ID (default: timestamp)
MMM_CONFIG_JSON='{"max_iter":1000,"seed":42}'  # MMM model config
```

### MMM Mapping Format

The `MMM_MAPPING_JSON` must be valid JSON:

```json
{
  "date": "Week",              // Required: date column name
  "kpi": "Revenue",            // Required: target metric column
  "geo": "Region",             // Optional: geographic column
  "channels": {                 // Required: at least one channel
    "google": {
      "spend": "Google_Spend",         // Required
      "impressions": "Google_Impr",    // Optional
      "clicks": "Google_Clicks"        // Optional
    },
    "facebook": {
      "spend": "FB_Spend",
      "clicks": "FB_Clicks"
    }
  },
  "controls": ["Price", "Promo", "Holiday"]  // Optional: external factors
}
```

### Output

#### Console Output

```json
{
  "run_id": "20240114_120000",
  "mode": "middleware",
  "forecast": {
    "status": "success",
    "summary": "Forecast for product_a_daily...",
    "forecast": { ... },
    "viz": { ... },
    "metadata": { ... }
  },
  "mmm": {
    "status": "success",
    "summary": "Marketing Mix Model identified 3 channels...",
    "mmm": {
      "contribution_table": [ ... ],
      "timeseries": { ... }
    },
    "viz": { ... },
    "metadata": { ... }
  },
  "metadata": {
    "started_at": "2024-01-14T12:00:00",
    "finished_at": "2024-01-14T12:00:05",
    "latency_ms": 5234,
    "output_file": "runs/20240114_120000.json"
  }
}
```

#### File Output

Results are also saved to: `{OUTPUT_DIR}/{run_id}.json`

---

## 📋 Complete Examples

### Example 1: Forecast Only

```bash
APP_NAME=middleware \
  SERIES_ID=product_a_daily \
  FORECAST_MODEL=baseline \
  FORECAST_HORIZON=8 \
  FORECAST_FREQUENCY=W \
  OUTPUT_DIR=my_runs \
  python main.py
```

### Example 2: MMM Only

```bash
APP_NAME=middleware \
  MMM_CSV_PATH=MM_model/sample_marketing_data.csv \
  MMM_MAPPING_JSON='{"date":"Week","kpi":"Revenue","channels":{"google":{"spend":"Google_Spend","impressions":"Google_Impressions"},"facebook":{"spend":"Facebook_Spend"},"tv":{"spend":"TV_Spend"}},"controls":["Price","Promo","Holiday"]}' \
  OUTPUT_DIR=mmm_runs \
  python main.py
```

### Example 3: Both Pipelines

```bash
APP_NAME=middleware \
  SERIES_ID=product_a_daily \
  FORECAST_MODEL=baseline \
  FORECAST_HORIZON=12 \
  FORECAST_FREQUENCY=W \
  MMM_CSV_PATH=MM_model/sample_marketing_data.csv \
  MMM_MAPPING_JSON='{"date":"Week","kpi":"Revenue","channels":{"google":{"spend":"Google_Spend"}}}' \
  OUTPUT_DIR=combined_runs \
  python main.py
```

### Example 4: Using .env file

Create a `.env` file:

```bash
APP_NAME=middleware
OUTPUT_DIR=runs
SERIES_ID=product_a_daily
FORECAST_MODEL=baseline
FORECAST_HORIZON=12
FORECAST_FREQUENCY=W
MMM_CSV_PATH=MM_model/sample_marketing_data.csv
MMM_MAPPING_JSON={"date":"Week","kpi":"Revenue","channels":{"google":{"spend":"Google_Spend"}}}
```

Then run:

```bash
# Load from .env
python-dotenv run python main.py

# Or use direnv, or manually export variables
export $(cat .env | xargs) && python main.py
```

---

## 🔧 Advanced Configuration

### Skipping Pipelines

If you only want to run one pipeline, omit the config for the other:

```bash
# Forecast only (no MMM)
APP_NAME=middleware SERIES_ID=product_a_daily python main.py

# MMM only (no forecast)
APP_NAME=middleware MMM_CSV_PATH=data.csv MMM_MAPPING_JSON='...' python main.py
```

### Custom Run IDs

```bash
APP_NAME=middleware \
  RUN_ID=experiment_001 \
  SERIES_ID=product_a_daily \
  python main.py

# Output: runs/experiment_001.json
```

### Different Output Directories

```bash
APP_NAME=middleware \
  OUTPUT_DIR=experiments/2024-01 \
  SERIES_ID=product_a_daily \
  python main.py
```

---

## ❌ Error Handling

### Invalid APP_NAME

```bash
APP_NAME=invalid python main.py
# ERROR: Invalid APP_NAME='invalid'
# Valid values: microservice, middleware
```

### Missing Required Config (Middleware)

```bash
APP_NAME=middleware python main.py
# WARNING: SERIES_ID not set, skipping forecast pipeline
# WARNING: MMM_CSV_PATH not set, skipping MMM pipeline
# (Both pipelines skipped - output will have null results)
```

### Invalid JSON

```bash
APP_NAME=middleware \
  MMM_MAPPING_JSON='invalid json' \
  python main.py
# ERROR: Invalid JSON in MMM_MAPPING_JSON: ...
```

---

## 🎯 Use Cases

### Microservice Mode

✅ Production API server  
✅ Interactive development with /chat  
✅ Integration with external systems  
✅ Real-time forecasting on demand  
✅ Multi-user access  

### Middleware Mode

✅ Batch processing  
✅ Scheduled jobs (cron)  
✅ CI/CD pipelines  
✅ Offline analysis  
✅ Reproducible experiments  
✅ Automated reporting  

---

## 📊 Performance Comparison

| Aspect | Microservice | Middleware |
|--------|--------------|------------|
| **Overhead** | HTTP + JSON parsing | None (direct calls) |
| **Startup** | Server + workers | Instant |
| **Latency** | ~50-100ms extra | Minimal |
| **Throughput** | Multiple requests | Single batch |
| **State** | Stateless (cache shared) | Local (in-process) |
| **Use Case** | Interactive, on-demand | Batch, scheduled |

---

## 🔒 Security Notes

### Microservice Mode

- Runs HTTP server (exposed to network)
- Consider adding authentication
- Use firewall rules
- Enable HTTPS in production

### Middleware Mode

- No network exposure
- Direct filesystem access
- Runs with process permissions
- Safer for untrusted data processing

---

## 🐛 Troubleshooting

### "Connection refused" in Microservice

```bash
# Check if server is running
curl http://localhost:8000/health

# Check port availability
lsof -i :8000

# Try different port
APP_NAME=microservice PORT=8080 python main.py
```

### "File not found" in Middleware

```bash
# Use absolute paths
APP_NAME=middleware \
  MMM_CSV_PATH=/full/path/to/data.csv \
  python main.py

# Or relative to project root
APP_NAME=middleware \
  MMM_CSV_PATH=MM_model/sample_marketing_data.csv \
  python main.py
```

### "Module not found"

```bash
# Ensure you're in project root
cd /path/to/Langgraph

# Activate virtual environment
source .venv/bin/activate

# Run
python main.py
```

---

## 📝 Summary

- **Default mode:** Microservice (HTTP API)
- **Middleware mode:** Local pipelines, no HTTP
- **Configuration:** Environment variables
- **Output:** JSON to stdout + file
- **Use `APP_NAME` to switch between modes**

For more details, see:
- `env.example` - Configuration template
- `MMM_API_USAGE.md` - MMM endpoints documentation
- `README_V1.md` - General system documentation
