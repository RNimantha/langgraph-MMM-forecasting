"""ML/DS Graph - Marketing Mix Modeling execution graph."""
from __future__ import annotations

import time
from typing import Optional

from langgraph.graph import END, StateGraph

from src.main.app.graphs_orchestration.nodes.state_models import MLGraphState
from src.main.app.models.ml_model.data_reader import load_and_prepare
from src.main.app.models.ml_model.dataset_store import dataset_store
from src.main.app.models.ml_model.meridian_runner import MeridianConfig, run_meridian
from src.main.app.models.ml_model.output_parser import parse_meridian_output
from src.main.app.utils.utils import get_logger

logger = get_logger("ml_ds_graph")


# ============================================================================
# ML/DS Graph Nodes
# ============================================================================

def load_mmm_data(state: MLGraphState) -> MLGraphState:
    """Node 1: Load and prepare MMM data from CSV."""
    logger.info(f"Loading MMM data: csv_path={state.csv_path}")
    
    try:
        if not state.csv_path:
            raise ValueError("csv_path is required for MMM data loading")
        
        if not state.mapping:
            raise ValueError("mapping is required to map CSV columns to MMM schema")
        
        # Load and prepare data
        prepared = load_and_prepare(
            csv_path=state.csv_path,
            mapping=state.mapping,
            delimiter=",",
            encoding="utf-8"
        )
        
        # Store dataset for reference
        dataset_id = dataset_store.store_prepared(prepared, persist_to_disk=False)
        
        logger.info(f"Data loaded successfully: dataset_id={dataset_id}, rows={prepared.meta.get('rows', 0)}")
        
        return state.model_copy(update={
            "dataset_id": dataset_id,
            "prepared_data": prepared.df,
            "dataset_meta": prepared.meta,
            "debug": {**state.debug, "load_data_complete": "true"}
        })
        
    except Exception as e:
        logger.exception("Failed to load MMM data")
        errors = state.errors + [f"Data loading error: {str(e)}"]
        return state.model_copy(update={"errors": errors})


def execute_mmm_model(state: MLGraphState) -> MLGraphState:
    """Node 2: Execute MMM model (Meridian)."""
    logger.info("Executing MMM model")
    
    try:
        if state.prepared_data is None:
            raise ValueError("prepared_data is None - data loading failed")
        
        # Build Meridian config
        config_dict = state.model_config
        config = MeridianConfig(
            roi_calibration=config_dict.get("roi_calibration"),
            prior_distribution=config_dict.get("prior_distribution", "normal"),
            max_iter=config_dict.get("max_iter", 1000),
            seed=config_dict.get("seed", 42),
            extra_params=config_dict.get("extra_params")
        )
        
        # Run Meridian
        logger.info("Running Meridian MMM model...")
        meridian_output = run_meridian(
            df=state.prepared_data,
            meta=state.dataset_meta,
            config=config
        )
        
        logger.info("MMM model execution complete")
        
        return state.model_copy(update={
            "mmm_output": {
                "contributions": meridian_output.contributions,
                "roi": meridian_output.roi,
                "mroi": meridian_output.mroi,
                "timeseries": meridian_output.timeseries,
                "fit_metrics": meridian_output.fit_metrics,
                "model_params": meridian_output.model_params
            },
            "debug": {**state.debug, "mmm_execution_complete": "true"}
        })
        
    except Exception as e:
        logger.exception("MMM model execution failed")
        errors = state.errors + [f"MMM execution error: {str(e)}"]
        return state.model_copy(update={"errors": errors})


def compute_roi_metrics(state: MLGraphState) -> MLGraphState:
    """Node 3: Compute ROI and contribution metrics."""
    logger.info("Computing ROI metrics")
    
    try:
        if state.mmm_output is None:
            raise ValueError("mmm_output is None - MMM execution failed")
        
        # Extract metrics
        contributions = state.mmm_output.get("contributions", {})
        roi = state.mmm_output.get("roi", {})
        mroi = state.mmm_output.get("mroi", {})
        
        # Additional metric computations could go here
        # For now, just pass through
        
        return state.model_copy(update={
            "contributions": contributions,
            "roi_metrics": roi,
            "debug": {**state.debug, "roi_computation_complete": "true"}
        })
        
    except Exception as e:
        logger.exception("ROI computation failed")
        errors = state.errors + [f"ROI computation error: {str(e)}"]
        return state.model_copy(update={"errors": errors})


