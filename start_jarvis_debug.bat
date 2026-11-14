@echo off
title Launching JARVIS HUD (Debug Console)...
cd /d "%~dp0"

echo ========================================================
echo   Launching JARVIS Desktop HUD Interface
echo ========================================================
echo.
"C:\Python314\python.exe" "%~dp0main.py"
pause
