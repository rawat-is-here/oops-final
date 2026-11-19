@echo off
setlocal
cd /d "%~dp0"
title R-CHER Launcher

if exist "%~dp0.venv\Scripts\python.exe" (
    "%~dp0.venv\Scripts\python.exe" main.py %*
) else (
    python main.py %*
)

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] R-CHER exited with error code %ERRORLEVEL%.
    pause
)
