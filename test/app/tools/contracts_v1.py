"""Tool Contract V1 - Unified schemas for all forecast tools."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class ForecastRequestV1(BaseModel):
    """Unified forecast request."""
    message: str = Field(..., description="Original user message")
    series_id: str = Field(..., description="Time series identifier")
    horizon: int = Field(..., gt=0, description="Number of periods to forecast")
    frequency: Literal["D", "W", "M"] = Field(..., description="Frequency: Daily, Weekly, Monthly")
    model_id: Literal["baseline", "meridian", "robyn"] = Field(..., description="Model to use")
    params: Dict[str, Any] = Field(default_factory=dict, description="Model-specific parameters")
    thread_id: Optional[str] = Field(default=None, description="Conversation thread ID")


class ForecastPointV1(BaseModel):
    """Single forecast point."""
    ds: datetime = Field(..., description="Date/timestamp")
    yhat: float = Field(..., description="Point forecast")
    yhat_lower: Optional[float] = Field(default=None, description="Lower confidence bound")
    yhat_upper: Optional[float] = Field(default=None, description="Upper confidence bound")


class ProvenanceV1(BaseModel):
    """Provenance metadata for reproducibility."""
    run_id: str = Field(..., description="Unique run identifier (UUID)")
    created_at: datetime = Field(..., description="Timestamp of creation")
    data_hash: str = Field(..., description="Hash of input data")
    model_version: str = Field(..., description="Model version identifier")
    artifact_id: Optional[str] = Field(default=None, description="Artifact ID if model was loaded")
    params_used: Dict[str, Any] = Field(default_factory=dict, description="Parameters used")


class CacheInfoV1(BaseModel):
    """Cache hit information."""
    cache_hit: bool = Field(..., description="Whether cache was hit")
    cache_layer: Literal["none", "memory", "redis"] = Field(..., description="Which cache layer was hit")
    cache_key: str = Field(..., description="Cache key used")


class ForecastResultV1(BaseModel):
    """Unified forecast result with provenance."""
    points: List[ForecastPointV1] = Field(..., description="Forecast points")
    table: List[Dict[str, Any]] = Field(..., description="Table representation for convenience")
    provenance: ProvenanceV1 = Field(..., description="Provenance metadata")
    cache: CacheInfoV1 = Field(..., description="Cache information")


class VizResultV1(BaseModel):
    """Visualization result (Plotly spec)."""
    plotly_spec: Dict[str, Any] = Field(..., description="Plotly JSON specification")


class ChatResponseV1(BaseModel):
    """Complete chat response with forecast, viz, and summary."""
    summary: str = Field(..., description="Grounded narrative summary")
    forecast: ForecastResultV1 = Field(..., description="Forecast result")
    viz: VizResultV1 = Field(..., description="Visualization specification")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
