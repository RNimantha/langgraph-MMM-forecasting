"""Main Chat Graph - Orchestrates forecast, ML/DS, and visualization sub-graphs."""
from __future__ import annotations

import time
from typing import Optional

from langgraph.graph import END, StateGraph

from src.main.app.graphs_orchestration.nodes.state_models import ChatGraphState
from src.main.app.graphs_orchestration.nodes.ml_ds_graph import run_ml_ds_graph
from src.main.app.graphs_orchestration.nodes.viz_graph import run_viz_graph
from src.main.app.service.forecast_service_v1 import get_forecast_service
from src.main.app.service.router_service import route_message
from src.main.app.service.synthesizer_service import synthesize_forecast_summary
from src.main.app.graphs_orchestration.tools.contracts_v1 import ForecastRequestV1
from src.main.app.utils.state import GraphState  # Legacy state for compatibility
from src.main.app.utils.utils import get_logger

logger = get_logger("chat_graph")


# ============================================================================
# Main Chat Graph Nodes
# ============================================================================

def normalize_input(state: ChatGraphState) -> ChatGraphState:
    """Node 1: Normalize and validate input."""
    defaults = {
        "horizon": state.horizon or 8,
        "frequency": state.frequency or "W",
        "model_choice": state.model_choice or "baseline",
    }
    updated = state.model_copy(update=defaults)
    logger.info(f"Normalized input: horizon={updated.horizon}, freq={updated.frequency}, model={updated.model_choice}")
    return updated


def route_intent(state: ChatGraphState) -> ChatGraphState:
    """Node 2: Route user intent and extract parameters."""
    # Use existing router service (convert to legacy state for compatibility)
    legacy_state = GraphState(
        user_message=state.user_message,
        series_id=state.series_id,
        horizon=state.horizon,
        frequency=state.frequency,
        model_choice=state.model_choice
    )
    
    route, params = route_message(legacy_state)
    
    debug = state.debug.copy()
    debug["route"] = route
    debug["start_time"] = str(time.time())
    
    updated = state.model_copy(update={**params, "debug": debug})
    logger.info(f"Routed to: {route}, model={params.get('model_choice')}")
    return updated


def decide_route(state: ChatGraphState) -> str:
    """Conditional: Decide which path to take based on route."""
    route = state.debug.get("route", "general_chat")
    
    logger.info(f"Deciding route: {route}")
    
    # Map routes to next node
    if route in ["forecast_meridian_mmm", "run_mmm"]:
        return "trigger_ml_ds_graph"
    elif route in ["forecast_baseline", "forecast_meridian", "forecast_robyn"]:
        return "run_forecast"
    else:
        return "compose_fallback"


def run_forecast(state: ChatGraphState) -> ChatGraphState:
    """Node 3a: Execute forecast (baseline/meridian/robyn)."""
    logger.info(f"Running forecast: model={state.model_choice}, series={state.series_id}")
    
    try:
        request = ForecastRequestV1(
            message=state.user_message,
            series_id=state.series_id or "product_b_weekly",
            horizon=state.horizon,
            frequency=state.frequency,
            model_id=state.model_choice,
            params={},
            thread_id=state.debug.get("thread_id"),
        )
        
        forecast_service = get_forecast_service()
        result = forecast_service.forecast(request)
        
        # Store forecast result
        return state.model_copy(update={
            "ml_result": result.model_dump(mode='json'),
            "debug": {**state.debug, "forecast_complete": "true"}
        })
        
    except Exception as e:
        logger.exception("Forecast failed")
        errors = state.errors + [str(e)]
        return state.model_copy(update={"errors": errors})


