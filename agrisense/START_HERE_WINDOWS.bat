@echo off
cd /d "%~dp0"
echo ============================================
echo   AgriSense - first time setup
echo ============================================
python --version >nul 2>&1
if errorlevel 1 (
    echo Python not found. Install it from https://www.python.org/downloads/
    echo IMPORTANT: check "Add python.exe to PATH" during install.
    pause
    exit /b 1
)
echo Installing dependencies (this can take a minute)...
pip install -r requirements.txt
echo.
echo Starting AgriSense...
echo Once you see "Running on http://127.0.0.1:5000", open that link in your browser.
echo.
python app.py
pause
