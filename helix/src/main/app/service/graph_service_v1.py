"""LangGraph DAG v1: Forecast → Viz → Synthesize with checkpointing."""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any, Dict, Optional

from langgraph.graph import END, StateGraph

# Try to import checkpointer
try:
    from langgraph.checkpoint.sqlite import SqliteSaver
    CHECKPOINTER_AVAILABLE = True
except ImportError:
    CHECKPOINTER_AVAILABLE = False
    SqliteSaver = None

from src.main.app.service.forecast_service_v1 import get_forecast_service
from src.main.app.service.synthesizer_service import synthesize_forecast_summary
from src.main.app.service.viz_service import create_forecast_viz
from src.main.app.graphs_orchestration.tools.contracts_v1 import ForecastRequestV1, ForecastResultV1, VizResultV1
from src.main.app.utils.state import GraphState
from src.main.app.utils.utils import get_logger

logger = get_logger("graph_service_v1")


def normalize_input(state: GraphState) -> GraphState:
    """Normalize and validate input."""
    defaults = {
        "horizon": state.horizon or 8,
        "frequency": state.frequency or "W",
        "model_choice": state.model_choice or "baseline",
    }
    updated = state.model_copy(update=defaults)
    logger.info(f"Normalized input: horizon={updated.horizon}, freq={updated.frequency}, model={updated.model_choice}")
    return updated


def route_intent(state: GraphState) -> GraphState:
    """Route user intent and extract parameters."""
    from src.main.app.service.router_service import route_message
    
    route, params = route_message(state)
    debug = state.debug.copy()
    debug["route"] = route
    debug["start_time"] = str(time.time())
    
    updated = state.model_copy(update={**params, "debug": debug})
    logger.info(f"Routed to: {route}, model={params.get('model_choice')}")
    return updated


def run_forecast(state: GraphState) -> GraphState:
    """Execute forecast tool."""
    logger.info(f"Running forecast: model={state.model_choice}, series={state.series_id}")
    
    try:
        # Build request
        request = ForecastRequestV1(
            message=state.user_message,
            series_id=state.series_id or "product_b_weekly",
            horizon=state.horizon,
            frequency=state.frequency,
            model_id=state.model_choice,
            params={},
            thread_id=state.debug.get("thread_id"),
        )
        
        # Get forecast
        forecast_service = get_forecast_service()
        result = forecast_service.forecast(request)
        
        # Store in state (convert to dict for serialization)
        return state.model_copy(update={
            "tool_result": result,
            "debug": {**state.debug, "forecast_complete": "true"}
        })
        
    except Exception as e:
        logger.exception("Forecast failed")
        errors = state.errors + [str(e)]
        return state.model_copy(update={"errors": errors})


def run_viz(state: GraphState) -> GraphState:
    """Create visualization."""
    logger.info("Creating visualization")
    
    if state.tool_result is None:
        logger.warning("No forecast result to visualize")
        return state
    
    try:
        viz_result = create_forecast_viz(
            forecast=state.tool_result,
            series_id=state.series_id or "unknown"
        )
        
        return state.model_copy(update={
            "debug": {**state.debug, "viz_complete": "true", "viz_result": viz_result.model_dump()}
        })
        
    except Exception as e:
        logger.exception("Visualization failed")
        errors = state.errors + [f"Viz error: {str(e)}"]
        return state.model_copy(update={"errors": errors})


def synthesize_answer(state: GraphState) -> GraphState:
    """Synthesize grounded narrative summary."""
    logger.info("Synthesizing answer")
    
    if state.tool_result is None:
        response_text = "Unable to generate forecast. Please check your request parameters."
        return state.model_copy(update={"response_text": response_text})
    
    try:
        summary = synthesize_forecast_summary(
            forecast=state.tool_result,
            series_id=state.series_id or "unknown",
            user_message=state.user_message,
        )
        
        return state.model_copy(update={
            "response_text": summary,
            "debug": {**state.debug, "synthesis_complete": "true"}
        })
        
    except Exception as e:
        logger.exception("Synthesis failed")
        # Fallback to safe summary
        response_text = f"Forecast generated successfully. See table and chart for details."
        return state.model_copy(update={"response_text": response_text})


def audit_log(state: GraphState) -> GraphState:
    """Audit log for monitoring."""
    start_time = float(state.debug.get("start_time", time.time()))
    latency_ms = (time.time() - start_time) * 1000
    
    logger.info(
        f"AUDIT: route={state.debug.get('route')}, model={state.model_choice}, "
        f"series={state.series_id}, horizon={state.horizon}, "
        f"errors={len(state.errors)}, latency_ms={latency_ms:.0f}, "
        f"cache_hit={state.tool_result.cache.cache_hit if state.tool_result else False}"
    )
    
    debug_updated = {**state.debug, "latency_ms": str(latency_ms)}
    return state.model_copy(update={"debug": debug_updated})


