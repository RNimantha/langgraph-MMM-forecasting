"""Main FastAPI controller using new graph architecture."""
from __future__ import annotations

import time
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.main.app.graphs_orchestration.nodes.chat_graph import run_chat_graph
from src.main.app.utils.errors import AppError, OptionalDependencyMissing, ValidationError
from src.main.app.utils.utils import get_logger

logger = get_logger("api_main")

app = FastAPI(
    title="Helix Forecasting PoC - Graph Architecture",
    description="Production-grade forecasting with LangGraph orchestration, MMM, and visualization",
    version="2.0.0",
)

# Include MMM router
from src.main.app.controller.api.routes_mmm import router as mmm_router
app.include_router(mmm_router)


class ChatRequest(BaseModel):
    """Chat request."""
    message: str = Field(..., description="User message")
    series_id: Optional[str] = Field(default=None, description="Time series identifier")
    horizon: Optional[int] = Field(default=None, description="Forecast horizon")
    frequency: Optional[str] = Field(default=None, description="Frequency: D, W, or M")
    model: Optional[str] = Field(default=None, description="Model: baseline, meridian, or robyn")
    thread_id: Optional[str] = Field(default=None, description="Thread ID for conversation persistence")
    params: Optional[Dict] = Field(default=None, description="Model-specific parameters")


class ChatResponse(BaseModel):
    """Chat response."""
    summary: str
    ml_result: Optional[Dict[str, Any]] = None
    viz_result: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any]


class TrainRequest(BaseModel):
    """Training request."""
    model: str = Field(..., description="Model to train: meridian or robyn")
    series_id: Optional[str] = Field(default=None, description="Series ID (for demo data)")
    frequency: str = Field(..., description="Frequency: D, W, or M")
    csv_path: Optional[str] = Field(default=None, description="Path to CSV (for custom data)")
    mapping: Optional[Dict] = Field(default=None, description="Column mapping (for custom data)")
    config: Optional[Dict] = Field(default=None, description="Training configuration")
    use_demo_data: bool = Field(default=True, description="Use demo data (True) or custom CSV (False)")


class TrainResponse(BaseModel):
    """Training response."""
    artifact_id: str
    model_id: str
    status: str
    metadata: Dict[str, Any]


@app.get("/health")
def health() -> Dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok", "version": "2.0.0", "architecture": "graph-based"}


@app.get("/models")
def list_models() -> Dict[str, Any]:
    """List available models."""
    return {
        "models": [
            {"id": "baseline", "type": "forecast", "description": "Seasonal naive baseline"},
            {"id": "meridian", "type": "forecast", "description": "Google Meridian (forecast mode)"},
            {"id": "robyn", "type": "forecast", "description": "Meta Robyn (forecast mode)"},
            {"id": "mmm", "type": "analysis", "description": "Marketing Mix Modeling analysis"}
        ]
    }


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    """Chat endpoint with graph orchestration.
    
    This endpoint uses the new graph architecture:
    - Main chat graph orchestrates the flow
    - ML/DS graph executes MMM models
    - Visualization graph generates charts
    
    Args:
        req: ChatRequest
        
    Returns:
        ChatResponse with results
        
    Raises:
        HTTPException: On validation or processing errors
    """
    logger.info(f"Chat request: {req.message[:50]}...")
    start_time = time.time()
    
    try:
        # Run chat graph
        state = run_chat_graph(
            message=req.message,
            series_id=req.series_id,
            horizon=req.horizon,
            frequency=req.frequency,
            model=req.model
        )
        
        # Check for errors
        if state.errors:
            raise ValidationError("; ".join(state.errors))
        
        # Calculate latency
        latency_ms = (time.time() - start_time) * 1000
        
        # Build response
        response = ChatResponse(
            summary=state.response_text or "Request processed successfully.",
            ml_result=state.ml_result,
            viz_result=state.viz_result,
            metadata={
                "model_used": state.model_choice,
                "series_id": state.series_id,
                "horizon": state.horizon,
                "frequency": state.frequency,
                "latency_ms": round(latency_ms, 2),
                "route": state.debug.get("route"),
                "graph_architecture": "v2.0",
                "sub_graphs_used": {
                    "ml_ds_graph": state.debug.get("ml_ds_graph_complete") == "true",
                    "viz_graph": state.debug.get("viz_graph_complete") == "true"
                }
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


@app.post("/train", response_model=TrainResponse)
def train_model(req: TrainRequest) -> TrainResponse:
    """Train a model and save artifact.
    
    This endpoint trains a model (Meridian or Robyn) and returns an artifact ID
    that can be used for subsequent predictions.
    
    Args:
        req: TrainRequest with model config
        
    Returns:
        TrainResponse with artifact_id
        
    Raises:
        HTTPException: On validation or training errors
        
    Example:
        POST /train
        {
            "model": "meridian",
            "series_id": "product_b_weekly",
            "frequency": "W",
            "use_demo_data": true,
            "config": {
                "trend_factor": 1.05,
                "channel_uplift": 0.02
            }
        }
    """
    logger.info(f"Training request: model={req.model}, series_id={req.series_id}")
    start_time = time.time()
    
    try:
        # Run training graph
        from src.main.app.graphs_orchestration.nodes.training_graph import run_training_graph
        
        state = run_training_graph(
            model_id=req.model,
            series_id=req.series_id,
            frequency=req.frequency,
            csv_path=req.csv_path,
            mapping=req.mapping,
            training_config=req.config or {},
            use_demo_data=req.use_demo_data
        )
        
        # Check for errors
        if state.errors:
            raise ValidationError("; ".join(state.errors))
        
        if not state.artifact_id:
            raise ValidationError("Training completed but no artifact_id generated")
        
        # Calculate latency
        latency_ms = (time.time() - start_time) * 1000
        
        # Build response
        response = TrainResponse(
            artifact_id=state.artifact_id,
            model_id=state.model_id,
            status="success",
            metadata={
                **state.model_metadata,
                "latency_ms": round(latency_ms, 2),
                "graph_architecture": "v2.0"
            }
        )
        
        logger.info(f"Training complete in {latency_ms:.0f}ms: {state.artifact_id}")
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
        logger.exception("Unexpected training error")
        raise HTTPException(status_code=500, detail=f"Training failed: {str(e)}")


@app.get("/artifacts/{model_id}")
def list_artifacts(model_id: str) -> Dict[str, Any]:
    """List all trained artifacts for a model.
    
    Args:
        model_id: Model identifier (meridian or robyn)
        
    Returns:
        List of artifacts
    """
    from pathlib import Path
    
    artifacts_dir = Path("app/artifacts") / model_id
    
    if not artifacts_dir.exists():
        return {"model_id": model_id, "artifacts": []}
    
    artifacts = []
    for artifact_dir in artifacts_dir.iterdir():
        if artifact_dir.is_dir():
            meta_file = artifact_dir / "meta.json"
            if meta_file.exists():
                import json
                with open(meta_file) as f:
                    meta = json.load(f)
                artifacts.append({
                    "artifact_id": artifact_dir.name,
                    "metadata": meta
                })
    
    return {
        "model_id": model_id,
        "count": len(artifacts),
        "artifacts": artifacts
    }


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
