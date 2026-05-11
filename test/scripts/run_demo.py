from __future__ import annotations

from app.service.graph_service import run_graph


def demo_queries():
    scenarios = [
        {"message": "Forecast weekly sales for product_b_weekly for next 12 weeks using baseline"},
        {"message": "Use Meridian to forecast conversions for the next 8 weeks", "model": "meridian"},
        {"message": "Forecast revenue next 30 days", "frequency": "D", "series_id": "product_a_daily"},
    ]
    for scenario in scenarios:
        state = run_graph(**scenario)
        print("=" * 40)
        print("Query:", scenario["message"])
        print("Response:")
        print(state.response_text)
        if state.errors:
            print("Errors:", state.errors)
        print()


if __name__ == "__main__":
    demo_queries()

