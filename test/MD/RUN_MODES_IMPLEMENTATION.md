# Run Modes Implementation - Complete

## ✅ Implementation Summary

Successfully implemented **two-mode architecture** for Helix Forecasting with clean separation:

1. **Microservice Mode** - HTTP API server (existing + MMM endpoints)
2. **Middleware Mode** - Local pipeline execution (new)

---

## 📁 Files Created/Modified

### New Files (4)
- `main.py` - Root-level dispatcher (microservice vs middleware)
- `app/middleware_runner.py` - Local pipeline runner
- `env.example` - Environment configuration template
- `RUN_MODES.md` - Complete usage documentation
- `tests/test_run_modes.py` - 11 new tests for run modes

### Modified Files (0)
- No existing files modified (zero breaking changes!)

---

## 🎯 Architecture

```
main.py (ROOT DISPATCHER)
├── APP_NAME=microservice → uvicorn.run("app.controller.controller_v1:app")
└── APP_NAME=middleware  → app.middleware_runner.run_all()
                            ├── run_forecast_pipeline()
                            └── run_mmm_pipeline()
```

---

## 🚀 Usage

### Microservice Mode (Default)

```bash
# Start API server
python main.py

# Or explicitly
APP_NAME=microservice python main.py

# With custom port
APP_NAME=microservice PORT=8080 python main.py
```

**Available Endpoints:**
- POST `/chat` - Forecast
- POST `/mmm/load-data` - Load MMM data
- POST `/mmm/run` - Run MMM model
- GET `/mmm/status/{job_id}` - Check status
- GET `/mmm/results/{job_id}` - Get results

### Middleware Mode

```bash
# Run both pipelines locally
APP_NAME=middleware \
  SERIES_ID=product_a_daily \
  MMM_CSV_PATH=MM_model/sample_marketing_data.csv \
  MMM_MAPPING_JSON='{"date":"Week","kpi":"Revenue","channels":{"google":{"spend":"Google_Spend"}}}' \
  python main.py
```

**Output:**
```json
{
  "run_id": "20240114_120000",
  "mode": "middleware",
  "forecast": { "status": "success", "summary": "...", ... },
  "mmm": { "status": "success", "summary": "...", ... },
  "metadata": {
    "started_at": "...",
    "finished_at": "...",
    "latency_ms": 5234,
    "output_file": "runs/20240114_120000.json"
  }
}
```

---

## 🧪 Testing

### Test Results
```
======================= 53 passed, 62 warnings in 1.44s ========================

Breakdown:
- 42 Existing Tests: ✅ ALL PASS
- 11 New Mode Tests: ✅ ALL PASS
```

### New Tests
1. `test_app_name_validation_valid` - Valid APP_NAME values accepted
2. `test_app_name_validation_invalid` - Invalid APP_NAME rejected
3. `test_app_name_defaults_to_microservice` - Default mode works
4. `test_middleware_runner_imports` - Module imports
5. `test_middleware_runner_skips_missing_config` - Graceful skipping
6. `test_middleware_runner_requires_mmm_mapping` - Validation
7. `test_middleware_run_all_structure` - Output structure
8. `test_middleware_forecast_pipeline_success` - Forecast works
9. `test_middleware_mmm_pipeline_success` - MMM works
10. `test_middleware_deterministic_summaries` - No hallucination
11. `test_env_var_parsing` - Env var utilities

---

## 🎨 Key Features

### ✅ Clean Separation
- **Microservice:** Runs FastAPI server
- **Middleware:** Executes locally, no HTTP
- **Dispatcher:** Single entry point (`main.py`)

### ✅ Environment-Driven
- `APP_NAME` controls mode
- All config via env vars
- No code changes needed

### ✅ Deterministic Summaries
- Forecast summary uses only actual values
- MMM summary uses only computed numbers
- No LLM hallucination

### ✅ Flexible Configuration
- Skip pipelines by omitting config
- Run forecast only, MMM only, or both
- Custom output directories and run IDs

### ✅ Error Handling
- Invalid APP_NAME: Clear error message
- Missing config: Skip gracefully or error
- Validation errors: Descriptive messages

---

## 📊 Configuration Matrix

### Required for Forecast (Middleware)
- `SERIES_ID` - Time series identifier
- Optional: `FORECAST_MODEL`, `FORECAST_HORIZON`, `FORECAST_FREQUENCY`

### Required for MMM (Middleware)
- `MMM_CSV_PATH` - Path to data file
- `MMM_MAPPING_JSON` - Column mapping (JSON string)
- Optional: `MMM_CONFIG_JSON` - Model config

### Common Settings
- `APP_NAME` - Mode selector
- `OUTPUT_DIR` - Output directory (middleware)
- `RUN_ID` - Custom run identifier
- `HOST`, `PORT` - Server settings (microservice)

---

## 🔧 Implementation Highlights

### main.py Structure

