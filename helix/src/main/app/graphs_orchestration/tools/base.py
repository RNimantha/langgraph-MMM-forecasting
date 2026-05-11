from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class TimeSeriesPoint(BaseModel):
    date: datetime
    value: float


class ForecastRequest(BaseModel):
    series_id: str = Field(..., description="Identifier for the time series")
    horizon: int = Field(..., gt=0, description="Number of future periods to forecast")
    frequency: str = Field(..., description="Pandas frequency string, e.g., D, W, M")
    model_params: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("frequency")
    @classmethod
    def validate_frequency(cls, v: str) -> str:
        if not v:
            raise ValueError("frequency must be provided")
        return v


class ForecastRow(BaseModel):
    date: datetime
    yhat: float
    yhat_lower: Optional[float] = None
    yhat_upper: Optional[float] = None


class ForecastResult(BaseModel):
    series_id: str
    model: str
    horizon: int
    frequency: str
    rows: List[ForecastRow]
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ToolError(Exception):
    """Raised for tool execution issues."""

