"""Training Graph - Model training orchestration."""
from __future__ import annotations

import time
from typing import Any, Dict, Optional

from langgraph.graph import END, StateGraph
from pydantic import BaseModel, ConfigDict, Field

from src.main.app.utils.utils import get_logger

logger = get_logger("training_graph")


# ============================================================================
# Training Graph State
# ============================================================================

class TrainingGraphState(BaseModel):
    """State for training graph."""
    
    # Input parameters
    model_id: str = "meridian"  # meridian or robyn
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
    errors: list[str] = Field(default_factory=list)
    debug: Dict[str, Any] = Field(default_factory=dict)
    
    model_config = ConfigDict(arbitrary_types_allowed=True)


# ============================================================================
# Training Graph Nodes
# ============================================================================

def validate_training_input(state: TrainingGraphState) -> TrainingGraphState:
    """Node 1: Validate training input parameters."""
    logger.info(f"Validating training input for {state.model_id} model")
    
    try:
        # Validate model type
        if state.model_id not in ["meridian", "robyn"]:
            raise ValueError(f"Unsupported model type: {state.model_id}. Must be 'meridian' or 'robyn'")
        
        # Validate frequency
        if state.frequency not in ["D", "W", "M"]:
            raise ValueError(f"Invalid frequency: {state.frequency}. Must be D, W, or M")
        
        # Check data source
        if not state.use_demo_data:
            if not state.csv_path:
                raise ValueError("csv_path required when use_demo_data=False")
            if not state.mapping:
                raise ValueError("mapping required when use_demo_data=False")
        else:
            if not state.series_id:
                raise ValueError("series_id required when use_demo_data=True")
        
        logger.info("Training input validation passed")
        
        return state.model_copy(update={
            "debug": {**state.debug, "validation_complete": "true"}
        })
        
    except Exception as e:
        logger.exception("Training input validation failed")
        errors = state.errors + [f"Validation error: {str(e)}"]
        return state.model_copy(update={"errors": errors})


def load_training_data(state: TrainingGraphState) -> TrainingGraphState:
    """Node 2: Load training data."""
    logger.info("Loading training data")
    
    try:
        if state.use_demo_data:
            # Load demo data
            from src.main.app.dao.data.demo_data import load_series
            df = load_series(state.series_id)
            data_meta = {
                "source": "demo_data",
                "series_id": state.series_id,
                "rows": len(df)
            }
        else:
            # Load custom CSV
            from src.main.app.models.ml_model.data_reader import load_and_prepare
            prepared = load_and_prepare(
                csv_path=state.csv_path,
                mapping=state.mapping,
                delimiter=",",
                encoding="utf-8"
            )
            df = prepared.df
            data_meta = prepared.meta
        
        logger.info(f"Training data loaded: {len(df)} rows")
        
        return state.model_copy(update={
            "training_data": df,
            "data_meta": data_meta,
            "debug": {**state.debug, "data_load_complete": "true"}
        })
        
    except Exception as e:
        logger.exception("Failed to load training data")
        errors = state.errors + [f"Data loading error: {str(e)}"]
        return state.model_copy(update={"errors": errors})


def execute_model_training(state: TrainingGraphState) -> TrainingGraphState:
    """Node 3: Execute model training."""
    logger.info(f"Executing {state.model_id} model training")
    
    try:
        if state.training_data is None:
            raise ValueError("training_data is None - data loading failed")
        
        # Select adapter
        if state.model_id == "meridian":
            from src.main.app.service.adapters.meridian_adapter import MeridianAdapter
            adapter = MeridianAdapter()
        elif state.model_id == "robyn":
            from src.main.app.service.adapters.robyn_adapter import RobynAdapter
            adapter = RobynAdapter()
        else:
            raise ValueError(f"Unknown model: {state.model_id}")
        
        # Check if model supports training
        if not adapter.supports_fit:
            raise ValueError(f"{state.model_id} does not support training")
        
        # Fit model
        logger.info(f"Training {state.model_id} model...")
        artifact_id = adapter.fit(
            df=state.training_data,
            series_id=state.series_id or "trained_model",
            frequency=state.frequency,
            **state.training_config
        )
        
        logger.info(f"Model training complete: artifact_id={artifact_id}")
        
        return state.model_copy(update={
            "artifact_id": artifact_id,
            "debug": {**state.debug, "training_complete": "true"}
        })
        
    except Exception as e:
        logger.exception("Model training failed")
        errors = state.errors + [f"Training error: {str(e)}"]
        return state.model_copy(update={"errors": errors})


