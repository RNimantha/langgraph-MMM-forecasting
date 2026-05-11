"""FastAPI controller v1 with ChatResponseV1."""
from __future__ import annotations

import time
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.main.app.service.graph_service_v1 import run_graph_v1
from src.main.app.graphs_orchestration.tools.contracts_v1 import ChatResponseV1, ForecastResultV1, VizResultV1
from src.main.app.utils.errors import AppError, OptionalDependencyMissing, ValidationError
from src.main.app.utils.utils import get_logger

logger = get_logger("api_v1")

app = FastAPI(
    title="Helix Forecasting PoC v1",
    description="Production-grade forecasting with LangGraph, Redis caching, and MMM integration",
    version="1.0.0",
)

# Include MMM router
from src.main.app.controller.api.routes_mmm import router as mmm_router
app.include_router(mmm_router)


class ChatRequestV1(BaseModel):
    """Chat request v1."""
    message: str = Field(..., description="User message")
    series_id: Optional[str] = Field(default=None, description="Time series identifier")
    horizon: Optional[int] = Field(default=None, description="Forecast horizon")
    frequency: Optional[str] = Field(default=None, description="Frequency: D, W, or M")
    model: Optional[str] = Field(default=None, description="Model: baseline, meridian, or robyn")
    thread_id: Optional[str] = Field(default=None, description="Thread ID for conversation persistence")
    params: Optional[Dict] = Field(default=None, description="Model-specific parameters")


@app.get("/health")
def health() -> Dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok", "version": "1.0.0"}


@app.get("/models")
def list_models() -> Dict[str, Any]:
    """List available models."""
    from src.main.app.service.model_registry import get_registry
    
    registry = get_registry()
    models = registry.list_models()
    
    return {"models": models}


@app.post("/chat", response_model=ChatResponseV1)
def chat(req: ChatRequestV1) -> ChatResponseV1:
    """Chat endpoint with forecast, viz, and synthesis.
    
    Args:
        req: ChatRequestV1
        
    Returns:
        ChatResponseV1 with forecast, viz, and grounded summary
        
    Raises:
        HTTPException: On validation or processing errors
    """
    logger.info(f"Chat request: {req.message[:50]}...")
    start_time = time.time()
    
    try:
        # Run graph
        state = run_graph_v1(
            message=req.message,
            series_id=req.series_id,
            horizon=req.horizon,
            frequency=req.frequency,
            model=req.model,
            thread_id=req.thread_id,
        )
        
        # Check for errors
        if state.errors:
            raise ValidationError("; ".join(state.errors))
        
        # Extract results
        if state.tool_result is None:
            # Fallback response
            return ChatResponseV1(
                summary=state.response_text,
                forecast=ForecastResultV1(
                    points=[],
                    table=[],
                    provenance={
                        "run_id": "none",
                        "created_at": "2024-01-01T00:00:00",
                        "data_hash": "",
                        "model_version": "",
                        "params_used": {},
                    },
                    cache={"cache_hit": False, "cache_layer": "none", "cache_key": ""},
                ),
                viz=VizResultV1(plotly_spec={}),
                metadata={"error": "No forecast generated"},
            )
        
        # Get viz from debug
        viz_data = state.debug.get("viz_result", {})
        viz_result = VizResultV1(plotly_spec=viz_data.get("plotly_spec", {}))
        
        # Calculate latency
        latency_ms = (time.time() - start_time) * 1000
        
        # Build response
        response = ChatResponseV1(
            summary=state.response_text,
            forecast=state.tool_result,
            viz=viz_result,
            metadata={
                "model_used": state.model_choice,
                "series_id": state.series_id,
                "horizon": state.horizon,
                "frequency": state.frequency,
                "latency_ms": round(latency_ms, 2),
                "thread_id": req.thread_id,
                "cache_hit": state.tool_result.cache.cache_hit,
                "cache_layer": state.tool_result.cache.cache_layer,
            }
        )
        
        logger.info(f"Chat response generated in {latency_ms:.0f}ms")
        return response
        
    except ValidationError as e:
        logger.error(f"Validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    
    except OptionalDependencyMissing as e:
        logger.error(f"Optional dependency missing: {e}")
        raise HTTPException(
            status_code=501,
            detail={
                "error": "Optional dependency not installed",
                "package": e.package_name,
                "install_command": e.install_command,
            }
        )
    
    except AppError as e:
        logger.error(f"Application error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    
    except Exception as e:
        logger.exception("Unexpected error")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@app.post("/clear_cache")
def clear_cache(pattern: Optional[str] = None) -> Dict[str, str]:
    """Clear forecast cache.
    
    Args:
        pattern: Optional pattern to match
        
    Returns:
        Status message
    """
    from src.main.app.service.forecast_service_v1 import get_forecast_service
    
    forecast_service = get_forecast_service()
    forecast_service.clear_cache(pattern=pattern)
    
    return {"status": "ok", "message": f"Cache cleared{' for pattern: ' + pattern if pattern else ''}"}


def get_app() -> FastAPI:
    """Get FastAPI app instance."""
    return app