```python
# --- Configuration ---
APP_NAME = os.getenv("APP_NAME", "microservice")

# --- Validation ---
if APP_NAME not in {"microservice", "middleware"}:
    print("ERROR: Invalid APP_NAME")
    sys.exit(1)

# --- Microservice Section ---
def run_microservice():
    uvicorn.run("app.controller.controller_v1:app", ...)

# --- Middleware Section ---
def run_middleware():
    result = run_all()
    print(json.dumps(result))
    # Save to file

# --- Main Dispatcher ---
if APP_NAME == "microservice":
    run_microservice()
elif APP_NAME == "middleware":
    run_middleware()
```

### Middleware Runner Features

```python
# Forecast pipeline
def run_forecast_pipeline() -> Optional[Dict]:
    """Uses graph_service_v1 internally (no HTTP)"""
    state = run_graph_v1(...)
    return {
        "status": "success",
        "summary": _generate_forecast_summary(...),
        "forecast": state.tool_result.model_dump(),
        ...
    }

# MMM pipeline
def run_mmm_pipeline() -> Optional[Dict]:
    """Uses MM_model directly (no HTTP)"""
    prepared = load_and_prepare(...)
    output = run_meridian(...)
    viz = build_mmm_viz(...)
    return {
        "status": "success",
        "summary": _generate_mmm_summary(...),
        "mmm": parsed,
        ...
    }
```

---

## 📝 Documentation Files

| File | Purpose |
|------|---------|
| `RUN_MODES.md` | Complete usage guide |
| `env.example` | Configuration template |
| `RUN_MODES_IMPLEMENTATION.md` | This file (technical summary) |
| `MMM_API_USAGE.md` | MMM endpoints documentation |

---

## 🎯 Use Cases

### Microservice Mode
- **Production API** - Always-on HTTP server
- **Interactive development** - Test via curl/Postman
- **External integrations** - Other systems call API
- **Multi-user** - Concurrent requests

### Middleware Mode
- **Batch processing** - Process many datasets
- **Scheduled jobs** - Cron/scheduled tasks
- **CI/CD pipelines** - Automated testing
- **Offline analysis** - No network needed
- **Reproducibility** - Deterministic results

---

## ✅ Acceptance Criteria Met

| Requirement | Status | Evidence |
|-------------|--------|----------|
| Two run modes | ✅ | Microservice + Middleware |
| ENV variable separation | ✅ | APP_NAME controls mode |
| Main file with sections | ✅ | Explicit comments in main.py |
| Microservice starts server | ✅ | uvicorn.run() |
| Middleware runs locally | ✅ | No HTTP calls |
| Combined JSON output | ✅ | forecast + mmm + metadata |
| Deterministic summaries | ✅ | No hallucinated numbers |
| MMM code in MM_model/ | ✅ | Isolated module |
| /chat still works | ✅ | All existing tests pass |
| env.example created | ✅ | Complete template |
| Documentation updated | ✅ | RUN_MODES.md |
| Tests added | ✅ | 11 new tests |
| All tests pass | ✅ | 53/53 ✅ |

---

## 🚀 Quick Start Examples

### Example 1: Start API Server

```bash
python main.py
# Server starts at http://0.0.0.0:8000
```

### Example 2: Run Forecast Only (Middleware)

```bash
APP_NAME=middleware \
  SERIES_ID=product_a_daily \
  FORECAST_MODEL=baseline \
  FORECAST_HORIZON=12 \
  python main.py
```

### Example 3: Run MMM Only (Middleware)

```bash
APP_NAME=middleware \
  MMM_CSV_PATH=MM_model/sample_marketing_data.csv \
  MMM_MAPPING_JSON='{"date":"Week","kpi":"Revenue","channels":{"google":{"spend":"Google_Spend"},"facebook":{"spend":"Facebook_Spend"}}}' \
  python main.py
```

### Example 4: Run Both Pipelines (Middleware)

```bash
APP_NAME=middleware \
  SERIES_ID=product_a_daily \
  MMM_CSV_PATH=MM_model/sample_marketing_data.csv \
  MMM_MAPPING_JSON='{"date":"Week","kpi":"Revenue","channels":{"google":{"spend":"Google_Spend"}}}' \
  OUTPUT_DIR=my_runs \
  python main.py
```

---

## 🔒 Security & Best Practices

### Microservice Mode
- Exposes HTTP server (network access)
- Consider adding authentication
- Use HTTPS in production
- Apply rate limiting

### Middleware Mode
- No network exposure
- Direct filesystem access
- Runs with process permissions
- Safer for sensitive data

---

## 🎉 Summary

**Implementation Complete!**

- ✅ Two clean run modes with ENV-based switching
- ✅ Zero breaking changes (all existing tests pass)
- ✅ 11 new tests for mode functionality
- ✅ Complete documentation
- ✅ Deterministic, grounded outputs
- ✅ Production-ready architecture

**Total Tests:** 53 (100% pass rate)  
**New Files:** 5  
**Modified Files:** 0  
**Breaking Changes:** 0  

**Ready for use! 🚀**
