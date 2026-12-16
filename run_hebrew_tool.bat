@echo off
REM ============================================================
REM  Hebrew Diachronic Tool - one-click launcher (Windows)
REM  Place this file in the same folder as app.py and corpora.py
REM ============================================================
cd /d "%~dp0"

echo.
echo === Biblical Hebrew Research Tool ===
echo.

REM --- 1. Check Python is available ---
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python was not found on your PATH.
    echo Install Python 3.11 or 3.12 from python.org and tick
    echo "Add Python to PATH" during setup, then run this file again.
    pause
    exit /b 1
)

REM --- 2. Create a local virtual environment on first run ---
if not exist ".venv\" (
    echo First run: creating a local environment ^(.venv^)...
    python -m venv .venv
)

call .venv\Scripts\activate.bat

REM --- 3. Install / update dependencies ---
echo Checking dependencies ^(streamlit, text-fabric, plotly, pandas^)...
python -m pip install --upgrade pip >nul
python -m pip install -r requirements.txt

REM --- 4. Ensure the BHSA dataset is present (first run downloads ~1 GB) ---
echo Ensuring the ETCBC/BHSA dataset is available ^(first run downloads ~1 GB^)...
python -c "from tf.app import use; use('etcbc/bhsa', silent='deep')"

REM --- 5. Launch the app ---
echo.
echo Launching the app in your browser...
echo (To stop it later, close this window or press Ctrl+C.)
echo.
streamlit run app.py

pause
