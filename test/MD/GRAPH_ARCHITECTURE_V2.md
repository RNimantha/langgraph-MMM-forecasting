# Graph Architecture v2.0 - Refactored Structure

## Overview

The codebase has been refactored to implement a proper **graph-based architecture** with clear separation of concerns. The LLM routes requests while deterministic graphs handle execution.

---

## 🏗️ Folder Structure

```
app/
├── controller/              # FastAPI controllers
│   ├── controller_v1.py    # Legacy controller (deprecated)
│   └── controller_main.py  # New main controller (v2.0)
│
├── graphs/                  # ⭐ NEW: LangGraph implementations
│   ├── __init__.py
│   ├── state_models.py     # State models for all graphs
│   ├── chat_graph.py       # Main chat orchestration graph
│   ├── ml_ds_graph.py      # ML/DS graph for MMM execution
│   └── viz_graph.py        # Visualization graph
│
├── ml_model/                # ⭐ MOVED: ML models (MMM)
│   ├── __init__.py
│   ├── data_reader.py      # CSV data loading
│   ├── dataset_store.py    # Dataset registry
│   ├── meridian_runner.py  # Meridian MMM execution
│   ├── output_parser.py    # Result parsing
│   ├── viz_builder.py      # MMM visualization
│   └── artifacts/          # Model artifacts storage
│
├── service/                 # Business logic services
│   ├── adapters/           # Model adapters (baseline, meridian, robyn)
│   ├── forecast_service_v1.py
│   ├── router_service.py   # Updated: MMM route detection
│   ├── synthesizer_service.py
│   ├── viz_service.py
│   └── ...
│
├── tools/                   # Tool contracts
│   ├── base.py
│   └── contracts_v1.py
│
├── schema/                  # Pydantic schemas
│   └── mmm.py
│
├── util/                    # Utilities
│   ├── state.py            # Legacy state (for compatibility)
│   ├── errors.py
│   └── utils.py
│
├── data/                    # Data files
│   ├── geo_all_channels.csv
│   └── ...
│
└── api/                     # Additional API routes
    └── routes_mmm.py

main.py                      # Entry point (middleware & microservice)
```

---

## 🎯 Graph Architecture

### **Architecture Diagram**

```
┌─────────────────────────────────────────────────────────────┐
│                    USER REQUEST                              │
│          "Analyze marketing channel ROI"                     │
└────────────────────────┬────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────────┐
│                  MAIN CHAT GRAPH                             │
│  (app/graphs/chat_graph.py)                                 │
│                                                              │
│  normalize_input → route_intent → decide_route              │
│                                      │                       │
│                    ┌─────────────────┼─────────────────┐    │
│                    ↓                 ↓                 ↓    │
│            run_forecast    trigger_ml_ds_graph  fallback    │
│                    │                 │                 │    │
└────────────────────┼─────────────────┼─────────────────┼────┘
                     ↓                 ↓                 ↓
         ┌───────────────────┐ ┌──────────────────┐
         │  FORECAST SERVICE │ │  ML/DS GRAPH     │
         │  (Existing)       │ │  (NEW SUB-GRAPH) │
         └─────────┬─────────┘ └────────┬─────────┘
                   │                    │
                   │  ┌─────────────────┴────────────────┐
                   │  │  app/graphs/ml_ds_graph.py      │
                   │  │                                  │
                   │  │  load_mmm_data                  │
                   │  │       ↓                         │
                   │  │  execute_mmm_model (Meridian)   │
                   │  │       ↓                         │
                   │  │  compute_roi_metrics            │
                   │  │       ↓                         │
                   │  │  validate_results               │
                   │  │       ↓                         │
                   │  │  format_ml_output               │
                   │  └─────────┬────────────────────────┘
                   │            │
                   └────────────┴────────────────────────┐
                                ↓                        │
                   ┌────────────────────────────────┐    │
                   │  VISUALIZATION GRAPH           │    │
                   │  (NEW SUB-GRAPH)               │    │
                   │  app/graphs/viz_graph.py       │    │
                   │                                │    │
                   │  prepare_viz_data             │    │
                   │       ↓                        │    │
                   │  generate_plotly_spec          │    │
                   │       ↓                        │    │
                   │  prepare_chart_data            │    │
                   │       ↓                        │    │
                   │  validate_viz_output           │    │
                   └────────────┬───────────────────┘    │
                                ↓                        │
                   ┌────────────────────────────────┐    │
                   │  BACK TO MAIN CHAT GRAPH       │◄───┘
                   │                                │
                   │  synthesize_answer             │
                   │       ↓                        │
                   │  audit_log                     │
                   │       ↓                        │
                   │  RETURN RESPONSE               │
                   └────────────────────────────────┘
```

---

## 🔄 Execution Flows

### **Flow 1: Forecast Request**

```
User: "Forecast next 12 weeks"
  ↓
Chat Graph: normalize → route → decide_route
  ↓
Run Forecast Service (baseline model)
  ↓
Visualization Graph: generate Plotly chart
  ↓
Synthesize: Create grounded summary
  ↓
Return: { summary, forecast, viz, metadata }
```

