# Helix Forecasting POC - Final Structure

## ✅ Complete Refactoring with Single Entry Point

The project has been successfully refactored with:
- **Single entry point**: `app/main.py`
- **Graph-based architecture**: Separate ML/DS and Visualization graphs
- **Environment-based mode switching**: `APP_MODE` variable
- **Clean folder structure**: Organized by concern

---

## 📁 Project Structure

```
Langgraph/
│
├── app/                         Main application directory
│   ├── main.py                  ⭐ SINGLE ENTRY POINT (both modes)
│   │
│   ├── graphs/                  ⭐ Graph orchestration layer
│   │   ├── chat_graph.py        Main orchestration graph
│   │   ├── ml_ds_graph.py       ML/DS graph for MMM execution
│   │   ├── viz_graph.py         Visualization graph
│   │   └── state_models.py      State definitions for all graphs
│   │
│   ├── ml_model/                ⭐ ML models (Marketing Mix Modeling)
│   │   ├── data_reader.py       CSV data loading & preparation
│   │   ├── meridian_runner.py   Google Meridian MMM execution
│   │   ├── dataset_store.py     Dataset registry
│   │   ├── output_parser.py     Result parsing
│   │   └── viz_builder.py       MMM visualization
│   │
│   ├── controller/              FastAPI controllers
│   │   └── controller_main.py   v2.0 API controller
│   │
│   ├── service/                 Business logic layer
│   │   ├── adapters/            Model adapters (baseline, meridian, robyn)
│   │   ├── forecast_service_v1.py
│   │   ├── router_service.py    Intent routing with MMM detection
│   │   ├── viz_service.py       Visualization service
│   │   └── ...
│   │
│   ├── tools/                   Tool contracts & schemas
│   ├── schema/                  Pydantic schemas
│   ├── util/                    Utility functions
│   ├── data/                    Data files
│   └── api/                     Additional API routes
│
├── MD/                          Documentation
├── runs/                        Middleware output directory
├── .venv/                       Python virtual environment
│
├── run_middleware.sh            Helper script (uses app/main.py)
├── run_middleware.py            Python helper (uses app/main.py)
│
└── [Documentation files]

DELETED:
- main.py (root) - Removed
- app/middleware_runner.py - Removed
```

---

## 🎯 Graph Architecture

### **Three-Layer Graph System**

```
┌─────────────────────────────────────────────────────┐
│           USER REQUEST                               │
│  "Analyze marketing channel ROI"                    │
└───────────────────┬─────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────────┐
│        CHAT GRAPH (Main Orchestrator)               │
│        app/graphs/chat_graph.py                     │
│                                                      │
│  normalize → route → decide_route                   │
│                         ↓                            │
│              ┌──────────┼──────────┐                │
│              ↓          ↓          ↓                │
│         forecast   ml_ds_graph  fallback            │
└──────────────┬────────────┬─────────────────────────┘
               ↓            ↓
    ┌──────────────┐  ┌─────────────────────────┐
    │   FORECAST   │  │   ML/DS GRAPH           │
    │   SERVICE    │  │   app/graphs/ml_ds_graph│
    └──────┬───────┘  │                         │
           │          │  load_mmm_data          │
           │          │       ↓                 │
           │          │  execute_mmm_model      │
           │          │       ↓                 │
           │          │  compute_roi_metrics    │
           │          │       ↓                 │
           │          │  validate_results       │
           │          │       ↓                 │
           │          │  format_ml_output       │
           │          └────────┬────────────────┘
           │                   │
           └───────────────────┘
                     ↓
        ┌───────────────────────────┐
        │  VISUALIZATION GRAPH      │
        │  app/graphs/viz_graph.py  │
        │                           │
        │  prepare_viz_data         │
        │       ↓                   │
        │  generate_plotly_spec     │
        │       ↓                   │
        │  validate_viz_output      │
        └───────────┬───────────────┘
                    ↓
        ┌───────────────────────────┐
        │  BACK TO CHAT GRAPH       │
        │  synthesize_answer        │
        │       ↓                   │
        │  audit_log                │
        │       ↓                   │
        │  RETURN RESPONSE          │
        └───────────────────────────┘
```

---

## 🚀 How to Run

### **Method 1: Direct Execution**

#### Microservice Mode (API Server)
```bash
export APP_MODE=microservice
python app/main.py
```

Server starts at http://localhost:8080

#### Middleware Mode (Batch Processing)
```bash
export APP_MODE=middleware
export SERIES_ID=product_b_weekly
export FORECAST_HORIZON=12
export FORECAST_FREQUENCY=W
python app/main.py
```

### **Method 2: Helper Scripts**

```bash
# Forecast only
./run_middleware.sh forecast

# MMM only
./run_middleware.sh mmm

# Both pipelines
./run_middleware.sh both
```

