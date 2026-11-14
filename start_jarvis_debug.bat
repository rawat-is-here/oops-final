@echo off
title Launching R-CHER HUD (Debug Console)...
cd /d "%~dp0"

echo ========================================================
echo   Launching R-CHER Desktop HUD Interface
echo ========================================================
echo.
"C:\Python314\python.exe" "%~dp0main.py"
pause