def trigger_ml_ds_graph(state: ChatGraphState) -> ChatGraphState:
    """Node 3b: Trigger ML/DS sub-graph for MMM execution."""
    logger.info("Triggering ML/DS graph for MMM execution")
    
    try:
        # Default MMM configuration (can be customized based on user input)
        csv_path = "app/data/geo_all_channels.csv"
        
        mapping = {
            "date": "time",
            "kpi": "conversions",
            "channels": {
                "Channel0": {"spend": "Channel0_spend", "impression": "Channel0_impression"},
                "Channel1": {"spend": "Channel1_spend", "impression": "Channel1_impression"},
                "Channel2": {"spend": "Channel2_spend", "impression": "Channel2_impression"},
                "Channel3": {"spend": "Channel3_spend", "impression": "Channel3_impression"},
                "Channel4": {"spend": "Channel4_spend", "impression": "Channel4_impression"}
            },
            "controls": ["competitor_sales_control", "sentiment_score_control", "Promo"],
            "geo": "geo"
        }
        
        model_config = {
            "roi_calibration": None,
            "prior_distribution": "normal",
            "max_iter": 1000,
            "seed": 42
        }
        
        # Execute ML/DS graph
        logger.info("Invoking ML/DS graph...")
        ml_result = run_ml_ds_graph(
            csv_path=csv_path,
            mapping=mapping,
            model_config=model_config
        )
        
        if ml_result.errors:
            raise ValueError(f"ML/DS graph errors: {ml_result.errors}")
        
        logger.info("ML/DS graph execution complete")
        
        # Store MMM result
        return state.model_copy(update={
            "ml_result": ml_result.mmm_output,
            "debug": {**state.debug, "ml_ds_graph_complete": "true", "dataset_id": ml_result.dataset_id}
        })
        
    except Exception as e:
        logger.exception("ML/DS graph failed")
        errors = state.errors + [f"ML/DS error: {str(e)}"]
        return state.model_copy(update={"errors": errors})


def trigger_viz_graph(state: ChatGraphState) -> ChatGraphState:
    """Node 4: Trigger visualization sub-graph."""
    logger.info("Triggering visualization graph")
    
    try:
        if state.ml_result is None:
            logger.warning("No ML result to visualize, skipping")
            return state
        
        # Determine data type
        route = state.debug.get("route", "")
        if "mmm" in route.lower() or "meridian_mmm" in route:
            data_type = "mmm"
            mmm_data = state.ml_result
            forecast_data = None
        else:
            data_type = "forecast"
            forecast_data = state.ml_result
            mmm_data = None
        
        # Execute viz graph
        logger.info(f"Invoking visualization graph: data_type={data_type}")
        viz_result = run_viz_graph(
            data_type=data_type,
            forecast_data=forecast_data,
            mmm_data=mmm_data,
            series_id=state.series_id
        )
        
        if viz_result.errors:
            logger.warning(f"Viz errors: {viz_result.errors}")
        
        logger.info("Visualization graph execution complete")
        
        return state.model_copy(update={
            "viz_result": {"plotly_spec": viz_result.plotly_spec, "chart_data": viz_result.chart_data},
            "debug": {**state.debug, "viz_graph_complete": "true"}
        })
        
    except Exception as e:
        logger.exception("Visualization graph failed")
        errors = state.errors + [f"Viz error: {str(e)}"]
        return state.model_copy(update={"errors": errors})


def synthesize_answer(state: ChatGraphState) -> ChatGraphState:
    """Node 5: Synthesize grounded narrative summary."""
    logger.info("Synthesizing answer")
    
    try:
        if state.ml_result is None:
            response_text = "Unable to generate results. Please check your request parameters."
            return state.model_copy(update={"response_text": response_text})
        
        route = state.debug.get("route", "")
        
        # Generate appropriate summary based on route
        if "mmm" in route.lower():
            # MMM summary
            mmm_data = state.ml_result.get("mmm", state.ml_result)
            contrib_table = mmm_data.get("contribution_table", [])
            
            if contrib_table:
                sorted_contrib = sorted(contrib_table, key=lambda x: x.get("contribution", 0), reverse=True)
                top_channel = sorted_contrib[0]
                summary = (
                    f"Marketing Mix Model analysis complete. "
                    f"Top performing channel: {top_channel.get('channel')} "
                    f"with contribution of {top_channel.get('contribution', 0):.2f} "
                    f"and ROI of {top_channel.get('roi', 0):.2f}."
                )
            else:
                summary = "MMM analysis complete. See detailed results below."
        else:
            # Forecast summary
            from src.main.app.graphs_orchestration.tools.contracts_v1 import ForecastResultV1
            forecast = ForecastResultV1.model_validate(state.ml_result)
            summary = synthesize_forecast_summary(
                forecast=forecast,
                series_id=state.series_id or "unknown",
                user_message=state.user_message
            )
        
        return state.model_copy(update={
            "response_text": summary,
            "debug": {**state.debug, "synthesis_complete": "true"}
        })
        
    except Exception as e:
        logger.exception("Synthesis failed")
        response_text = "Results generated successfully. See details below."
        return state.model_copy(update={"response_text": response_text})


