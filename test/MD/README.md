## Helix Forecasting PoC (LangGraph)

Production-shaped PoC showing how to expose deterministic forecasting models as LangGraph tools for the Helix chatbot. The LLM only routes/annotates; all forecast values come from tools.

### Features
- LangGraph workflow with normalize → route → execute tool → compose response → audit log.
- Deterministic forecasting tools: seasonal-naive baseline plus Meridian/Robyn adapters (structured for future real integrations).
- In-memory caching keyed by series, horizon, model, params.
- FastAPI `/chat` endpoint and `/health` probe.
- Demo dataset generator (daily and weekly series) and sample demo script.
- Unit tests for tool contracts, routing, and caching behavior.

### Install
```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Run the API
```bash
uvicorn app.main:app --reload --port 8000
# POST http://localhost:8000/chat with:
# {"message":"Forecast weekly sales for product_b_weekly next 12 weeks using baseline"}
```

### Demo Script
```bash
python scripts/run_demo.py
```

### Tests
```bash
pytest
```

### Extending Meridian/Robyn Adapters
- Replace `app/tools/meridian_adapter.py` and `app/tools/robyn_adapter.py` internals with real model calls.
- Keep the `ForecastRequest` → `ForecastResult` contract and metadata fields; caching will continue to work as-is.
- Add any extra model_params you need; they are hashed into the cache key automatically.

### Project Layout
- `app/main.py` FastAPI entrypoints.
- `app/graph.py` LangGraph builder + runner.
- `app/router.py` keyword-based routing and defaults.
- `app/tools/*.py` baseline + adapters with strict schemas.
- `app/data/demo_data.py` synthetic historical series loader.
- `app/cache.py` in-memory cache.
- `scripts/run_demo.py` local examples.
- `tests/` unit tests for tools and router.