### **Flow 2: MMM Request (NEW!)**

```
User: "Analyze marketing channel ROI"
  ↓
Chat Graph: normalize → route → decide_route
  ↓ (detects MMM keywords)
Trigger ML/DS Graph:
  ├─ load_mmm_data (CSV)
  ├─ execute_mmm_model (Meridian)
  ├─ compute_roi_metrics
  ├─ validate_results
  └─ format_ml_output
  ↓
Visualization Graph: generate MMM chart
  ↓
Synthesize: Create MMM summary
  ↓
Return: { summary, mmm_results, viz, metadata }
```

---

## 📊 State Management

### **State Models** (`app/graphs/state_models.py`)

#### **ChatGraphState** - Main orchestration
```python
class ChatGraphState:
    user_message: str
    series_id: Optional[str]
    horizon: int
    frequency: str
    model_choice: str
    ml_result: Optional[Dict]      # From ML/DS or Forecast
    viz_result: Optional[Dict]     # From Viz Graph
    response_text: str
    errors: List[str]
    debug: Dict[str, Any]
```

#### **MLGraphState** - ML/DS graph
```python
class MLGraphState:
    csv_path: Optional[str]
    mapping: Optional[Dict]
    model_config: Dict
    prepared_data: Optional[Any]
    mmm_output: Optional[Dict]
    contributions: Optional[Dict]
    roi_metrics: Optional[Dict]
    errors: List[str]
    debug: Dict[str, Any]
```

#### **VizGraphState** - Visualization graph
```python
class VizGraphState:
    data_type: str              # "forecast" or "mmm"
    forecast_data: Optional[Dict]
    mmm_data: Optional[Dict]
    plotly_spec: Optional[Dict]
    chart_data: Optional[Dict]
    errors: List[str]
    debug: Dict[str, Any]
```

---

## 🚀 Running the Application

### **Microservice Mode** (HTTP API)

```bash
export APP_NAME=microservice
python main.py

# Server starts at http://localhost:8080
# Access API docs at http://localhost:8080/docs
```

**Example Request:**
```bash
curl -X POST "http://localhost:8080/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Analyze marketing channel ROI",
    "series_id": "geo_channels"
  }'
```

### **Middleware Mode** (Batch Processing)

```bash
export APP_NAME=middleware
export SERIES_ID=product_b_weekly
python main.py

# Or use the helper script:
./run_middleware.sh forecast
```

---

## 🎨 Key Features

### ✅ **Separation of Concerns**
- **Chat Graph**: Orchestration only
- **ML/DS Graph**: Model execution
- **Viz Graph**: Visualization generation

### ✅ **Sub-Graph Architecture**
- Main graph invokes sub-graphs
- Each graph has its own state
- Clean interfaces between graphs

### ✅ **Deterministic Execution**
- All numbers from mathematical models
- No LLM hallucination
- Reproducible results

### ✅ **MMM Integration**
- Separate ML/DS graph for MMM
- Keyword-based route detection
- Full Meridian support

### ✅ **Flexible Visualization**
- Separate viz graph
- Works for both forecast and MMM
- Plotly-based charts

---

## 📝 Migration Notes

### **Breaking Changes**
- Controller endpoint: Use `controller_main.py` instead of `controller_v1.py`
- Import paths: `MM_model` → `app.ml_model`
- Response format: Uses new graph states

### **Backward Compatibility**
- Legacy `controller_v1.py` still available
- Existing middleware scripts updated
- MMM API routes unchanged (`/mmm/*`)

---

## 🧪 Testing

### **Test Forecast**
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

### **Test MMM**
```bash
curl -X POST "http://localhost:8080/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Run MMM analysis on marketing channels"
  }'
```

---

## 🔧 Development

### **Adding New Graph Nodes**

1. Add node function in appropriate graph file
2. Update graph builder to include new node
3. Update state model if needed
4. Add edges to connect node

**Example:**
```python
def new_node(state: MLGraphState) -> MLGraphState:
    # Node logic here
    return state.model_copy(update={"field": value})

# In build_ml_ds_graph():
workflow.add_node("new_node", new_node)
workflow.add_edge("previous_node", "new_node")
```

### **Adding New Sub-Graph**

1. Create new graph file in `app/graphs/`
2. Define state model in `state_models.py`
3. Create graph builder function
4. Invoke from main chat graph

---

## 📚 Documentation Files

- `GRAPH_ARCHITECTURE_V2.md` - This file
- `MIDDLEWARE_GUIDE.md` - Middleware mode usage
- `README.md` - General project overview

---

## 🎯 Summary

The v2.0 architecture provides:
- ✅ Clean separation: Chat → ML/DS → Viz
- ✅ Proper graph orchestration
- ✅ Maintainable codebase
- ✅ Extensible design
- ✅ Production-ready structure

**The ML/DS graph you requested is now fully implemented!** 🎉
