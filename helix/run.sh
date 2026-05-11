#!/bin/bash
# ============================================================================
# Helix Forecasting - Startup Script
# ============================================================================
# Starts the application in microservice or middleware mode
# ============================================================================

set -e  # Exit on error

# ============================================================================
# Configuration
# ============================================================================

# Get environment (default: dev)
APP_ENV="${APP_ENV:-dev}"

# Get mode (default: microservice)
APP_MODE="${APP_MODE:-microservice}"

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# ============================================================================
# Banner
# ============================================================================

echo "============================================================"
echo "🚀 HELIX FORECASTING - STARTUP"
echo "============================================================"
echo "Environment:  $APP_ENV"
echo "Mode:         $APP_MODE"
echo "Directory:    $SCRIPT_DIR"
echo "============================================================"

# ============================================================================
# Activate Virtual Environment
# ============================================================================

if [ -d "$SCRIPT_DIR/.venv" ]; then
    echo "🔧 Activating virtual environment (helix/.venv)..."
    source "$SCRIPT_DIR/.venv/bin/activate"
elif [ -d "$SCRIPT_DIR/../.venv" ]; then
    echo "⚠️  Warning: Using parent .venv (may not have dependencies)"
    echo "   Recommended: cd helix && python3 -m venv .venv && pip3 install -r requirements.txt"
    source "$SCRIPT_DIR/../.venv/bin/activate"
else
    echo "❌ Error: Virtual environment not found"
    echo "   Setup: cd helix && python3 -m venv .venv && source .venv/bin/activate && pip3 install -r requirements.txt"
    exit 1
fi

# ============================================================================
# Load Configuration
# ============================================================================

CONFIG_FILE="$SCRIPT_DIR/src/main/resources/$APP_ENV/config.json"

if [ -f "$CONFIG_FILE" ]; then
    echo "📝 Loading configuration from: $CONFIG_FILE"
    # Could load config values into env vars here if needed
else
    echo "⚠️  Warning: Config file not found: $CONFIG_FILE"
fi

# ============================================================================
# Export Environment Variables
# ============================================================================

export APP_MODE
export APP_ENV

# ============================================================================
# Determine Python Command
# ============================================================================

if command -v python3 &> /dev/null; then
    PYTHON_CMD=python3
elif command -v python &> /dev/null; then
    PYTHON_CMD=python
else
    echo "❌ Error: Python not found. Please install Python 3."
    exit 1
fi

# ============================================================================
# Run Application
# ============================================================================

echo ""
echo "🚀 Starting application..."
echo "============================================================"

cd "$SCRIPT_DIR"
$PYTHON_CMD src/main/app/main.py

# ============================================================================
# Exit
# ============================================================================

EXIT_CODE=$?

if [ $EXIT_CODE -eq 0 ]; then
    echo ""
    echo "============================================================"
    echo "✅ Application exited successfully"
    echo "============================================================"
else
    echo ""
    echo "============================================================"
    echo "❌ Application exited with error code: $EXIT_CODE"
    echo "============================================================"
fi

exit $EXIT_CODE
