@echo off
title JARVIS OFFLINE SYSTEM
color 0b

echo ==============================================
echo   JARVIS OFFLINE SYSTEM - INITIALIZING...
echo ==============================================

:: Navigate to JARVIS core
cd /d "%~dp0\JARVIS\JARVIS"

:: Activate virtual environment
if exist "%~dp0.venv\Scripts\activate.bat" (
    echo [INFO] Activating virtual environment...
    call .venv\Scripts\activate.bat
) else (
    echo [WARNING] Virtual environment not found
    echo [INFO] Create one with: python -m venv .venv
)

echo [1/2] Launching Local AI Backend (FastAPI - localhost only)...
start "JARVIS-API" /min uvicorn backend.main:app --host 127.0.0.1 --port 8000

echo [2/2] Launching Voice Core...
python main.py

pause
