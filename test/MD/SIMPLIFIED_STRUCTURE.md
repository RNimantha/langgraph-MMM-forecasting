# ✅ Simplified Structure - Single Entry Point

## Overview

The project now has a **single entry point** inside the `app` folder:

```
app/main.py
```

Switch between modes using the `APP_MODE` environment variable.

---

## 📁 Final Folder Structure

```
app/
├── main.py              ⭐ SINGLE ENTRY POINT (middleware & microservice)
│
├── controller/          FastAPI controllers
│   └── controller_main.py
│
├── graphs/              ⭐ Graph implementations
│   ├── chat_graph.py    Main orchestration graph
│   ├── ml_ds_graph.py   ML/DS graph for MMM
│   ├── viz_graph.py     Visualization graph
│   └── state_models.py  State definitions
│
├── ml_model/            ⭐ ML models (MMM)
│   ├── data_reader.py
│   ├── meridian_runner.py
│   └── ...
│
├── service/             Business logic
├── util/                Utilities
├── data/                Data files
├── tools/               Tool contracts
├── schema/              Pydantic schemas
└── api/                 Additional routes
```

---

## 🚀 How to Run

### **Option 1: Microservice Mode** (HTTP API)

```bash
export APP_MODE=microservice
python app/main.py
```

Server starts at http://localhost:8080

### **Option 2: Middleware Mode** (Batch Processing)

```bash
export APP_MODE=middleware
export SERIES_ID=product_b_weekly
export FORECAST_HORIZON=12
python app/main.py
```

Results saved to `runs/{timestamp}.json`

---

## 🔧 Environment Variables

### **Common**
- `APP_MODE` - "microservice" or "middleware" (required)
- `HOST` - Server host (default: 0.0.0.0)
- `PORT` - Server port (default: 8080)
- `OUTPUT_DIR` - Output directory (default: runs)

### **Forecast Pipeline**
- `SERIES_ID` - Time series to forecast (required for forecast)
- `FORECAST_MODEL` - Model: baseline/meridian/robyn
- `FORECAST_HORIZON` - Number of periods
- `FORECAST_FREQUENCY` - D/W/M

### **MMM Pipeline**
- `MMM_CSV_PATH` - Path to CSV file
- `MMM_MAPPING_JSON` - JSON column mapping
- `MMM_CONFIG_JSON` - Model configuration

---

## ✨ Quick Examples

### **Example 1: Forecast**
```bash
export APP_MODE=middleware
export SERIES_ID=product_b_weekly
export FORECAST_HORIZON=12
export FORECAST_FREQUENCY=W
python app/main.py
```

### **Example 2: API Server**
```bash
export APP_MODE=microservice
export PORT=8080
python app/main.py

# Then:
curl -X POST "http://localhost:8080/chat" \
  -H "Content-Type: application/json" \
  -d '{"message": "Forecast next 12 weeks", "series_id": "product_b_weekly"}'
```

### **Example 3: Helper Script**
```bash
# Uses preconfigured settings
./run_middleware.sh forecast
./run_middleware.sh mmm
./run_middleware.sh both
```

---

## 📊 What Happens

### **Middleware Mode**:
1. Reads environment variables
2. Runs graph pipelines (forecast/MMM)
3. Generates visualizations
4. Saves JSON to `runs/`
5. Prints output to console
6. Exits

### **Microservice Mode**:
1. Starts FastAPI server
2. Listens for HTTP requests
3. Processes via graph orchestration
4. Returns JSON responses
5. Runs continuously

---

## 🎯 Key Features

✅ **Single Entry Point**: `app/main.py`  
✅ **Environment-Based**: Switch modes via `APP_MODE`  
✅ **No Separate Runners**: Everything in one file  
✅ **Clean Structure**: Graphs, models, services organized  
✅ **Graph Architecture**: ML/DS and Viz sub-graphs  

---

## 📝 Deleted Files

The following files were **removed** (functionality moved to `app/main.py`):
- ~~`main.py`~~ (root)
- ~~`app/middleware_runner.py`~~

Now everything runs from: **`app/main.py`**

---

## 🔄 Migration

**Before**:
```bash
python main.py                    # Old way
export APP_NAME=middleware
python main.py
```

**After**:
```bash
export APP_MODE=middleware        # New way
python app/main.py
```

---

## ✅ Status

- ✅ Single entry point: `app/main.py`
- ✅ Environment variable control: `APP_MODE`
- ✅ Both modes working
- ✅ Graph architecture v2.0
- ✅ All functionality preserved

**Ready to use!** 🎉
