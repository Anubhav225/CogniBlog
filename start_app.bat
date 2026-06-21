@echo off
REM ============================================================
REM BlogBoard (Streamlit Edition) - Windows Launcher
REM Run this any time you want to start the app (after setup.bat).
REM ============================================================

if not exist ".venv\Scripts\activate.bat" (
    echo.
    echo ERROR: Virtual environment not found.
    echo Please run setup.bat first.
    pause
    exit /b 1
)

call .venv\Scripts\activate.bat
streamlit run app.py
pause