def save_training_metadata(state: TrainingGraphState) -> TrainingGraphState:
    """Node 4: Save training metadata."""
    logger.info("Saving training metadata")
    
    try:
        if not state.artifact_id:
            raise ValueError("artifact_id is None - training failed")
        
        # Build metadata
        model_metadata = {
            "artifact_id": state.artifact_id,
            "model_id": state.model_id,
            "series_id": state.series_id,
            "frequency": state.frequency,
            "artifact_location": f"app/artifacts/{state.model_id}/{state.artifact_id}/",
            "training_config": state.training_config,
            "data_source": state.data_meta.get("source", "custom"),
            "rows_trained": state.data_meta.get("rows", 0),
            "trained_at": state.debug.get("training_complete")
        }
        
        return state.model_copy(update={
            "model_metadata": model_metadata,
            "debug": {**state.debug, "metadata_saved": "true"}
        })
        
    except Exception as e:
        logger.exception("Failed to save metadata")
        errors = state.errors + [f"Metadata error: {str(e)}"]
        return state.model_copy(update={"errors": errors})


def validate_training_output(state: TrainingGraphState) -> TrainingGraphState:
    """Node 5: Validate training output."""
    logger.info("Validating training output")
    
    try:
        if not state.artifact_id:
            raise ValueError("No artifact_id generated")
        
        # Verify artifact exists
        from pathlib import Path
        artifact_path = Path("app/artifacts") / state.model_id / state.artifact_id
        
        if not artifact_path.exists():
            raise ValueError(f"Artifact directory not found: {artifact_path}")
        
        model_pkl = artifact_path / "model.pkl"
        meta_json = artifact_path / "meta.json"
        
        if not model_pkl.exists():
            raise ValueError("model.pkl not found in artifact directory")
        
        if not meta_json.exists():
            raise ValueError("meta.json not found in artifact directory")
        
        logger.info(f"Training output validated: {state.artifact_id}")
        
        return state.model_copy(update={
            "debug": {**state.debug, "validation_complete": "true"}
        })
        
    except Exception as e:
        logger.exception("Training output validation failed")
        errors = state.errors + [f"Validation error: {str(e)}"]
        return state.model_copy(update={"errors": errors})


# ============================================================================
# Training Graph Builder
# ============================================================================

def build_training_graph():
    """Build the training graph.
    
    Graph Flow:
        validate_training_input → load_training_data → execute_model_training
        → save_training_metadata → validate_training_output → END
    
    Returns:
        Compiled LangGraph
    """
    workflow = StateGraph(TrainingGraphState)
    
    # Add nodes
    workflow.add_node("validate_training_input", validate_training_input)
    workflow.add_node("load_training_data", load_training_data)
    workflow.add_node("execute_model_training", execute_model_training)
    workflow.add_node("save_training_metadata", save_training_metadata)
    workflow.add_node("validate_training_output", validate_training_output)
    
    # Define edges
    workflow.set_entry_point("validate_training_input")
    workflow.add_edge("validate_training_input", "load_training_data")
    workflow.add_edge("load_training_data", "execute_model_training")
    workflow.add_edge("execute_model_training", "save_training_metadata")
    workflow.add_edge("save_training_metadata", "validate_training_output")
    workflow.add_edge("validate_training_output", END)
    
    return workflow.compile()


# Global instance
_training_graph: Optional[Any] = None


def get_training_graph():
    """Get global training graph instance."""
    global _training_graph
    if _training_graph is None:
        _training_graph = build_training_graph()
        logger.info("Training graph compiled and ready")
    return _training_graph


def run_training_graph(
    model_id: str,
    series_id: Optional[str] = None,
    frequency: str = "W",
    csv_path: Optional[str] = None,
    mapping: Optional[Dict] = None,
    training_config: Optional[Dict] = None,
    use_demo_data: bool = True
) -> TrainingGraphState:
    """Run the training graph with given inputs.
    
    Args:
        model_id: Model to train (meridian or robyn)
        series_id: Series identifier (for demo data)
        frequency: Frequency (D/W/M)
        csv_path: Path to custom CSV (if not using demo data)
        mapping: Column mapping (if using custom CSV)
        training_config: Model-specific training parameters
        use_demo_data: Whether to use demo data (True) or custom CSV (False)
        
    Returns:
        Final TrainingGraphState with artifact_id
    """
    initial_state = TrainingGraphState(
        model_id=model_id,
        series_id=series_id,
        frequency=frequency,
        csv_path=csv_path,
        mapping=mapping,
        training_config=training_config or {},
        use_demo_data=use_demo_data
    )
    
    graph = get_training_graph()
    result_state = graph.invoke(initial_state)
    
    if isinstance(result_state, dict):
        result_state = TrainingGraphState.model_validate(result_state)
    
    return result_state
