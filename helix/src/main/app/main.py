#!/usr/bin/env python3
"""
Helix Forecasting - Main Entry Point
Single unified entry point supporting both execution modes via APP_MODE environment variable:
  - microservice: Starts FastAPI server (HTTP API)
  - middleware: Runs local pipelines and outputs JSON
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

# Add helix root to Python path for imports (append, not insert, to not override venv)
helix_root = Path(__file__).parent.parent.parent.parent
if str(helix_root) not in sys.path:
    sys.path.append(str(helix_root))

# ============================================================================
# Configuration
# ============================================================================

APP_MODE = os.getenv("APP_MODE", "microservice").lower()
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8080"))
RELOAD = os.getenv("RELOAD", "false").lower() == "true"

VALID_MODES = {"microservice", "middleware"}

# ============================================================================
# Validation
# ============================================================================

if APP_MODE not in VALID_MODES:
    print(f"ERROR: Invalid APP_MODE='{APP_MODE}'", file=sys.stderr)
    print(f"Valid values: {', '.join(VALID_MODES)}", file=sys.stderr)
    print("\nExamples:", file=sys.stderr)
    print("  APP_MODE=microservice python app/main.py", file=sys.stderr)
    print("  APP_MODE=middleware python app/main.py", file=sys.stderr)
    sys.exit(1)


# ============================================================================
# Microservice Mode
# ============================================================================

def run_microservice():
    """Start FastAPI server for HTTP endpoints."""
    print("=" * 60)
    print("🚀 HELIX FORECASTING - MICROSERVICE MODE")
    print("=" * 60)
    print(f"Starting server at http://{HOST}:{PORT}")
    print("Graph Architecture: v2.0 with ML/DS and Visualization sub-graphs")
    print("=" * 60)
    
    # Import the app directly instead of using string path
    from src.main.app.controller.controller_main import get_app
    import uvicorn
    
    app = get_app()
    uvicorn.run(
        app,
        host=HOST,
        port=PORT,
        reload=RELOAD
    )


# ============================================================================
# Middleware Mode - Integrated (No Separate Runner)
# ============================================================================

def _get_env_var(key: str, default: Optional[str] = None, required: bool = False) -> Optional[str]:
    """Get environment variable with validation."""
    value = os.getenv(key, default)
    if required and not value:
        raise ValueError(f"Required environment variable '{key}' is missing")
    return value


def _parse_json_env(key: str, required: bool = False) -> Optional[Dict]:
    """Parse JSON from environment variable."""
    value = _get_env_var(key, required=required)
    if not value:
        return None
    try:
        return json.loads(value)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON in {key}: {e}")


def _generate_forecast_summary(ml_result: Dict, series_id: str = "unknown", model_id: str = "unknown") -> str:
    """Generate deterministic summary from forecast results."""
    if not ml_result or "points" not in ml_result:
        return "No forecast data available."
    
    points = ml_result.get("points", [])
    if not points:
        return "No forecast points generated."
    
    horizon = len(points)
    first_val = points[0].get("yhat", 0)
    last_val = points[-1].get("yhat", 0)
    
    change_pct = ((last_val - first_val) / first_val * 100) if first_val != 0 else 0
    direction = "upward" if change_pct > 0 else "downward" if change_pct < 0 else "flat"
    
    return (
        f"Forecast for {series_id} using {model_id} model: "
        f"{horizon} periods ahead. "
        f"Values range from {first_val:.2f} to {last_val:.2f}, "
        f"showing {direction} trend ({abs(change_pct):.1f}% change)."
    )


def _generate_mmm_summary(mmm_data: Dict) -> str:
    """Generate deterministic MMM summary."""
    mmm_result = mmm_data.get("mmm", mmm_data)
    contrib_table = mmm_result.get("contribution_table", [])
    
    if not contrib_table:
        return "No MMM contributions found."
    
    sorted_contrib = sorted(contrib_table, key=lambda x: x.get("contribution", 0), reverse=True)
    top_channel = sorted_contrib[0]
    total_contrib = sum(c.get("contribution", 0) for c in contrib_table)
    top_pct = (top_channel.get("contribution", 0) / total_contrib * 100) if total_contrib > 0 else 0
    
    summary_parts = [
        f"Marketing Mix Model identified {len(contrib_table)} channel(s).",
        f"Top channel: {top_channel.get('channel')} with contribution of {top_channel.get('contribution', 0):.2f} ({top_pct:.1f}% of total).",
        f"ROI: {top_channel.get('roi', 0):.2f}."
    ]
    
    fit_metrics = mmm_result.get("fit_metrics", {})
    r_squared = fit_metrics.get("r_squared", 0)
    if r_squared:
        summary_parts.append(f"Model fit: R² = {r_squared:.3f}.")
    
    return " ".join(summary_parts)


def run_forecast_pipeline() -> Optional[Dict]:
    """Run forecast pipeline using chat graph."""
    from src.main.app.graphs_orchestration.nodes.chat_graph import run_chat_graph
    from src.main.app.utils.utils import get_logger
    
    logger = get_logger("middleware.forecast")
    logger.info("Starting forecast pipeline...")
    
    series_id = _get_env_var("SERIES_ID")
    forecast_model = _get_env_var("FORECAST_MODEL", "baseline")
    forecast_horizon = int(_get_env_var("FORECAST_HORIZON", "12"))
    forecast_frequency = _get_env_var("FORECAST_FREQUENCY", "W")
    
    if not series_id:
        logger.warning("SERIES_ID not set, skipping forecast pipeline")
        return None
    
    try:
        state = run_chat_graph(
            message=f"Forecast {series_id} for {forecast_horizon} {forecast_frequency}",
            series_id=series_id,
            horizon=forecast_horizon,
            frequency=forecast_frequency,
            model=forecast_model
        )
        
        if state.errors:
            logger.error(f"Forecast errors: {state.errors}")
            return {
                "status": "error",
                "errors": state.errors,
                "series_id": series_id
            }
        
        return {
            "status": "success",
            "summary": state.response_text,
            "forecast": state.ml_result,
            "viz": state.viz_result,
            "metadata": {
                "model_used": state.model_choice,
                "series_id": series_id,
                "horizon": forecast_horizon,
                "frequency": forecast_frequency,
                "graph_architecture": "v2.0"
            }
        }
    
    except Exception as e:
        logger.exception(f"Forecast pipeline failed: {e}")
        return {
            "status": "error",
            "error": str(e),
            "series_id": series_id
        }


def run_training_pipeline() -> Optional[Dict]:
    """Run model training pipeline using training graph."""
    from src.main.app.graphs_orchestration.nodes.training_graph import run_training_graph
    from src.main.app.utils.utils import get_logger
    
    logger = get_logger("middleware.training")
    logger.info("Starting training pipeline...")
    
    # Read training config from env
    model_type = _get_env_var("TRAIN_MODEL")
    series_id = _get_env_var("TRAIN_SERIES_ID")
    frequency = _get_env_var("TRAIN_FREQUENCY")
    csv_path = _get_env_var("TRAIN_CSV_PATH")
    mapping = _parse_json_env("TRAIN_MAPPING_JSON")
    config = _parse_json_env("TRAIN_CONFIG_JSON")
    use_demo_data = _get_env_var("TRAIN_USE_DEMO_DATA", "true").lower() == "true"
    
    if not model_type:
        logger.warning("TRAIN_MODEL not set, skipping training pipeline")
        return None
    
    if use_demo_data and not series_id:
        logger.error("TRAIN_SERIES_ID required when TRAIN_USE_DEMO_DATA=true")
        return {
            "status": "error",
            "error": "TRAIN_SERIES_ID required when using demo data"
        }
    
    if not use_demo_data and (not csv_path or not mapping):
        logger.error("TRAIN_CSV_PATH and TRAIN_MAPPING_JSON required when TRAIN_USE_DEMO_DATA=false")
        return {
            "status": "error",
            "error": "TRAIN_CSV_PATH and TRAIN_MAPPING_JSON required for custom data"
        }
    
    try:
        logger.info(f"Training {model_type} model...")
        
        # Run training graph
        state = run_training_graph(
            model_id=model_type,
            series_id=series_id,
            frequency=frequency or "W",
            csv_path=csv_path,
            mapping=mapping,
            training_config=config or {},
            use_demo_data=use_demo_data
        )
        
        if state.errors:
            logger.error(f"Training errors: {state.errors}")
            return {
                "status": "error",
                "errors": state.errors,
                "model": model_type
            }
        
        logger.info(f"Training complete: artifact_id={state.artifact_id}")
        
        return {
            "status": "success",
            "artifact_id": state.artifact_id,
            "model_id": state.model_id,
            "metadata": state.model_metadata
        }
        
    except Exception as e:
        logger.exception(f"Training pipeline failed: {e}")
        return {
            "status": "error",
            "error": str(e),
            "model": model_type
        }


def run_mmm_pipeline() -> Optional[Dict]:
    """Run MMM pipeline using ML/DS graph."""
    from src.main.app.graphs_orchestration.nodes.ml_ds_graph import run_ml_ds_graph
    from src.main.app.graphs_orchestration.nodes.viz_graph import run_viz_graph
    from src.main.app.utils.utils import get_logger
    
    logger = get_logger("middleware.mmm")
    logger.info("Starting MMM pipeline...")
    
    mmm_csv_path = _get_env_var("MMM_CSV_PATH")
    mmm_mapping = _parse_json_env("MMM_MAPPING_JSON")
    mmm_config = _parse_json_env("MMM_CONFIG_JSON")
    
    if not mmm_csv_path:
        logger.warning("MMM_CSV_PATH not set, skipping MMM pipeline")
        return None
    
    if not mmm_mapping:
        error_msg = (
            "MMM_MAPPING_JSON is required for MMM pipeline. "
            'Example: \'{"date":"Week","kpi":"Revenue","channels":{"google":{"spend":"Google_Spend"}},"controls":[]}\''
        )
        logger.error(error_msg)
        return {
            "status": "error",
            "error": error_msg,
            "csv_path": mmm_csv_path
        }
    
    try:
        # Run ML/DS graph
        logger.info(f"Loading MMM data from {mmm_csv_path}")
        ml_state = run_ml_ds_graph(
            csv_path=mmm_csv_path,
            mapping=mmm_mapping,
            model_config=mmm_config or {}
        )
        
        if ml_state.errors:
            logger.error(f"MMM errors: {ml_state.errors}")
            return {
                "status": "error",
                "errors": ml_state.errors,
                "csv_path": mmm_csv_path
            }
        
        # Run visualization graph
        logger.info("Generating MMM visualization...")
        viz_state = run_viz_graph(
            data_type="mmm",
            mmm_data=ml_state.mmm_output,
            series_id=ml_state.dataset_id
        )
        
        summary = _generate_mmm_summary(ml_state.mmm_output)
        
        return {
            "status": "success",
            "summary": summary,
            "mmm": ml_state.mmm_output,
            "viz": {"plotly_spec": viz_state.plotly_spec},
            "metadata": {
                "dataset_id": ml_state.dataset_id,
                "channels": ml_state.dataset_meta.get("channels", []),
                "rows": ml_state.dataset_meta.get("rows", 0),
                "model": "meridian",
                "graph_architecture": "v2.0"
            }
        }
    
    except Exception as e:
        logger.exception(f"MMM pipeline failed: {e}")
        return {
            "status": "error",
            "error": str(e),
            "csv_path": mmm_csv_path
        }


def run_middleware():
    """Execute middleware mode - run pipelines and output JSON."""
    from src.main.app.utils.utils import get_logger
    
    print("=" * 60)
    print("🔬 HELIX FORECASTING - MIDDLEWARE MODE")
    print("=" * 60)
    print("Running local pipelines (no HTTP required)...")
    print("Graph Architecture: v2.0")
    print("=" * 60)
    
    logger = get_logger("middleware")
    
    # Check if this is a training run
    train_model = _get_env_var("TRAIN_MODEL")
    
    if train_model:
        # Training mode
        print("🎓 MODE: TRAINING")
        print("=" * 60)
        logger.info("Running in TRAINING mode")
        
        try:
            start_time = time.perf_counter()
            started_at = datetime.utcnow().isoformat()
            
            run_id = _get_env_var("RUN_ID") or datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            logger.info(f"Starting training run: {run_id}")
            
            # Run training pipeline
            training_result = run_training_pipeline()
            
            # Calculate metrics
            end_time = time.perf_counter()
            finished_at = datetime.utcnow().isoformat()
            latency_ms = (end_time - start_time) * 1000
            
            # Prepare output
            output_dir = Path(_get_env_var("OUTPUT_DIR", "runs"))
            output_dir.mkdir(parents=True, exist_ok=True)
            output_file = output_dir / f"training_{run_id}.json"
            
            result = {
                "run_id": run_id,
                "mode": "middleware-training",
                "training": training_result,
                "metadata": {
                    "started_at": started_at,
                    "finished_at": finished_at,
                    "latency_ms": latency_ms,
                    "output_file": str(output_file),
                    "graph_architecture": "v2.0",
                    "env_config": {
                        "TRAIN_MODEL": train_model,
                        "TRAIN_SERIES_ID": _get_env_var("TRAIN_SERIES_ID"),
                        "TRAIN_FREQUENCY": _get_env_var("TRAIN_FREQUENCY"),
                        "TRAIN_CSV_PATH": _get_env_var("TRAIN_CSV_PATH"),
                        "TRAIN_USE_DEMO_DATA": _get_env_var("TRAIN_USE_DEMO_DATA", "true"),
                    }
                }
            }
            
            # Save to file
            with open(output_file, "w") as f:
                json.dump(result, f, indent=2, default=str)
            
            logger.info(f"Training run complete: {output_file}")
            
            # Print to stdout
            print("\n" + "=" * 60)
            print("🎓 TRAINING OUTPUT")
            print("=" * 60)
            print(json.dumps(result, indent=2, default=str))
            
            print("\n" + "=" * 60)
            print(f"✅ Training results saved to: {output_file}")
            if training_result and training_result.get("artifact_id"):
                print(f"✅ Artifact ID: {training_result['artifact_id']}")
                print(f"✅ Location: {training_result.get('metadata', {}).get('artifact_location', 'N/A')}")
            print("=" * 60)
            
            sys.exit(0)
            
        except Exception as e:
            print(f"\n❌ TRAINING ERROR: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc()
            sys.exit(1)
    
    # Regular forecast/MMM mode
    try:
        start_time = time.perf_counter()
        started_at = datetime.utcnow().isoformat()
        
        # Generate run ID
        run_id = _get_env_var("RUN_ID")
        if not run_id:
            run_id = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        
        logger.info(f"Starting middleware run: {run_id}")
        
        # Run pipelines
        forecast_result = run_forecast_pipeline()
        mmm_result = run_mmm_pipeline()
        
        # Calculate metrics
        end_time = time.perf_counter()
        finished_at = datetime.utcnow().isoformat()
        latency_ms = (end_time - start_time) * 1000
        
        # Prepare output directory
        output_dir = Path(_get_env_var("OUTPUT_DIR", "runs"))
        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / f"{run_id}.json"
        
        # Build combined result
        result = {
            "run_id": run_id,
            "mode": "middleware",
            "forecast": forecast_result,
            "mmm": mmm_result,
            "metadata": {
                "started_at": started_at,
                "finished_at": finished_at,
                "latency_ms": latency_ms,
                "output_file": str(output_file),
                "graph_architecture": "v2.0",
                "env_config": {
                    "SERIES_ID": _get_env_var("SERIES_ID"),
                    "FORECAST_MODEL": _get_env_var("FORECAST_MODEL", "baseline"),
                    "FORECAST_HORIZON": _get_env_var("FORECAST_HORIZON", "12"),
                    "FORECAST_FREQUENCY": _get_env_var("FORECAST_FREQUENCY", "W"),
                    "MMM_CSV_PATH": _get_env_var("MMM_CSV_PATH"),
                    "OUTPUT_DIR": str(output_dir)
                }
            }
        }
        
        # Save to file
        with open(output_file, "w") as f:
            json.dump(result, f, indent=2, default=str)
        
        logger.info(f"Middleware run complete: {output_file}")
        
        # Print to stdout
        print("\n" + "=" * 60)
        print("📊 COMBINED OUTPUT")
        print("=" * 60)
        print(json.dumps(result, indent=2, default=str))
        
        print("\n" + "=" * 60)
        print(f"✅ Results saved to: {output_file}")
        print("=" * 60)
        
        sys.exit(0)
    
    except Exception as e:
        print(f"\n❌ ERROR: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


# ============================================================================
# Main Entry Point
# ============================================================================

if __name__ == "__main__":
    if APP_MODE == "microservice":
        run_microservice()
    elif APP_MODE == "middleware":
        run_middleware()
    else:
        print(f"ERROR: Unknown mode: {APP_MODE}", file=sys.stderr)
        sys.exit(1)