---

## 🔧 Environment Variables

### **Mode Selection** (Required)
- `APP_MODE` - "microservice" or "middleware"

### **Microservice Mode**
- `HOST` - Server host (default: 0.0.0.0)
- `PORT` - Server port (default: 8080)
- `RELOAD` - Hot reload (default: false)

### **Middleware Mode - Forecast**
- `SERIES_ID` - Time series identifier (required for forecast)
- `FORECAST_MODEL` - baseline/meridian/robyn (default: baseline)
- `FORECAST_HORIZON` - Number of periods (default: 12)
- `FORECAST_FREQUENCY` - D/W/M (default: W)

### **Middleware Mode - MMM**
- `MMM_CSV_PATH` - Path to CSV file
- `MMM_MAPPING_JSON` - JSON column mapping
- `MMM_CONFIG_JSON` - Model configuration

### **Output**
- `OUTPUT_DIR` - Output directory (default: runs)
- `RUN_ID` - Custom run ID (optional)

---

## 📊 API Examples

### **Forecast Request**
```bash
curl -X POST "http://localhost:8080/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Forecast next 12 weeks",
    "series_id": "product_b_weekly",
    "horizon": 12,
    "frequency": "W",
    "model": "baseline"
  }'
```

### **MMM Request** (Triggers ML/DS Graph)
```bash
curl -X POST "http://localhost:8080/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Analyze marketing channel ROI and attribution"
  }'
```

**Response includes**:
- `summary` - Grounded narrative
- `ml_result` - Forecast or MMM results
- `viz_result` - Plotly visualization
- `metadata` - Graph execution details

---

## 🎨 Key Features

### ✅ **Single Entry Point**
- One file: `app/main.py`
- Mode switching via `APP_MODE`
- No separate runner files

### ✅ **Graph Architecture**
- **Chat Graph**: Main orchestration
- **ML/DS Graph**: MMM execution (5 nodes)
- **Viz Graph**: Visualization (4 nodes)

### ✅ **Separation of Concerns**
- **graphs/**: Graph implementations
- **ml_model/**: ML models (MMM)
- **controller/**: API layer
- **service/**: Business logic

### ✅ **Deterministic Execution**
- All forecast values from math models
- No LLM hallucination
- Reproducible results

### ✅ **MMM Integration**
- Keyword-based routing ("ROI", "channel", "attribution")
- Separate ML/DS graph
- Full Meridian support

### ✅ **Flexible Visualization**
- Separate viz graph
- Works for forecast and MMM
- Plotly-based charts

---

## 🧪 Testing

### **Test 1: Forecast (Middleware)**
```bash
source .venv/bin/activate
export APP_MODE=middleware
export SERIES_ID=product_b_weekly
python app/main.py
```

**Expected**: Forecast generated, saved to `runs/{timestamp}.json`

### **Test 2: API Server**
```bash
source .venv/bin/activate
export APP_MODE=microservice
python app/main.py

# In another terminal:
curl http://localhost:8080/health
```

**Expected**: Server running, health check returns OK

### **Test 3: MMM via API**
```bash
curl -X POST "http://localhost:8080/chat" \
  -H "Content-Type: application/json" \
  -d '{"message": "Run MMM analysis"}'
```

**Expected**: ML/DS graph triggered, MMM results returned

---

## 📚 Documentation

- **`SIMPLIFIED_STRUCTURE.md`** - This refactoring summary
- **`MD/GRAPH_ARCHITECTURE_V2.md`** - Detailed graph architecture
- **`MD/REFACTORING_SUMMARY.md`** - What was built
- **`QUICK_START_V2.md`** - Quick reference
- **`MD/MIDDLEWARE_GUIDE.md`** - Middleware usage guide

---

## 🔄 What Changed

### **Before**
```
main.py (root)                    # Old entry point
app/middleware_runner.py          # Separate runner
MM_model/                         # Old location
```

### **After**
```
app/main.py                       # Single entry point ⭐
app/graphs/                       # Graph implementations ⭐
app/ml_model/                     # Moved & organized ⭐
```

### **Improvements**
- ✅ Single entry point
- ✅ Environment-based mode selection
- ✅ Graph-based architecture
- ✅ Separate ML/DS execution layer
- ✅ Separate visualization layer
- ✅ Better organization

---

## ✨ Summary

**The refactoring is complete!**

You now have:
- ✅ Single entry point: `app/main.py`
- ✅ Environment control: `APP_MODE` variable
- ✅ Separate ML/DS graph for MMM
- ✅ Separate visualization graph
- ✅ Clean folder structure
- ✅ Both modes working

**Run with**:
```bash
export APP_MODE=middleware
python app/main.py
```

**Ready to use!** 🎉
