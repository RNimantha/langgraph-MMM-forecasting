# Helix Forecasting PoC - Enterprise Structure

Production-grade forecasting and Marketing Mix Modeling with LangGraph orchestration.

---

## ✨ Features

✅ **Multi-Graph Architecture**: Chat, ML/DS, Visualization, and Training graphs  
✅ **Model Training**: Train Meridian/Robyn models via API or batch  
✅ **Deterministic Forecasting**: All numbers from mathematical models  
✅ **Marketing Mix Modeling**: Analyze channel attribution and ROI  
✅ **Two Execution Modes**: Microservice (API) or Middleware (batch)  
✅ **Visualization**: Automatic Plotly chart generation  
✅ **Enterprise Structure**: Organized by concern (auth, dao, service, etc.)  

---

## 🚀 Quick Start

### **1. Install Dependencies**

```bash
cd helix
python3 -m venv .venv
source .venv/bin/activate
pip3 install -r requirements.txt
```

### **2. Run the Application**

```bash
# Start API server
./run.sh

# Or with specific environment
APP_ENV=dev APP_MODE=microservice ./run.sh
```

Server starts at http://localhost:8080

### **3. Test the API**

```bash
# Health check
curl http://localhost:8080/health

# Forecast request
curl -X POST "http://localhost:8080/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Forecast next 12 weeks",
    "series_id": "product_b_weekly",
    "horizon": 12,
    "model": "baseline"
  }'

# Train a model
curl -X POST "http://localhost:8080/train" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "meridian",
    "series_id": "product_b_weekly",
    "frequency": "W",
    "use_demo_data": true
  }'
```

---

## 📁 Project Structure

```
helix/
├── src/main/app/              # Main application
│   ├── auth/                  # Authentication (placeholder)
│   ├── config/                # Configuration management
│   │   └── settings.py       # Pydantic settings
│   ├── controller/            # REST API controllers
│   │   ├── controller_main.py # Main API endpoints
│   │   └── api/              # Additional routes (MMM, etc.)
│   ├── dao/                   # Data Access Objects
│   │   ├── data_loader.py    # Data loading utilities
│   │   └── data/             # Data files and loaders
│   ├── models/                # Domain models & ML models
│   │   ├── ml_model/         # MMM models (Meridian/Robyn)
│   │   └── schema/           # Pydantic schemas
│   ├── service/               # Business logic services
│   │   ├── adapters/         # Model adapters (baseline, meridian, robyn)
│   │   ├── forecast_service_v1.py
│   │   ├── router_service.py
│   │   └── ...
│   ├── langgraph/             # LangGraph orchestration
│   │   ├── nodes/            # Graph implementations
│   │   │   ├── chat_graph.py       # Main orchestration
│   │   │   ├── ml_ds_graph.py      # ML/DS execution (MMM)
│   │   │   ├── viz_graph.py        # Visualization
│   │   │   ├── training_graph.py   # Model training
│   │   │   └── state_models.py     # State definitions
│   │   └── tools/            # Tool contracts
│   │       ├── base.py
│   │       └── contracts_v1.py
│   ├── utils/                 # Shared utilities
│   │   ├── utils.py
│   │   ├── errors.py
│   │   └── cache_keys.py
│   └── main.py               # Application entrypoint
│
├── src/main/resources/        # Configuration files
│   ├── dev/config.json       # Development config
│   ├── qa/config.json        # QA config
│   └── prod/config.json      # Production config
│
├── requirements.txt           # Python dependencies
├── run.sh                     # Startup script
├── CLAUDE.md                  # Development guidelines
└── README.md                  # This documentation
```

---

## 🎯 Graph Architecture

### **Four Graphs**:

1. **Chat Graph** (`langgraph/nodes/chat_graph.py`)
   - Main orchestration
   - Routes to forecast or ML/DS
   - Invokes visualization

2. **ML/DS Graph** (`langgraph/nodes/ml_ds_graph.py`)
   - Executes MMM models (Meridian/Robyn)
   - 5 nodes: load → execute → compute → validate → format

3. **Visualization Graph** (`langgraph/nodes/viz_graph.py`)
   - Generates Plotly charts
   - 4 nodes: prepare → generate → chart_data → validate

