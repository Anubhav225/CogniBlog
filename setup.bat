@echo off
REM ============================================================
REM BlogBoard (Streamlit Edition) - Windows Setup Script
REM Run this ONCE from the project root in Command Prompt.
REM ============================================================

echo.
echo === Step 1/3: Creating virtual environment (.venv) ===
python -m venv .venv
if errorlevel 1 (
    echo.
    echo ERROR: Could not create the virtual environment.
    echo Make sure Python 3.10+ is installed and added to PATH.
    echo Download it from https://www.python.org/downloads/
    pause
    exit /b 1
)

echo.
echo === Step 2/3: Activating virtual environment ===
call .venv\Scripts\activate.bat

echo.
echo === Step 3/3: Installing dependencies ===
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo ERROR: Dependency installation failed. See the error above.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo  Setup complete!
echo.
echo  Next steps:
echo    1. Copy .env.example to .env
echo    2. Open .env and paste your GROQ_API_KEY
echo    3. Run start_app.bat (or: streamlit run app.py)
echo ============================================================
pause
