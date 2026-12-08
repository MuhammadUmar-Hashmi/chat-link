@echo off
title ChatLink Launcher
color 0A

echo.
echo  =======================================
echo   ChatLink - Starting...
echo  =======================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo  [ERROR] Python is not installed!
    echo.
    echo  Please install Python first:
    echo  1. Open Microsoft Store
    echo  2. Search "Python 3"
    echo  3. Click Install  (it is free)
    echo  4. Come back and double-click this file again
    echo.
    pause
    start https://www.python.org/downloads/
    exit /b 1
)

echo  Python found. Launching ChatLink...
echo.

REM Run from the client folder so imports work
cd /d "%~dp0"
python client.py

REM If it crashes, show the error
if %errorlevel% neq 0 (
    echo.
    echo  [ERROR] ChatLink closed with an error.
    echo  Screenshot this window and send it to your group.
    pause
)
