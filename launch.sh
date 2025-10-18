#!/bin/bash
# Payroll Report Builder - Launch Script
# For macOS and Linux

echo "═══════════════════════════════════════════════════════"
echo "   Payroll Hours Report Builder - PyQt5 Edition"
echo "═══════════════════════════════════════════════════════"
echo

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Error: Python 3 is not installed."
    echo "Please install Python 3 from https://www.python.org/downloads/"
    exit 1
fi

echo "✓ Python 3 found: $(python3 --version)"
echo

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
    if [ $? -ne 0 ]; then
        echo "❌ Failed to create virtual environment"
        exit 1
    fi
    echo "✓ Virtual environment created"
    echo
fi

# Activate virtual environment
echo "🔄 Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "📦 Upgrading pip..."
pip install --upgrade pip -q

# Install/update dependencies
echo "📦 Installing dependencies..."
pip install -r requirements-pyqt.txt -q

if [ $? -ne 0 ]; then
    echo "❌ Failed to install dependencies"
    echo "Trying again with verbose output..."
    pip install -r requirements-pyqt.txt
    exit 1
fi

echo "✓ Dependencies installed"
echo

# Launch the application
echo "🚀 Launching Payroll Report Builder..."
echo "═══════════════════════════════════════════════════════"
echo

python run_gui_pyqt.py

# Deactivate virtual environment when done
deactivate