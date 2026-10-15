@echo off
title JARVIS CORE SYSTEM
color 0a

echo ==============================================
echo   INITIALIZING JARVIS...
echo ==============================================

:: Navigate to the exact JARVIS folder
cd /d "%~dp0\JARVIS\JARVIS"

:: Activate virtual environment if it exists
if exist "%~dp0.venv\Scripts\activate.bat" (
    echo [INFO] Activating virtual environment...
    call .venv\Scripts\activate.bat
) else (
    echo [WARNING] Virtual environment not found at .venv
    echo [INFO] Make sure to create it with: python -m venv .venv
)

:: Check for .env file
if exist "%~dp0.env" (
    echo [INFO] .env file loaded
) else (
    echo [WARNING] .env file not found. Copy .env.example to .env and configure DB settings
)

:: Run the FastAPI backend with proper host binding for LAN access
echo [INFO] Starting JARVIS backend on 0.0.0.0:8000...
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload

pause
