#!/bin/bash
# ============================================================================
# Helix Forecasting - Middleware Runner
# ============================================================================
# This script runs the application in middleware mode with preconfigured
# environment variables for both Forecast and MMM pipelines.
# ============================================================================

set -e  # Exit on error

# ============================================================================
# Activate Virtual Environment
# ============================================================================

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Check if virtual environment exists and activate it
if [ -d "$SCRIPT_DIR/.venv" ]; then
    echo "🔧 Activating virtual environment..."
    source "$SCRIPT_DIR/.venv/bin/activate"
elif [ -d "$SCRIPT_DIR/venv" ]; then
    echo "🔧 Activating virtual environment..."
    source "$SCRIPT_DIR/venv/bin/activate"
else
    echo "⚠️  Warning: Virtual environment not found at .venv or venv"
    echo "   Make sure dependencies are installed in your current environment"
    echo ""
fi

# ============================================================================
# Configuration Options
# ============================================================================

# Choose what to run: "forecast", "mmm", or "both"
RUN_MODE="${1:-both}"

# ============================================================================
# Common Settings
# ============================================================================
export APP_MODE="middleware"
export OUTPUT_DIR="runs"

# Generate run ID with timestamp
export RUN_ID=$(date +"%Y%m%d_%H%M%S")

# ============================================================================
# Forecast Pipeline Settings
# ============================================================================
export SERIES_ID="product_b_weekly"
export FORECAST_MODEL="baseline"        # Options: baseline, meridian, robyn
export FORECAST_HORIZON="12"
export FORECAST_FREQUENCY="W"           # D=Daily, W=Weekly, M=Monthly

# ============================================================================
# MMM Pipeline Settings
# ============================================================================
export MMM_CSV_PATH="app/data/geo_all_channels.csv"

# MMM Mapping JSON - maps CSV columns to MMM requirements
export MMM_MAPPING_JSON='{
  "date": "time",
  "kpi": "conversions",
  "channels": {
    "Channel0": {
      "spend": "Channel0_spend",
      "impression": "Channel0_impression"
    },
    "Channel1": {
      "spend": "Channel1_spend",
      "impression": "Channel1_impression"
    },
    "Channel2": {
      "spend": "Channel2_spend",
      "impression": "Channel2_impression"
    },
    "Channel3": {
      "spend": "Channel3_spend",
      "impression": "Channel3_impression"
    },
    "Channel4": {
      "spend": "Channel4_spend",
      "impression": "Channel4_impression"
    }
  },
  "controls": ["competitor_sales_control", "sentiment_score_control", "Promo"],
  "geo": "geo"
}'

# MMM Configuration JSON (optional)
export MMM_CONFIG_JSON='{
  "roi_calibration": null,
  "prior_distribution": "normal",
  "max_iter": 1000,
  "seed": 42
}'

# ============================================================================
# Override settings based on run mode
# ============================================================================

case "$RUN_MODE" in
  forecast)
    echo "🔬 Running FORECAST pipeline only..."
    unset MMM_CSV_PATH
    unset MMM_MAPPING_JSON
    unset MMM_CONFIG_JSON
    ;;
  mmm)
    echo "📊 Running MMM pipeline only..."
    unset SERIES_ID
    ;;
  both)
    echo "🚀 Running BOTH pipelines (Forecast + MMM)..."
    ;;
  *)
    echo "❌ Error: Unknown run mode '$RUN_MODE'"
    echo "Usage: $0 [forecast|mmm|both]"
    echo ""
    echo "Examples:"
    echo "  $0 forecast    # Run forecast only"
    echo "  $0 mmm         # Run MMM only"
    echo "  $0 both        # Run both pipelines (default)"
    exit 1
    ;;
esac

# ============================================================================
# Display Configuration
# ============================================================================

echo "============================================================"
echo "🔬 HELIX FORECASTING - MIDDLEWARE RUNNER"
echo "============================================================"
echo "Run ID:       $RUN_ID"
echo "Mode:         $RUN_MODE"
echo "Output Dir:   $OUTPUT_DIR"
echo ""

if [ -n "$SERIES_ID" ]; then
  echo "📈 Forecast Settings:"
  echo "  Series:     $SERIES_ID"
  echo "  Model:      $FORECAST_MODEL"
  echo "  Horizon:    $FORECAST_HORIZON"
  echo "  Frequency:  $FORECAST_FREQUENCY"
  echo ""
fi

if [ -n "$MMM_CSV_PATH" ]; then
  echo "📊 MMM Settings:"
  echo "  CSV Path:   $MMM_CSV_PATH"
  echo "  KPI:        conversions"
  echo "  Channels:   5 (Channel0-4)"
  echo "  Controls:   3 (competitor_sales, sentiment, Promo)"
  echo ""
fi

echo "============================================================"
echo ""

# ============================================================================
# Run the application
# ============================================================================

# Use python3 if python is not available
if command -v python3 &> /dev/null; then
    PYTHON_CMD=python3
elif command -v python &> /dev/null; then
    PYTHON_CMD=python
else
    echo "❌ Error: Python not found. Please install Python 3."
    exit 1
fi

$PYTHON_CMD app/main.py

# ============================================================================
# Show results location
# ============================================================================

echo ""
echo "============================================================"
echo "✅ Middleware run complete!"
echo "============================================================"
echo "Results saved to: $OUTPUT_DIR/$RUN_ID.json"
echo ""
echo "To view results:"
echo "  cat $OUTPUT_DIR/$RUN_ID.json"
echo "  cat $OUTPUT_DIR/$RUN_ID.json | jq  # (if jq is installed)"
echo "============================================================"
