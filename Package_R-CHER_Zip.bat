@echo off
setlocal
title R-CHER Zip Packager
color 0A
cd /d "%~dp0"

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0package_zip.ps1"

echo.
pause
