# Quick Start: Real Meridian MMM

## 1. Install Dependencies

```bash
pip install lightweight-mmm
```

This will install all required dependencies:
- `jax`, `jaxlib` - Numerical computing
- `numpyro` - Bayesian inference
- `tensorflow` - Backend
- `immutabledict`, `absl-py` - Utilities

## 2. Run the API Server

```bash
# Start the microservice
APP_NAME=microservice python main.py
```

## 3. Load Your Data

```bash
curl -X POST http://localhost:8000/mmm/load-data \
  -H "Content-Type: application/json" \
  -d '{
    "csv_path": "app/data/geo_all_channels.csv",
    "mapping": {
      "date": "time",
      "kpi": "conversions",
      "channels": {
        "channel0": {"spend": "Channel0_spend"},
        "channel1": {"spend": "Channel1_spend"},
        "channel2": {"spend": "Channel2_spend"}
      },
      "controls": []
    }
  }'
```

**Response:**
```json
{
  "dataset_id": "abc123...",
  "schema": {
    "rows": 6240,
    "channels": ["channel0", "channel1", "channel2"],
    "date_range": ["2021-01-25", "2023-12-25"]
  }
}
```

## 4. Run Real Meridian Model

```bash
curl -X POST http://localhost:8000/mmm/run \
  -H "Content-Type: application/json" \
  -d '{
    "dataset_id": "abc123...",
    "config": {
      "max_iter": 1000,
      "seed": 42
    }
  }'
```

**Response:**
```json
{
  "job_id": "job_xyz789...",
  "status": "running"
}
```

## 5. Check Status

```bash
curl http://localhost:8000/mmm/status/job_xyz789...
```

**Response:**
```json
{
  "job_id": "job_xyz789...",
  "status": "succeeded",
  "message": "MMM model completed successfully"
}
```

## 6. Get Results

```bash
curl http://localhost:8000/mmm/results/job_xyz789...
```

**Response:**
```json
{
  "summary": "Channel0 contributed 1,234,567.89 (ROI: 2.45, mROI: 2.21). Channel1 contributed 987,654.32 (ROI: 1.87, mROI: 1.68). Channel2 contributed 456,789.01 (ROI: 3.21, mROI: 2.89).",
  "mmm": {
    "contribution_table": [
      {
        "channel": "channel2",
        "contribution": 456789.01,
        "roi": 3.21,
        "mroi": 2.89
      },
      {
        "channel": "channel0",
        "contribution": 1234567.89,
        "roi": 2.45,
        "mroi": 2.21
      },
      {
        "channel": "channel1",
        "contribution": 987654.32,
        "roi": 1.87,
        "mroi": 1.68
      }
    ],
    "timeseries": {
      "date": ["2021-01-25", "2021-02-01", ...],
      "baseline": [12345.67, 12456.78, ...],
      "incremental_by_channel": {
        "channel0": [1234.56, 1345.67, ...],
        "channel1": [987.65, 1098.76, ...],
        "channel2": [456.78, 567.89, ...]
      }
    }
  },
  "viz": {
    "plotly_spec": { ... }
  },
  "metadata": {
    "model": "meridian",
    "real_meridian": true,
    "cache_hit": false,
    "latency_ms": 45678
  }
}
```

## Alternative: Middleware Mode

Run everything locally without HTTP:

```bash
APP_NAME=middleware \
MMM_CSV_PATH=app/data/geo_all_channels.csv \
MMM_MAPPING_JSON='{"date":"time","kpi":"conversions","channels":{"channel0":{"spend":"Channel0_spend"},"channel1":{"spend":"Channel1_spend"},"channel2":{"spend":"Channel2_spend"}}}' \
MMM_CONFIG_JSON='{"max_iter":1000,"seed":42}' \
python main.py
```

Output will be printed to console and saved to `runs/{run_id}.json`.

## Stub Mode (for Testing)

To use fake/deterministic results (faster, no library needed):

```bash
export MERIDIAN_STUB=true
APP_NAME=microservice python main.py
```

Then use the same API calls as above.

## Performance Tips

- **Reduce iterations for testing**: `"max_iter": 500` instead of `1000`
- **Use caching**: Repeated requests with same data/config return instantly
- **Aggregate data**: Use weekly/monthly instead of daily for large datasets

## Troubleshooting

### "No module named 'lightweight_mmm'"
```bash
pip install lightweight-mmm
```

### "Model takes too long"
Reduce iterations:
```json
{"max_iter": 500}
```

### "Out of memory"
- Aggregate data to weekly level
- Reduce number of channels
- Use fewer MCMC chains

---

**That's it!** You now have a fully functional real Meridian MMM integration.

For more details, see:
- `REAL_MERIDIAN_INTEGRATION.md` - Full documentation
- `REAL_MERIDIAN_STATUS.md` - Implementation status
- `MMM_API_USAGE.md` - Complete API reference
