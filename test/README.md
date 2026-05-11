# Helix Forecasting PoC - Graph Architecture v2.0

Production-grade forecasting and Marketing Mix Modeling with LangGraph orchestration.

---

## ✨ Features

✅ **Multi-Graph Architecture**: Chat, ML/DS, Visualization, and Training graphs  
✅ **Model Training**: Train Meridian/Robyn models via API or middleware  
✅ **Deterministic Forecasting**: All numbers from mathematical models  
✅ **Marketing Mix Modeling**: Analyze channel attribution and ROI  
✅ **Two Execution Modes**: Microservice (API) or Middleware (batch)  
✅ **Visualization**: Automatic Plotly chart generation  
✅ **Caching**: Multi-layer (L1 memory + L2 Redis)  

---

## 🚀 Quick Start

### **1. Install Dependencies**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### **2. Run as API Server (Microservice)**

```bash
export APP_MODE=microservice
python app/main.py
```

Server starts at http://localhost:8080

### **3. Run as Batch Job (Middleware)**

```bash
export APP_MODE=middleware
export SERIES_ID=product_b_weekly
python app/main.py
```

Results saved to `runs/{timestamp}.json`

---

## 📁 Project Structure

```
app/
├── main.py              ⭐ Single entry point (both modes)
│
├── graphs/              Graph implementations
│   ├── chat_graph.py    Main orchestration
│   ├── ml_ds_graph.py   ML/DS execution (MMM)
│   ├── viz_graph.py     Visualization
│   ├── training_graph.py Training orchestration
│   └── state_models.py  State definitions
│
├── ml_model/            Marketing Mix Models
│   ├── meridian_runner.py
│   ├── data_reader.py
│   └── ...
│
├── controller/          FastAPI controllers
├── service/             Business logic
├── util/                Utilities
├── data/                Data files
├── tools/               Tool contracts
└── schema/              Pydantic schemas
```

---

## 🎯 Usage Examples

### **Forecast (API)**
```bash
curl -X POST "http://localhost:8080/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Forecast next 12 weeks",
    "series_id": "product_b_weekly",
    "horizon": 12,
    "model": "baseline"
  }'
```

### **MMM Analysis (API)**
```bash
curl -X POST "http://localhost:8080/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Analyze marketing channel ROI"
  }'
```

### **Train Model (API)**
```bash
curl -X POST "http://localhost:8080/train" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "meridian",
    "series_id": "product_b_weekly",
    "frequency": "W",
    "use_demo_data": true
  }'
```

### **Train Model (Middleware)**
```bash
export APP_MODE=middleware
export TRAIN_MODEL=meridian
export TRAIN_SERIES_ID=product_b_weekly
export TRAIN_FREQUENCY=W
python app/main.py
```

---

## 📊 Graph Architecture

### **Four Graphs**:

1. **Chat Graph** - Main orchestration, routes to sub-graphs
2. **ML/DS Graph** - Executes MMM models (5 nodes)
3. **Visualization Graph** - Generates charts (4 nodes)
4. **Training Graph** - Model training (5 nodes)

### **Execution Flow**:
```
User Request → Chat Graph → ML/DS Graph → Viz Graph → Response
                         ↓
                   Training Graph (if training request)
```

---

## 🔧 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/models` | GET | List available models |
| `/chat` | POST | Forecast or MMM analysis |
| `/train` | POST | Train a model |
| `/artifacts/{model_id}` | GET | List trained artifacts |
| `/clear_cache` | POST | Clear cache |
| `/mmm/*` | Various | Direct MMM endpoints |

Full API docs: http://localhost:8080/docs

---

## 🎓 Training & Using Models

### **Train**:
```bash
export TRAIN_MODEL=meridian
export TRAIN_SERIES_ID=product_b_weekly
export TRAIN_FREQUENCY=W
python app/main.py
```

**Output**: `artifact_id = d545d338-5dae-4e0d-a326-6c6e99ee32b6`

### **Use Trained Model**:
```bash
curl -X POST http://localhost:8080/chat -d '{
  "series_id": "product_b_weekly",
  "model": "meridian",
  "params": {"artifact_id": "d545d338-5dae-4e0d-a326-6c6e99ee32b6"}
}'
```

---

## 📚 Documentation

- **`MD/TRAINING_GUIDE.md`** - Complete training guide
- **`MD/GRAPH_ARCHITECTURE_V2.md`** - Graph architecture details
- **`MD/SIMPLIFIED_STRUCTURE.md`** - Structure overview
- **`MD/MIDDLEWARE_GUIDE.md`** - Middleware usage
- **`MD/QUICK_START_V2.md`** - Quick reference

---

## 🧪 Testing

```bash
# Install dependencies
source .venv/bin/activate

# Run tests
pytest -v

# Test API
export APP_MODE=microservice
python app/main.py &
curl http://localhost:8080/health

# Test training
export APP_MODE=middleware
export TRAIN_MODEL=meridian
export TRAIN_SERIES_ID=product_b_weekly
export TRAIN_FREQUENCY=W
python app/main.py
```

---

## 🎯 Key Features

- **Graph-Based**: LangGraph orchestration with sub-graphs
- **Deterministic**: All values from math models (no LLM hallucination)
- **Flexible**: Train on demo data or custom CSV
- **Production-Ready**: Error handling, caching, logging, validation
- **Extensible**: Easy to add new models or graph nodes

---

## 📝 Environment Variables

### **Mode Selection**:
- `APP_MODE` - "microservice" or "middleware" (required)

### **Forecast**:
- `SERIES_ID`, `FORECAST_MODEL`, `FORECAST_HORIZON`, `FORECAST_FREQUENCY`

### **Training**:
- `TRAIN_MODEL`, `TRAIN_SERIES_ID`, `TRAIN_FREQUENCY`, `TRAIN_CONFIG_JSON`

### **MMM**:
- `MMM_CSV_PATH`, `MMM_MAPPING_JSON`

See `MD/TRAINING_GUIDE.md` for complete reference.

---

## 🚀 Quick Commands

```bash
# Start API server
export APP_MODE=microservice && python app/main.py

# Run forecast
export APP_MODE=middleware && export SERIES_ID=product_b_weekly && python app/main.py

# Train model
export APP_MODE=middleware && export TRAIN_MODEL=meridian && export TRAIN_SERIES_ID=product_b_weekly && export TRAIN_FREQUENCY=W && python app/main.py

# Or use helper
./run_middleware.sh forecast
```

---

**Built with**: LangGraph, FastAPI, Pydantic, Pandas, Plotly, Redis

**Version**: 2.0.0 (Graph Architecture)

**Status**: ✅ Production-Ready
