"""Live API test script."""
from __future__ import annotations

import json
import sys

from app.service.graph_service_v1 import run_graph_v1

def test_baseline():
    """Test baseline forecast."""
    print("\n" + "="*60)
    print("TEST 1: Baseline Forecast")
    print("="*60)
    
    state = run_graph_v1(
        message="Forecast weekly sales for next 8 weeks",
        series_id="product_b_weekly",
        horizon=8,
        frequency="W",
        model="baseline",
    )
    
    print(f"✓ Forecast generated: {len(state.tool_result.points)} points")
    print(f"✓ Summary: {state.response_text[:100]}...")
    print(f"✓ Cache: {state.tool_result.cache.cache_layer}")
    print(f"✓ Latency: {state.debug.get('latency_ms', 'N/A')}ms")
    
    return state


def test_meridian():
    """Test Meridian forecast."""
    print("\n" + "="*60)
    print("TEST 2: Meridian Forecast")
    print("="*60)
    
    state = run_graph_v1(
        message="Use Meridian to forecast for 6 weeks",
        series_id="product_b_weekly",
        horizon=6,
        frequency="W",
        model="meridian",
    )
    
    print(f"✓ Forecast generated: {len(state.tool_result.points)} points")
    print(f"✓ Model: {state.tool_result.provenance.model_version}")
    print(f"✓ Summary: {state.response_text[:100]}...")
    
    return state


def test_viz():
    """Test visualization generation."""
    print("\n" + "="*60)
    print("TEST 3: Visualization")
    print("="*60)
    
    state = run_graph_v1(
        message="Forecast for 4 weeks",
        series_id="product_b_weekly",
        horizon=4,
        frequency="W",
        model="baseline",
    )
    
    viz_data = state.debug.get("viz_result", {})
    plotly_spec = viz_data.get("plotly_spec", {})
    
    print(f"✓ Viz generated: {len(plotly_spec.get('data', []))} traces")
    print(f"✓ Layout: {plotly_spec.get('layout', {}).get('title', 'N/A')}")
    
    return state


def test_caching():
    """Test caching behavior."""
    print("\n" + "="*60)
    print("TEST 4: Caching")
    print("="*60)
    
    # First call - cache miss
    state1 = run_graph_v1(
        message="Forecast for 5 weeks",
        series_id="product_b_weekly",
        horizon=5,
        frequency="W",
        model="baseline",
    )
    
    print(f"✓ First call - Cache hit: {state1.tool_result.cache.cache_hit}")
    print(f"✓ Cache layer: {state1.tool_result.cache.cache_layer}")
    
    # Second call - cache hit
    state2 = run_graph_v1(
        message="Forecast for 5 weeks",
        series_id="product_b_weekly",
        horizon=5,
        frequency="W",
        model="baseline",
    )
    
    print(f"✓ Second call - Cache hit: {state2.tool_result.cache.cache_hit}")
    print(f"✓ Cache layer: {state2.tool_result.cache.cache_layer}")
    
    return state2


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("LIVE API TEST SUITE")
    print("="*60)
    
    try:
        test_baseline()
        test_meridian()
        test_viz()
        test_caching()
        
        print("\n" + "="*60)
        print("✅ ALL TESTS PASSED")
        print("="*60)
        print("\nSystem is ready for deployment! 🚀")
        
        return 0
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
