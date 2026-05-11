# Quick Start Guide

## 🚀 Get Started in 5 Minutes

### 1. Install Dependencies

```bash
cd /path/to/Langgraph
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Start Redis (Optional but Recommended)

```bash
# Using Docker
docker-compose up -d redis

# Or install locally
# macOS: brew install redis && brew services start redis
# Ubuntu: sudo apt-get install redis-server
```

### 3. Start the API Server

```bash
python app/main.py
```

Server will start at `http://localhost:8000`

### 4. Test the API

```bash
# Health check
curl http://localhost:8000/health

# List available models
curl http://localhost:8000/models

# Baseline forecast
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

### 5. Response Structure

```json
{
  "summary": "Generated forecast for product_b_weekly using 1.0.0...",
  "forecast": {
    "points": [...],
    "table": [...],
    "provenance": {
      "run_id": "uuid",
      "data_hash": "...",
      "model_version": "1.0.0",
      ...
    },
    "cache": {
      "cache_hit": false,
      "cache_layer": "none",
      "cache_key": "..."
    }
  },
  "viz": {
    "plotly_spec": {
      "data": [...],
      "layout": {...}
    }
  },
  "metadata": {
    "model_used": "baseline",
    "latency_ms": 45.2,
    ...
  }
}
```

## 🎯 Try Different Models

### Meridian (MMM)

```bash
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Use Meridian to forecast conversions",
    "series_id": "product_b_weekly",
    "horizon": 8,
    "frequency": "W",
    "model": "meridian"
  }'
```

### Robyn (MMM)

```bash
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Use Robyn to forecast revenue",
    "series_id": "product_a_daily",
    "horizon": 30,
    "frequency": "D",
    "model": "robyn"
  }'
```

## 🔧 Train Models (Optional)

### Fit Meridian

```bash
python scripts/fit_meridian.py \
  --series_id product_b_weekly \
  --frequency W \
  --trend_factor 1.05 \
  --channel_uplift 0.02
```

### Fit Robyn

```bash
python scripts/fit_robyn.py \
  --series_id product_a_daily \
  --frequency D \
  --spend_multiplier 1.1 \
  --decay 0.02
```

## 🧪 Run Tests

```bash
# All tests
pytest -v

# Specific test file
pytest tests/test_api_v1.py -v

# With coverage
pytest --cov=app tests/
```

## 📊 Key Features

✅ **Deterministic Forecasting** - All numbers come from tools, not LLM  
✅ **Multi-Layer Caching** - L1 (memory) + L2 (Redis)  
✅ **Provenance Tracking** - Full reproducibility metadata  
✅ **Visualization** - Plotly charts included  
✅ **Grounded Synthesis** - LLM summaries validated against tool outputs  
✅ **Model Artifacts** - Train and persist models  
✅ **Graceful Degradation** - Works without optional dependencies  

## 🐛 Troubleshooting

**Redis not available?**  
→ System works without Redis (L1 cache only)

**Meridian/Robyn not installed?**  
→ System uses mock mode with clear messaging

**Tests failing?**  
→ Ensure virtual environment is activated and dependencies installed

## 📚 Next Steps

- Read [README_V1.md](README_V1.md) for full documentation
- Explore API at `http://localhost:8000/docs` (FastAPI auto-docs)
- Check `app/artifacts/` for trained model artifacts
- Review `tests/` for usage examples

---

**Happy Forecasting! 🎉**
