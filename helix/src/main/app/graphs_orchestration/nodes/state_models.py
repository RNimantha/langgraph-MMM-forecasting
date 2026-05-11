"""State models for all graphs - centralized state management."""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


# ============================================================================
# Main Chat Graph State
# ============================================================================

class ChatGraphState(BaseModel):
    """State for main chat orchestration graph."""
    user_message: str
    series_id: Optional[str] = None
    horizon: int = 0
    frequency: str = "W"
    model_choice: str = "baseline"
    
    # Results from sub-graphs
    ml_result: Optional[Dict[str, Any]] = None
    viz_result: Optional[Dict[str, Any]] = None
    
    # Final output
    response_text: str = ""
    errors: List[str] = Field(default_factory=list)
    debug: Dict[str, Any] = Field(default_factory=dict)
    
    model_config = ConfigDict(arbitrary_types_allowed=True)


# ============================================================================
# ML/DS Graph State (for MMM execution)
# ============================================================================

class MLGraphState(BaseModel):
    """State for ML/DS graph - MMM model execution."""
    
    # Input parameters
    dataset_id: Optional[str] = None
    csv_path: Optional[str] = None
    mapping: Optional[Dict[str, Any]] = None
    model_config: Dict[str, Any] = Field(default_factory=dict)
    
    # Intermediate data
    prepared_data: Optional[Any] = None
    dataset_meta: Dict[str, Any] = Field(default_factory=dict)
    
    # ML execution results
    mmm_output: Optional[Dict[str, Any]] = None
    contributions: Optional[Dict[str, float]] = None
    roi_metrics: Optional[Dict[str, float]] = None
    timeseries: Optional[Any] = None
    
    # Status tracking
    errors: List[str] = Field(default_factory=list)
    debug: Dict[str, Any] = Field(default_factory=dict)
    
    model_config = ConfigDict(arbitrary_types_allowed=True)


# ============================================================================
# Visualization Graph State
# ============================================================================

class VizGraphState(BaseModel):
    """State for visualization graph."""
    
    # Input data (from ML or forecast)
    data_type: str = "forecast"  # "forecast" or "mmm"
    forecast_data: Optional[Dict[str, Any]] = None
    mmm_data: Optional[Dict[str, Any]] = None
    
    # Visualization configuration
    viz_config: Dict[str, Any] = Field(default_factory=dict)
    series_id: Optional[str] = None
    
    # Output
    plotly_spec: Optional[Dict[str, Any]] = None
    chart_data: Optional[Dict[str, Any]] = None
    
    # Status
    errors: List[str] = Field(default_factory=list)
    debug: Dict[str, Any] = Field(default_factory=dict)
    
    model_config = ConfigDict(arbitrary_types_allowed=True)


# ============================================================================
# Forecast Graph State (existing, for compatibility)
# ============================================================================

class ForecastGraphState(BaseModel):
    """State for forecast execution (baseline/meridian/robyn forecasting)."""
    user_message: str
    series_id: Optional[str] = None
    horizon: int = 0
    frequency: str = "W"
    model_choice: str = "baseline"
    tool_result: Optional[Any] = None
    response_text: str = ""
    errors: List[str] = Field(default_factory=list)
    debug: Dict[str, Any] = Field(default_factory=dict)
    
    model_config = ConfigDict(arbitrary_types_allowed=True)


# ============================================================================
# Training Graph State
# ============================================================================

class TrainingGraphState(BaseModel):
    """State for training graph - model training orchestration."""
    
    # Input parameters
    model_id: str = "meridian"
    series_id: Optional[str] = None
    frequency: str = "W"
    
    # Data source
    csv_path: Optional[str] = None
    mapping: Optional[Dict[str, Any]] = None
    use_demo_data: bool = True
    
    # Training configuration
    training_config: Dict[str, Any] = Field(default_factory=dict)
    
    # Intermediate data
    training_data: Optional[Any] = None
    data_meta: Dict[str, Any] = Field(default_factory=dict)
    
    # Training results
    artifact_id: Optional[str] = None
    model_metadata: Dict[str, Any] = Field(default_factory=dict)
    
    # Status
    errors: List[str] = Field(default_factory=list)
    debug: Dict[str, Any] = Field(default_factory=dict)
    
    model_config = ConfigDict(arbitrary_types_allowed=True)
