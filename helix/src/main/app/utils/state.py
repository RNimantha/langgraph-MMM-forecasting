from __future__ import annotations

from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, ConfigDict, Field

# Import both old and new result types
try:
    from src.main.app.graphs_orchestration.tools.base import ForecastResult
except ImportError:
    ForecastResult = None

try:
    from src.main.app.graphs_orchestration.tools.contracts_v1 import ForecastResultV1
except ImportError:
    ForecastResultV1 = None


class GraphState(BaseModel):
    user_message: str
    series_id: Optional[str] = None
    horizon: int = 0
    frequency: str = "W"
    model_choice: str = "baseline"
    tool_result: Optional[Any] = None  # Accept both ForecastResult and ForecastResultV1
    response_text: str = ""
    errors: List[str] = Field(default_factory=list)
    debug: Dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(arbitrary_types_allowed=True)
