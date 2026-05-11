from __future__ import annotations

from app.service.router_service import route_message
from app.util.state import GraphState


def test_router_selects_baseline_and_parses_horizon():
    state = GraphState(user_message="Forecast weekly sales next 12 weeks using baseline")
    route, params = route_message(state)
    assert route == "forecast_baseline"
    assert params["horizon"] == 12
    assert params["frequency"] == "W"


def test_router_selects_meridian():
    state = GraphState(user_message="Use Meridian to forecast conversions for next 8 weeks")
    route, params = route_message(state)
    assert route == "forecast_meridian"
    assert params["model_choice"] == "meridian"


def test_router_defaults_series_when_missing():
    state = GraphState(user_message="Forecast revenue next 30 days", frequency="D")
    route, params = route_message(state)
    assert params["series_id"] == "product_a_daily"
    assert params["frequency"] == "D"