def validate_results(state: MLGraphState) -> MLGraphState:
    """Node 4: Validate MMM results."""
    logger.info("Validating MMM results")
    
    try:
        # Validation checks
        if not state.contributions:
            raise ValueError("No contributions found in MMM results")
        
        if not state.roi_metrics:
            raise ValueError("No ROI metrics found in MMM results")
        
        # Check for reasonable values
        for channel, roi in state.roi_metrics.items():
            if roi < 0:
                logger.warning(f"Negative ROI detected for {channel}: {roi}")
        
        logger.info("MMM results validation passed")
        
        return state.model_copy(update={
            "debug": {**state.debug, "validation_complete": "true"}
        })
        
    except Exception as e:
        logger.exception("Result validation failed")
        errors = state.errors + [f"Validation error: {str(e)}"]
        return state.model_copy(update={"errors": errors})


def format_ml_output(state: MLGraphState) -> MLGraphState:
    """Node 5: Format output for downstream consumption."""
    logger.info("Formatting ML output")
    
    try:
        if state.mmm_output is None:
            raise ValueError("mmm_output is None - cannot format")
        
        # Parse to Helix-compatible format
        job_id = f"ml_graph_{int(time.time())}"
        parsed = parse_meridian_output(
            state.mmm_output,
            dataset_id=state.dataset_id or "unknown",
            job_id=job_id
        )
        
        logger.info("ML output formatted successfully")
        
        return state.model_copy(update={
            "mmm_output": parsed,  # Overwrite with parsed format
            "debug": {**state.debug, "format_complete": "true", "job_id": job_id}
        })
        
    except Exception as e:
        logger.exception("Output formatting failed")
        errors = state.errors + [f"Formatting error: {str(e)}"]
        return state.model_copy(update={"errors": errors})


# ============================================================================
# ML/DS Graph Builder
# ============================================================================

def build_ml_ds_graph():
    """Build the ML/DS graph for MMM execution.
    
    Graph Flow:
        load_mmm_data → execute_mmm_model → compute_roi_metrics 
        → validate_results → format_ml_output → END
    
    Returns:
        Compiled LangGraph
    """
    workflow = StateGraph(MLGraphState)
    
    # Add nodes
    workflow.add_node("load_mmm_data", load_mmm_data)
    workflow.add_node("execute_mmm_model", execute_mmm_model)
    workflow.add_node("compute_roi_metrics", compute_roi_metrics)
    workflow.add_node("validate_results", validate_results)
    workflow.add_node("format_ml_output", format_ml_output)
    
    # Define edges (linear flow for now)
    workflow.set_entry_point("load_mmm_data")
    workflow.add_edge("load_mmm_data", "execute_mmm_model")
    workflow.add_edge("execute_mmm_model", "compute_roi_metrics")
    workflow.add_edge("compute_roi_metrics", "validate_results")
    workflow.add_edge("validate_results", "format_ml_output")
    workflow.add_edge("format_ml_output", END)
    
    return workflow.compile()


# Global instance
_ml_ds_graph: Optional[Any] = None


def get_ml_ds_graph():
    """Get global ML/DS graph instance."""
    global _ml_ds_graph
    if _ml_ds_graph is None:
        _ml_ds_graph = build_ml_ds_graph()
        logger.info("ML/DS graph compiled and ready")
    return _ml_ds_graph


def run_ml_ds_graph(
    csv_path: str,
    mapping: Dict,
    model_config: Optional[Dict] = None
) -> MLGraphState:
    """Run the ML/DS graph with given inputs.
    
    Args:
        csv_path: Path to CSV data file
        mapping: Column mapping configuration
        model_config: Model configuration (optional)
        
    Returns:
        Final MLGraphState with MMM results
    """
    initial_state = MLGraphState(
        csv_path=csv_path,
        mapping=mapping,
        model_config=model_config or {}
    )
    
    graph = get_ml_ds_graph()
    result_state = graph.invoke(initial_state)
    
    if isinstance(result_state, dict):
        result_state = MLGraphState.model_validate(result_state)
    
    return result_state
