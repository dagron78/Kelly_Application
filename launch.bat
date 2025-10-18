@echo off
REM Payroll Report Builder - Launch Script
REM For Windows

echo ═══════════════════════════════════════════════════════
echo    Payroll Hours Report Builder - PyQt5 Edition
echo ═══════════════════════════════════════════════════════
echo.

REM Change to script directory
cd /d "%~dp0"

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Error: Python is not installed.
    echo Please install Python from https://www.python.org/downloads/
    pause
    exit /b 1
)

echo ✓ Python found
python --version
echo.

REM Check if virtual environment exists
if not exist "venv\" (
    echo 📦 Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo ❌ Failed to create virtual environment
        pause
        exit /b 1
    )
    echo ✓ Virtual environment created
    echo.
)

REM Activate virtual environment
echo 🔄 Activating virtual environment...
call venv\Scripts\activate.bat

REM Upgrade pip
echo 📦 Upgrading pip...
python -m pip install --upgrade pip -q

REM Install/update dependencies
echo 📦 Installing dependencies...
pip install -r requirements-pyqt.txt -q

if errorlevel 1 (
    echo ❌ Failed to install dependencies
    echo Trying again with verbose output...
    pip install -r requirements-pyqt.txt
    pause
    exit /b 1
)

echo ✓ Dependencies installed
echo.

REM Launch the application
echo 🚀 Launching Payroll Report Builder...
echo ═══════════════════════════════════════════════════════
echo.

python run_gui_pyqt.py

REM Deactivate virtual environment when done
call venv\Scripts\deactivate.bat