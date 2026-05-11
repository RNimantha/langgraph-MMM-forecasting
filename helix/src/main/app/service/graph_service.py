from __future__ import annotations

from typing import Any, Dict

from langgraph.graph import END, StateGraph

from src.main.app.service.cache_service import ForecastCache
from src.main.app.service.router_service import route_message
from src.main.app.service.forecast_service import run_baseline_forecast, run_meridian_forecast, run_robyn_forecast
from src.main.app.utils.state import GraphState
from src.main.app.graphs_orchestration.tools.base import ForecastRequest, ToolError
from src.main.app.utils.utils import format_forecast_table, get_logger, validate_request_inputs

logger = get_logger("graph")
cache = ForecastCache()


def normalize_input(state: GraphState) -> GraphState:
    defaults = {
        "horizon": state.horizon or 8,
        "frequency": state.frequency or "W",
        "model_choice": state.model_choice or "baseline",
    }
    updated = state.model_copy(update=defaults)
    return updated


def route_intent(state: GraphState) -> GraphState:
    route, params = route_message(state)
    debug = state.debug.copy()
    debug["route"] = route
    updated = state.model_copy(update={**params, "debug": debug})
    return updated


def _run_tool(model_choice: str, request: ForecastRequest):
    if model_choice == "meridian":
        return run_meridian_forecast(request)
    if model_choice == "robyn":
        return run_robyn_forecast(request)
    return run_baseline_forecast(request)


def execute_tool(state: GraphState) -> GraphState:
    errors = validate_request_inputs(state.series_id, state.horizon, state.frequency)
    if errors:
        updated_errors = state.errors + errors
        return state.model_copy(update={"errors": updated_errors})

    request = ForecastRequest(
        series_id=state.series_id or "unknown",
        horizon=state.horizon,
        frequency=state.frequency,
        model_params={},
    )

    cached = cache.get(request, state.model_choice)
    if cached:
        return state.model_copy(update={"tool_result": cached, "debug": {**state.debug, "cache": "hit"}})

    try:
        result = _run_tool(state.model_choice, request)
        cache.set(request, state.model_choice, result)
        debug = {**state.debug, "cache": "miss"}
        return state.model_copy(update={"tool_result": result, "debug": debug})
    except ToolError as exc:
        logger.exception("Tool execution failed")
        updated_errors = state.errors + [str(exc)]
        return state.model_copy(update={"errors": updated_errors})


def compose_response(state: GraphState) -> GraphState:
    if state.errors:
        msg = "Encountered issues: " + "; ".join(state.errors)
        if not state.series_id:
            msg += " Provide a series_id or use demo ids: product_a_daily, product_b_weekly."
        return state.model_copy(update={"response_text": msg})

    if state.tool_result:
        result = state.tool_result
        table = format_forecast_table(result)
        summary = (
            f"Used {result.model} to forecast {result.horizon} steps for {result.series_id} "
            f"at {result.frequency} frequency. "
            f"Forecast values come from the tool output (no LLM fabrication)."
        )
        response_text = summary + "\n" + table
        return state.model_copy(update={"response_text": response_text})

    # general chat or clarification
    response_text = (
        "I can run forecasting tools. Provide series_id (e.g., product_a_daily), horizon, "
        "frequency (D/W/M), and model (baseline/meridian/robyn)."
    )
    return state.model_copy(update={"response_text": response_text})


def audit_log(state: GraphState) -> GraphState:
    logger.info(
        "audit route=%s model=%s horizon=%s freq=%s errors=%s cache=%s",
        state.debug.get("route"),
        state.model_choice,
        state.horizon,
        state.frequency,
        bool(state.errors),
        state.debug.get("cache", "n/a"),
    )
    return state


def decide_route(state: GraphState) -> str:
    route = state.debug.get("route", "general_chat")
    return route


def build_graph():
    workflow = StateGraph(GraphState)
    workflow.add_node("normalize_input", normalize_input)
    workflow.add_node("route_intent", route_intent)
    workflow.add_node("execute_tool", execute_tool)
    workflow.add_node("compose_response", compose_response)
    workflow.add_node("audit_log", audit_log)

    workflow.set_entry_point("normalize_input")
    workflow.add_edge("normalize_input", "route_intent")
    workflow.add_conditional_edges(
        "route_intent",
        decide_route,
        {
            "forecast_baseline": "execute_tool",
            "forecast_meridian": "execute_tool",
            "forecast_robyn": "execute_tool",
            "need_clarification": "compose_response",
            "general_chat": "compose_response",
        },
    )
    workflow.add_edge("execute_tool", "compose_response")
    workflow.add_edge("compose_response", "audit_log")
    workflow.add_edge("audit_log", END)
    return workflow.compile()


app_graph = build_graph()


def run_graph(message: str, series_id: str | None = None, horizon: int | None = None, frequency: str | None = None, model: str | None = None):
    initial_state = GraphState(
        user_message=message,
        series_id=series_id,
        horizon=horizon or 0,
        frequency=frequency or "W",
        model_choice=model or "baseline",
    )
    result_state = app_graph.invoke(initial_state)
    if isinstance(result_state, dict):
        result_state = GraphState.model_validate(result_state)
    return result_state  # type: ignore[return-value]
