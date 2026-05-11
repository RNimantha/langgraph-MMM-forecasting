"""Visualization Graph - Separate layer for generating visualizations."""
from __future__ import annotations

from typing import Any, Dict, Optional

from langgraph.graph import END, StateGraph

from src.main.app.graphs_orchestration.nodes.state_models import VizGraphState
from src.main.app.models.ml_model.viz_builder import build_mmm_viz
from src.main.app.service.viz_service import create_forecast_viz
from src.main.app.graphs_orchestration.tools.contracts_v1 import ForecastResultV1
from src.main.app.utils.utils import get_logger

logger = get_logger("viz_graph")


# ============================================================================
# Visualization Graph Nodes
# ============================================================================

def prepare_viz_data(state: VizGraphState) -> VizGraphState:
    """Node 1: Prepare and validate data for visualization."""
    logger.info(f"Preparing visualization data: type={state.data_type}")
    
    try:
        if state.data_type == "forecast" and state.forecast_data is None:
            raise ValueError("forecast_data is None for data_type='forecast'")
        
        if state.data_type == "mmm" and state.mmm_data is None:
            raise ValueError("mmm_data is None for data_type='mmm'")
        
        logger.info("Visualization data prepared")
        
        return state.model_copy(update={
            "debug": {**state.debug, "prep_complete": "true"}
        })
        
    except Exception as e:
        logger.exception("Viz data preparation failed")
        errors = state.errors + [f"Viz prep error: {str(e)}"]
        return state.model_copy(update={"errors": errors})


def generate_plotly_spec(state: VizGraphState) -> VizGraphState:
    """Node 2: Generate Plotly visualization specification."""
    logger.info(f"Generating Plotly spec for {state.data_type}")
    
    try:
        if state.data_type == "forecast":
            # Generate forecast visualization
            forecast_result = ForecastResultV1.model_validate(state.forecast_data)
            viz_result = create_forecast_viz(
                forecast=forecast_result,
                series_id=state.series_id or "unknown"
            )
            plotly_spec = viz_result.plotly_spec
            
        elif state.data_type == "mmm":
            # Generate MMM visualization
            mmm_data = state.mmm_data.get("mmm", state.mmm_data)
            plotly_spec = build_mmm_viz(mmm_data)
            
        else:
            raise ValueError(f"Unknown data_type: {state.data_type}")
        
        logger.info("Plotly spec generated successfully")
        
        return state.model_copy(update={
            "plotly_spec": plotly_spec,
            "debug": {**state.debug, "plotly_complete": "true"}
        })
        
    except Exception as e:
        logger.exception("Plotly generation failed")
        errors = state.errors + [f"Plotly error: {str(e)}"]
        return state.model_copy(update={"errors": errors})


def prepare_chart_data(state: VizGraphState) -> VizGraphState:
    """Node 3: Prepare additional chart data/metadata."""
    logger.info("Preparing chart data")
    
    try:
        if state.plotly_spec is None:
            raise ValueError("plotly_spec is None - generation failed")
        
        # Extract chart metadata
        chart_data = {
            "data_type": state.data_type,
            "series_id": state.series_id,
            "chart_generated_at": state.debug.get("plotly_complete"),
            "has_traces": len(state.plotly_spec.get("data", [])) > 0
        }
        
        return state.model_copy(update={
            "chart_data": chart_data,
            "debug": {**state.debug, "chart_data_complete": "true"}
        })
        
    except Exception as e:
        logger.exception("Chart data preparation failed")
        errors = state.errors + [f"Chart data error: {str(e)}"]
        return state.model_copy(update={"errors": errors})


def validate_viz_output(state: VizGraphState) -> VizGraphState:
    """Node 4: Validate visualization output."""
    logger.info("Validating visualization output")
    
    try:
        if state.plotly_spec is None:
            raise ValueError("Plotly spec is None")
        
        # Basic validation
        if "data" not in state.plotly_spec:
            raise ValueError("Plotly spec missing 'data' field")
        
        if "layout" not in state.plotly_spec:
            raise ValueError("Plotly spec missing 'layout' field")
        
        logger.info("Visualization output validated")
        
        return state.model_copy(update={
            "debug": {**state.debug, "validation_complete": "true"}
        })
        
    except Exception as e:
        logger.exception("Viz validation failed")
        errors = state.errors + [f"Viz validation error: {str(e)}"]
        return state.model_copy(update={"errors": errors})


# ============================================================================
# Visualization Graph Builder
# ============================================================================

def build_viz_graph():
    """Build the visualization graph.
    
    Graph Flow:
        prepare_viz_data → generate_plotly_spec → prepare_chart_data 
        → validate_viz_output → END
    
    Returns:
        Compiled LangGraph
    """
    workflow = StateGraph(VizGraphState)
    
    # Add nodes
    workflow.add_node("prepare_viz_data", prepare_viz_data)
    workflow.add_node("generate_plotly_spec", generate_plotly_spec)
    workflow.add_node("prepare_chart_data", prepare_chart_data)
    workflow.add_node("validate_viz_output", validate_viz_output)
    
    # Define edges
    workflow.set_entry_point("prepare_viz_data")
    workflow.add_edge("prepare_viz_data", "generate_plotly_spec")
    workflow.add_edge("generate_plotly_spec", "prepare_chart_data")
    workflow.add_edge("prepare_chart_data", "validate_viz_output")
    workflow.add_edge("validate_viz_output", END)
    
    return workflow.compile()


# Global instance
_viz_graph: Optional[Any] = None


def get_viz_graph():
    """Get global visualization graph instance."""
    global _viz_graph
    if _viz_graph is None:
        _viz_graph = build_viz_graph()
        logger.info("Visualization graph compiled and ready")
    return _viz_graph


def run_viz_graph(
    data_type: str,
    forecast_data: Optional[Dict] = None,
    mmm_data: Optional[Dict] = None,
    series_id: Optional[str] = None,
    viz_config: Optional[Dict] = None
) -> VizGraphState:
    """Run the visualization graph with given inputs.
    
    Args:
        data_type: "forecast" or "mmm"
        forecast_data: Forecast result data (if data_type="forecast")
        mmm_data: MMM result data (if data_type="mmm")
        series_id: Series identifier
        viz_config: Visualization configuration (optional)
        
    Returns:
        Final VizGraphState with Plotly spec
    """
    initial_state = VizGraphState(
        data_type=data_type,
        forecast_data=forecast_data,
        mmm_data=mmm_data,
        series_id=series_id,
        viz_config=viz_config or {}
    )
    
    graph = get_viz_graph()
    result_state = graph.invoke(initial_state)
    
    if isinstance(result_state, dict):
        result_state = VizGraphState.model_validate(result_state)
    
    return result_state
