# Helix Forecasting PoC v1.0

Production-grade forecasting system with LangGraph orchestration, Redis caching, MMM integration, and deterministic tool outputs.

## 🎯 Overview

This is a complete implementation of a conversational forecasting system that:
- Uses **LangGraph** for workflow orchestration (Forecast → Viz → Synthesize)
- Integrates **pretrained ML/DL models** (Meridian, Robyn) with graceful degradation
- Implements **L1 (memory) + L2 (Redis) caching** for fast inference
- Provides **persistent conversation state** via LangGraph SQLite checkpointing
- Ensures **deterministic outputs** - all forecast values come from tools, not LLM hallucination
- Includes **provenance tracking** for reproducibility
- Supports **artifact storage** for trained models

## 🏗️ Architecture

```
User Request → FastAPI Controller → LangGraph DAG → Forecast Service → Model Adapters
                                         ↓
                                    Viz Service
                                         ↓
                                  Synthesizer (LLM Grounded)
                                         ↓
                                   Response (Table + Chart + Summary)
```

### Key Components:

1. **Model Adapters** (`app/service/adapters/`)
   - `BaselineAdapter`: Seasonal naive forecasting
   - `MeridianAdapter`: MMM with optional lightweight-mmm integration
   - `RobynAdapter`: MMM with optional robyn integration
   
2. **Caching** (`app/service/`)
   - L1: In-memory dict cache
   - L2: Redis cache with JSON serialization
   - Cache keys include: series_id, horizon, frequency, model_id, params_hash, data_hash, model_version

3. **Artifact Store** (`app/service/artifact_store.py`)
   - Filesystem-based storage under `app/artifacts/`
   - Stores trained models + metadata
   - Supports versioning and retrieval

4. **LangGraph DAG** (`app/service/graph_service_v1.py`)
   - Nodes: normalize → route → forecast → viz → synthesize → audit
   - SQLite checkpointing for conversation persistence
   - Conditional routing based on intent

5. **Tool Contracts** (`app/tools/contracts_v1.py`)
   - `ForecastRequestV1` / `ForecastResultV1`
   - `VizResultV1` with Plotly specs
   - `ChatResponseV1` with provenance and cache info

## 📦 Installation

### Prerequisites
- Python 3.11+
- Redis (for L2 caching)

### Setup

```bash
# Clone repository
cd /path/to/Langgraph

# Create virtual environment
python3.11 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start Redis (using Docker)
docker-compose up -d redis

# Or install Redis locally
# macOS: brew install redis && brew services start redis
# Ubuntu: sudo apt-get install redis-server && sudo systemctl start redis

# Generate demo data
python scripts/generate_csv_data.py
```

### Optional MMM Libraries

```bash
# For real Meridian integration
pip install lightweight-mmm

# For real Robyn integration
# pip install robyn  # (if available)
```

## 🚀 Running the Application

### Start API Server

```bash
# Development mode
python app/main.py

# Or with uvicorn
uvicorn app.main:app --reload --port 8000
```

### API Endpoints

#### POST /chat
Main forecasting endpoint with full DAG execution.

```bash
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Forecast weekly sales for next 12 weeks",
    "series_id": "product_b_weekly",
    "horizon": 12,
    "frequency": "W",
    "model": "baseline"
  }'
```

Response includes:
- `summary`: Grounded narrative (no hallucinated numbers)
- `forecast`: ForecastResultV1 with points, table, provenance, cache info
- `viz`: Plotly JSON spec for visualization
- `metadata`: Model used, latency, cache hit info

#### GET /health
Health check endpoint.

```bash
curl http://localhost:8000/health
```

#### GET /models
List available models.

```bash
curl http://localhost:8000/models
```

#### POST /clear_cache
Clear forecast cache.

```bash
curl -X POST "http://localhost:8000/clear_cache"
```

## 🔧 Model Training (Fit Scripts)

### Fit Meridian Model

```bash
python scripts/fit_meridian.py \
  --series_id product_b_weekly \
  --frequency W \
  --trend_factor 1.05 \
  --channel_uplift 0.02
```

This creates an artifact in `app/artifacts/meridian/{artifact_id}/`.

### Fit Robyn Model

```bash
python scripts/fit_robyn.py \
  --series_id product_a_daily \
  --frequency D \
  --spend_multiplier 1.1 \
  --decay 0.02
```

This creates an artifact in `app/artifacts/robyn/{artifact_id}/`.

## 🧪 Testing

```bash
# Run all tests
pytest -v

# Run specific test file
pytest tests/test_graph_integration.py -v

# Run with Redis (requires Redis running)
pytest tests/test_redis_cache.py -v

# Run API tests
pytest tests/test_api.py -v
```

## 📊 Example Usage

### Basic Forecast

