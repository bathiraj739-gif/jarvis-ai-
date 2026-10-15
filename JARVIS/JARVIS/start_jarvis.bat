@echo off
title JARVIS v8.0 - AI Assistant
color 0A

echo.
echo  ============================================================
echo     JARVIS v8.0 ^| Full OS Control AI Assistant
echo     Owner: Dhayalan
echo  ============================================================
echo.

:: Go to JARVIS folder (same folder as this .bat file)
cd /d "%~dp0"

:: Check for virtual environment and activate it
if exist "venv\Scripts\activate.bat" (
    echo  [OK] Activating virtual environment...
    call venv\Scripts\activate.bat
) else if exist ".venv\Scripts\activate.bat" (
    echo  [OK] Activating .venv...
    call .venv\Scripts\activate.bat
) else (
    echo  [OK] Using system Python...
)

:: Check Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo  [ERROR] Python not found! Install Python 3.10+ and try again.
    pause
    exit
)

echo  [OK] Python found.
echo.
echo  ============================================================
echo   Starting JARVIS... 
echo   Say "Jarvis" to activate once it is running.
echo  ============================================================
echo.

:: Start JARVIS
python main.py

:: If JARVIS exits or crashes, show message
echo.
echo  ============================================================
echo   JARVIS has stopped. Press any key to restart.
echo  ============================================================
pause
:: Restart automatically on crash
goto :eof