4. **Training Graph** (`langgraph/nodes/training_graph.py`)
   - Model training orchestration
   - 5 nodes: validate → load → train → save → validate

### **Execution Flow**:
```
User Request → Chat Graph 
              ↓
        [Route Decision]
              ↓
    ┌─────────┴──────────┐
    ↓                    ↓
Forecast            ML/DS Graph
Service             (MMM execution)
    ↓                    ↓
    └─────────┬──────────┘
              ↓
      Viz Graph (Charts)
              ↓
      Synthesize → Response
```

---

## 🔧 Execution Modes

### **Microservice Mode** (API Server)
```bash
APP_MODE=microservice ./run.sh
```
- Starts FastAPI server
- Listens for HTTP requests
- Continuous operation

### **Middleware Mode** (Batch Processing)
```bash
APP_MODE=middleware SERIES_ID=product_b_weekly ./run.sh
```
- Runs pipelines once
- Saves results to JSON
- Exits after completion

---

## 📊 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/models` | GET | List available models |
| `/chat` | POST | Forecast or MMM analysis |
| `/train` | POST | Train a model |
| `/artifacts/{model_id}` | GET | List trained artifacts |
| `/clear_cache` | POST | Clear cache |
| `/mmm/*` | Various | Direct MMM endpoints |

Full API docs: http://localhost:8080/docs (when server running)

---

## 🎓 Training Models

### **Via API**:
```bash
curl -X POST "http://localhost:8080/train" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "meridian",
    "series_id": "product_b_weekly",
    "frequency": "W",
    "use_demo_data": true,
    "config": {"trend_factor": 1.05}
  }'
```

### **Via Middleware**:
```bash
APP_MODE=middleware \
TRAIN_MODEL=meridian \
TRAIN_SERIES_ID=product_b_weekly \
TRAIN_FREQUENCY=W \
./run.sh
```

**Output**: `artifact_id` for use in predictions

---

## 🧪 Testing

```bash
# Run tests (if available)
pytest -v

# Test API server
./run.sh &
sleep 3
curl http://localhost:8080/health
```

---

## 📚 Documentation

- **CLAUDE.md** - Development guidelines
- **README.md** - This file
- See original project `/MD` folder for additional docs

---

## 🛠️ Development Workflow

1. **Activate environment**: `source .venv/bin/activate`
2. **Make changes** to code
3. **Update imports** if moving files: `python update_imports.py`
4. **Test**: `./run.sh`
5. **Check logs** for errors

---

## 📝 Environment Variables

### **Core**:
- `APP_MODE` - "microservice" or "middleware"
- `APP_ENV` - "dev", "qa", or "prod"
- `HOST` - Server host (default: 0.0.0.0)
- `PORT` - Server port (default: 8080)

### **Forecast**:
- `SERIES_ID` - Time series to forecast
- `FORECAST_MODEL` - baseline/meridian/robyn
- `FORECAST_HORIZON` - Number of periods

### **Training**:
- `TRAIN_MODEL` - Model to train
- `TRAIN_SERIES_ID` - Series for training
- `TRAIN_FREQUENCY` - D/W/M

### **MMM**:
- `MMM_CSV_PATH` - Path to marketing data
- `MMM_MAPPING_JSON` - Column mapping

---

## 🎯 Key Design Decisions

1. **Enterprise Structure**: Follows Java/Spring Boot patterns
2. **LangGraph Orchestration**: All workflows are graphs
3. **Deterministic**: No LLM hallucination in numbers
4. **Modular**: Easy to extend with new models/graphs
5. **Configurable**: Environment-based configuration

---

## 🚀 Quick Commands

```bash
# Start development server
APP_ENV=dev ./run.sh

# Run forecast in middleware
APP_MODE=middleware SERIES_ID=product_b_weekly ./run.sh

# Train model
APP_MODE=middleware TRAIN_MODEL=meridian TRAIN_SERIES_ID=product_b_weekly TRAIN_FREQUENCY=W ./run.sh

# Check structure
tree -L 4 src/main/app/
```

---

**Built with**: LangGraph, FastAPI, Pydantic, Pandas, Plotly, Redis

**Version**: 2.0.0  
**Architecture**: Multi-Graph Enterprise Structure  
**Status**: ✅ Production-Ready
