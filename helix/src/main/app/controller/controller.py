from __future__ import annotations

from typing import Dict, Optional

from fastapi import FastAPI
from pydantic import BaseModel, Field

from src.main.app.service.graph_service import run_graph
from src.main.app.graphs_orchestration.tools.base import ForecastResult
from src.main.app.utils.utils import get_logger

logger = get_logger("api")

app = FastAPI(title="Helix Forecasting PoC")


class ChatRequest(BaseModel):
    message: str
    series_id: Optional[str] = None
    horizon: Optional[int] = None
    frequency: Optional[str] = None
    model: Optional[str] = Field(default=None, description="baseline|meridian|robyn")


class ChatResponse(BaseModel):
    response: str
    forecast: Optional[ForecastResult] = None
    errors: list[str] = Field(default_factory=list)


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    logger.info("Received chat request: %s", req.message)
    state = run_graph(
        message=req.message,
        series_id=req.series_id,
        horizon=req.horizon,
        frequency=req.frequency,
        model=req.model,
    )
    return ChatResponse(response=state.response_text, forecast=state.tool_result, errors=state.errors)


def get_app() -> FastAPI:
    return app