def decide_route(state: GraphState) -> str:
    """Decide which path to take based on route."""
    route = state.debug.get("route", "general_chat")
    
    # Map routes to next node
    if route in ["forecast_baseline", "forecast_meridian", "forecast_robyn"]:
        return "run_forecast"
    else:
        return "compose_fallback"


def compose_fallback(state: GraphState) -> GraphState:
    """Compose fallback response for non-forecast routes."""
    response_text = (
        "I can help you generate forecasts. Please specify: "
        "series_id (e.g., product_a_daily), horizon, frequency (D/W/M), "
        "and model (baseline/meridian/robyn)."
    )
    return state.model_copy(update={"response_text": response_text})


def build_graph_v1(checkpointer: Optional[Any] = None):
    """Build LangGraph DAG with checkpointing.
    
    Args:
        checkpointer: Optional checkpointer (SqliteSaver or RedisSaver)
        
    Returns:
        Compiled graph
    """
    workflow = StateGraph(GraphState)
    
    # Add nodes
    workflow.add_node("normalize_input", normalize_input)
    workflow.add_node("route_intent", route_intent)
    workflow.add_node("run_forecast", run_forecast)
    workflow.add_node("run_viz", run_viz)
    workflow.add_node("synthesize_answer", synthesize_answer)
    workflow.add_node("audit_log", audit_log)
    workflow.add_node("compose_fallback", compose_fallback)
    
    # Define edges
    workflow.set_entry_point("normalize_input")
    workflow.add_edge("normalize_input", "route_intent")
    
    # Conditional routing
    workflow.add_conditional_edges(
        "route_intent",
        decide_route,
        {
            "run_forecast": "run_forecast",
            "compose_fallback": "compose_fallback",
        }
    )
    
    # Forecast path: forecast → viz → synthesize → audit → end
    workflow.add_edge("run_forecast", "run_viz")
    workflow.add_edge("run_viz", "synthesize_answer")
    workflow.add_edge("synthesize_answer", "audit_log")
    workflow.add_edge("audit_log", END)
    
    # Fallback path: compose → audit → end
    workflow.add_edge("compose_fallback", "audit_log")
    
    # Compile with checkpointer
    if checkpointer:
        return workflow.compile(checkpointer=checkpointer)
    else:
        return workflow.compile()


def get_checkpointer() -> Optional[Any]:
    """Get checkpointer based on configuration."""
    if not CHECKPOINTER_AVAILABLE:
        logger.warning("Checkpointer not available - conversation state will not persist")
        return None
    
    # Default to SQLite checkpointer
    state_dir = Path(__file__).parent.parent / ".state"
    state_dir.mkdir(parents=True, exist_ok=True)
    
    checkpoint_path = state_dir / "checkpoints.sqlite"
    
    try:
        checkpointer = SqliteSaver.from_conn_string(str(checkpoint_path))
        logger.info(f"Using SQLite checkpointer at {checkpoint_path}")
        return checkpointer
    except Exception as e:
        logger.warning(f"Failed to create checkpointer: {e}")
        return None


# Global graph instance
_app_graph: Optional[Any] = None


def get_app_graph():
    """Get global graph instance."""
    global _app_graph
    if _app_graph is None:
        checkpointer = get_checkpointer()
        _app_graph = build_graph_v1(checkpointer=checkpointer)
    return _app_graph


def run_graph_v1(
    message: str,
    series_id: Optional[str] = None,
    horizon: Optional[int] = None,
    frequency: Optional[str] = None,
    model: Optional[str] = None,
    thread_id: Optional[str] = None,
) -> GraphState:
    """Run the graph with given inputs.
    
    Args:
        message: User message
        series_id: Series identifier
        horizon: Forecast horizon
        frequency: Frequency (D/W/M)
        model: Model choice (baseline/meridian/robyn)
        thread_id: Thread ID for checkpointing
        
    Returns:
        Final GraphState
    """
    initial_state = GraphState(
        user_message=message,
        series_id=series_id,
        horizon=horizon or 0,
        frequency=frequency or "W",
        model_choice=model or "baseline",
        debug={"thread_id": thread_id} if thread_id else {},
    )
    
    graph = get_app_graph()
    
    # Run with or without thread_id
    config = {"configurable": {"thread_id": thread_id}} if thread_id else {}
    
    result_state = graph.invoke(initial_state, config=config)
    
    if isinstance(result_state, dict):
        result_state = GraphState.model_validate(result_state)
    
    return result_state
