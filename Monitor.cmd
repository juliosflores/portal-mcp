@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Ambiente ausente. Execute uv sync --frozen --no-build nesta pasta.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" monitor.py
if errorlevel 1 pause