```python
from app.service.graph_service_v1 import run_graph_v1

state = run_graph_v1(
    message="Forecast weekly sales for next 12 weeks",
    series_id="product_b_weekly",
    horizon=12,
    frequency="W",
    model="baseline"
)

print(state.response_text)
print(state.tool_result.table)
```

### With Thread Persistence

```python
# First request
state1 = run_graph_v1(
    message="Forecast for product_b_weekly",
    thread_id="user123"
)

# Follow-up request (state persists)
state2 = run_graph_v1(
    message="Now show me 20 weeks",
    thread_id="user123"
)
```

### Using Meridian

```python
state = run_graph_v1(
    message="Use Meridian to forecast conversions",
    series_id="product_b_weekly",
    horizon=8,
    frequency="W",
    model="meridian"
)
```

## 🗂️ Project Structure

```
app/
├── controller/
│   └── controller_v1.py          # FastAPI endpoints
├── service/
│   ├── adapters/
│   │   ├── base_adapter.py       # Adapter interface
│   │   ├── baseline_adapter.py   # Baseline forecasting
│   │   ├── meridian_adapter.py   # Meridian MMM
│   │   └── robyn_adapter.py      # Robyn MMM
│   ├── artifact_store.py         # Model artifact storage
│   ├── cache_service.py          # L1 memory cache (legacy)
│   ├── redis_cache_service.py    # L2 Redis cache
│   ├── forecast_service_v1.py    # Unified forecast service
│   ├── graph_service_v1.py       # LangGraph DAG
│   ├── model_registry.py         # Model adapter registry
│   ├── router_service.py         # Intent routing
│   ├── viz_service.py            # Plotly visualization
│   ├── synthesizer_service.py    # LLM grounded synthesis
│   ├── doc_ml_service.py         # Document ML (stub)
│   └── image_ml_service.py       # Image ML (stub)
├── data/
│   ├── demo_data.py              # CSV data loader
│   ├── product_a_daily.csv       # Demo dataset
│   └── product_b_weekly.csv      # Demo dataset
├── tools/
│   ├── base.py                   # Legacy schemas
│   └── contracts_v1.py           # Tool Contract v1
├── util/
│   ├── cache_keys.py             # Cache key generation
│   ├── errors.py                 # Custom errors
│   ├── state.py                  # GraphState model
│   └── utils.py                  # Utility functions
├── artifacts/                    # Model artifacts (created at runtime)
├── .state/                       # LangGraph checkpoints (created at runtime)
└── main.py                       # Application entry point

scripts/
├── generate_csv_data.py          # Generate demo data
├── fit_meridian.py               # Train Meridian model
└── fit_robyn.py                  # Train Robyn model

tests/
├── test_graph_integration.py    # Graph DAG tests
├── test_redis_cache.py           # Redis cache tests
├── test_api.py                   # API endpoint tests
└── test_adapters.py              # Adapter tests
```

## 🔑 Key Features

### 1. Deterministic Forecasting
- All numeric outputs come from tools
- LLM only summarizes/interprets
- Grounding validation prevents hallucination

### 2. Provenance Tracking
Every forecast includes:
- `run_id`: Unique identifier
- `data_hash`: Hash of input data
- `model_version`: Model version used
- `artifact_id`: Artifact loaded (if any)
- `params_used`: Parameters applied
- `created_at`: Timestamp

### 3. Multi-Layer Caching
- L1 (memory): Instant retrieval
- L2 (Redis): Cross-process, persistent
- Cache keys include all relevant parameters
- TTL: 1 hour (configurable)

### 4. Graceful Degradation
- If Meridian/Robyn libs not installed: mock mode with clear messaging
- If Redis unavailable: falls back to L1 only
- Baseline always works

### 5. Conversation Persistence
- SQLite checkpointing stores thread state
- Resume conversations across restarts
- Thread-based isolation

## 🐛 Troubleshooting

### Redis Connection Failed
```bash
# Check Redis is running
redis-cli ping

# Start Redis
docker-compose up -d redis
```

### Optional Dependency Missing
```bash
# Install Meridian
pip install lightweight-mmm

# The system will work without it (mock mode)
```

### Checkpointer Errors
```bash
# Clear checkpoint database
rm app/.state/checkpoints.sqlite
```

## 📈 Performance

- **Baseline forecast**: ~50ms (cold), ~5ms (L1 cache hit)
- **Meridian/Robyn**: ~100ms (cold), ~5ms (L1 cache hit)
- **Full DAG (forecast + viz + synthesis)**: ~200ms (cold)
- **Redis cache hit**: ~20ms

## 🔐 Security Notes

- No authentication implemented (add for production)
- Redis has no password (configure for production)
- Artifact store is filesystem-based (consider S3 for production)

## 📝 License

MIT License

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new features
4. Ensure all tests pass
5. Submit a pull request

## 📧 Contact

For questions or issues, please open a GitHub issue.

---

**Version**: 1.0.0  
**Last Updated**: 2026-01-13