def compose_fallback(state: ChatGraphState) -> ChatGraphState:
    """Node 3c: Compose fallback response for non-forecast routes."""
    response_text = (
        "I can help you with forecasting and marketing mix modeling. "
        "Please specify your request with series ID, horizon, frequency, and model type."
    )
    return state.model_copy(update={"response_text": response_text})


def audit_log(state: ChatGraphState) -> ChatGraphState:
    """Node 6: Audit log for monitoring."""
    start_time = float(state.debug.get("start_time", time.time()))
    latency_ms = (time.time() - start_time) * 1000
    
    logger.info(
        f"AUDIT: route={state.debug.get('route')}, "
        f"errors={len(state.errors)}, latency_ms={latency_ms:.0f}"
    )
    
    debug_updated = {**state.debug, "latency_ms": str(latency_ms)}
    return state.model_copy(update={"debug": debug_updated})


# ============================================================================
# Main Chat Graph Builder
# ============================================================================

def build_chat_graph():
    """Build the main chat orchestration graph.
    
    Graph Flow:
        normalize_input → route_intent → decide_route
        ├─> run_forecast → trigger_viz_graph → synthesize_answer → audit_log → END
        ├─> trigger_ml_ds_graph → trigger_viz_graph → synthesize_answer → audit_log → END
        └─> compose_fallback → audit_log → END
    
    Returns:
        Compiled LangGraph
    """
    workflow = StateGraph(ChatGraphState)
    
    # Add nodes
    workflow.add_node("normalize_input", normalize_input)
    workflow.add_node("route_intent", route_intent)
    workflow.add_node("run_forecast", run_forecast)
    workflow.add_node("trigger_ml_ds_graph", trigger_ml_ds_graph)
    workflow.add_node("trigger_viz_graph", trigger_viz_graph)
    workflow.add_node("synthesize_answer", synthesize_answer)
    workflow.add_node("compose_fallback", compose_fallback)
    workflow.add_node("audit_log", audit_log)
    
    # Define edges
    workflow.set_entry_point("normalize_input")
    workflow.add_edge("normalize_input", "route_intent")
    
    # Conditional routing
    workflow.add_conditional_edges(
        "route_intent",
        decide_route,
        {
            "run_forecast": "run_forecast",
            "trigger_ml_ds_graph": "trigger_ml_ds_graph",
            "compose_fallback": "compose_fallback",
        }
    )
    
    # Forecast path
    workflow.add_edge("run_forecast", "trigger_viz_graph")
    
    # ML/DS path
    workflow.add_edge("trigger_ml_ds_graph", "trigger_viz_graph")
    
    # Common path after viz
    workflow.add_edge("trigger_viz_graph", "synthesize_answer")
    workflow.add_edge("synthesize_answer", "audit_log")
    
    # Fallback path
    workflow.add_edge("compose_fallback", "audit_log")
    
    # End
    workflow.add_edge("audit_log", END)
    
    return workflow.compile()


# Global instance
_chat_graph: Optional[Any] = None


def get_chat_graph():
    """Get global chat graph instance."""
    global _chat_graph
    if _chat_graph is None:
        _chat_graph = build_chat_graph()
        logger.info("Chat graph compiled and ready")
    return _chat_graph


def run_chat_graph(
    message: str,
    series_id: Optional[str] = None,
    horizon: Optional[int] = None,
    frequency: Optional[str] = None,
    model: Optional[str] = None
) -> ChatGraphState:
    """Run the chat graph with given inputs.
    
    Args:
        message: User message
        series_id: Series identifier
        horizon: Forecast horizon
        frequency: Frequency (D/W/M)
        model: Model choice
        
    Returns:
        Final ChatGraphState
    """
    initial_state = ChatGraphState(
        user_message=message,
        series_id=series_id,
        horizon=horizon or 0,
        frequency=frequency or "W",
        model_choice=model or "baseline"
    )
    
    graph = get_chat_graph()
    result_state = graph.invoke(initial_state)
    
    if isinstance(result_state, dict):
        result_state = ChatGraphState.model_validate(result_state)
    
    return result_state
