@echo off
title JARVIS STABLE v11
color 0a

echo ==============================================
echo   JARVIS STABLE V11 - MULTI-STEP EDITION
echo ==============================================
echo.
echo Starting... Say "Jarvis" to activate.
echo Press Ctrl+C in this window to shut down.
echo.

cd /d "%~dp0"
python main.py

echo.
echo [OFFLINE] JARVIS has shut down.
pause
