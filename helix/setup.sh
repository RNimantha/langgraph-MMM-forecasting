#!/bin/bash
# ============================================================================
# Helix Forecasting - Setup Script
# ============================================================================
# Run this once to setup the environment
# ============================================================================

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

echo "============================================================"
echo "🔧 HELIX FORECASTING - SETUP"
echo "============================================================"

# Create virtual environment
if [ ! -d "$SCRIPT_DIR/.venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv "$SCRIPT_DIR/.venv"
    echo "✓ Virtual environment created"
else
    echo "✓ Virtual environment already exists"
fi

# Activate
echo "Activating virtual environment..."
source "$SCRIPT_DIR/.venv/bin/activate"

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip -q

# Install dependencies
echo "Installing dependencies..."
pip3 install -r "$SCRIPT_DIR/requirements.txt"

echo "============================================================"
echo "✅ SETUP COMPLETE!"
echo "============================================================"
echo ""
echo "To run the application:"
echo "  cd helix"
echo "  ./run.sh"
echo ""
echo "Or manually:"
echo "  cd helix"
echo "  source .venv/bin/activate"
echo "  python src/main/app/main.py"
echo "============================================================"
