@echo off
title R-CHER Setup and Installer
color 0B

echo ======================================================================
echo    R-CHER: Reliable Companion Handling Everyday Requests
echo    Automated System Prerequisite Installer and Desktop Setup
echo ======================================================================
echo.

cd /d "%~dp0"

:: -----------------------------------------------------------------------
:: Step 1: Detect Python Installation
:: -----------------------------------------------------------------------
echo [*] Step 1: Checking Python installation...
set PY_CMD=

python --version >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    set PY_CMD=python
    goto :PYTHON_FOUND
)

py --version >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    set PY_CMD=py
    goto :PYTHON_FOUND
)

echo.
echo ======================================================================
echo  [ERROR] Python is not installed or not in your system PATH!
echo.
echo  Please install Python 3.10, 3.11, or 3.12:
echo  https://www.python.org/downloads/
echo.
echo  IMPORTANT: During Python installation, make sure to check:
echo  [x] "Add python.exe to PATH"
echo ======================================================================
echo.
set /p OPEN_PY="Open python.org download page in your browser now? (Y/N): "
if /i "%OPEN_PY%"=="Y" start https://www.python.org/downloads/
echo Press any key to exit.
pause >nul
exit /b 1

:PYTHON_FOUND
for /f "tokens=*" %%v in ('%PY_CMD% --version 2^>^&1') do echo [OK] Found %%v

:: -----------------------------------------------------------------------
:: Step 2: Create Desktop Shortcut Immediately
:: -----------------------------------------------------------------------
echo.
echo [*] Step 2: Creating Desktop Shortcut...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0create_shortcut.ps1"
if %ERRORLEVEL% NEQ 0 (
    %PY_CMD% "%~dp0create_shortcut.py"
)

:: -----------------------------------------------------------------------
:: Step 3: Environment Configuration (.env)
:: -----------------------------------------------------------------------
echo.
echo [*] Step 3: Verifying configuration (.env)...
if not exist "%~dp0.env" (
    if exist "%~dp0.env.example" (
        copy "%~dp0.env.example" "%~dp0.env" >nul
        echo [OK] Created .env configuration from template.
    ) else (
        echo GROQ_API_KEY=> "%~dp0.env"
        echo [OK] Created blank .env file.
    )
) else (
    echo [OK] Configuration file .env found.
)

:: -----------------------------------------------------------------------
:: Step 4: Check if dependencies are already installed
:: -----------------------------------------------------------------------
echo.
echo [*] Step 4: Checking dependencies and libraries...

%PY_CMD% -c "import customtkinter, PIL, pynput, pyperclip, psutil, win32gui, uiautomation, sounddevice, scipy, numpy, groq, dotenv; print('ALL_INSTALLED')" 2>nul | findstr /C:"ALL_INSTALLED" >nul
if %ERRORLEVEL% EQU 0 (
    echo [OK] All core libraries are already installed in your Python environment.
    goto :INSTALL_COMPLETE
)

echo [*] Installing missing packages...
%PY_CMD% -m pip install --upgrade pip --quiet
%PY_CMD% -m pip install -r "%~dp0requirements.txt"
if %ERRORLEVEL% NEQ 0 (
    echo [WARNING] Retrying core packages...
    %PY_CMD% -m pip install customtkinter pillow pywin32 uiautomation pynput pyperclip psutil sounddevice scipy numpy speechrecognition groq python-dotenv requests
)

:INSTALL_COMPLETE
echo.
echo ======================================================================
echo    [SUCCESS] R-CHER INSTALLATION IS COMPLETE!
echo.
echo    A purple "R-CHER" icon has been created on your Desktop.
echo    You can now launch R-CHER anytime by double-clicking it!
echo ======================================================================
echo.

set /p LAUNCH_NOW="Launch R-CHER right now? (Y/N) [Default: Y]: "
if "%LAUNCH_NOW%"=="" set LAUNCH_NOW=Y
if /i "%LAUNCH_NOW%"=="Y" (
    echo [*] Starting R-CHER...
    start "" wscript "%~dp0run_rcher.vbs"
)

echo.
echo Installation finished. Press any key to close this window.
pause >nul
exit /b 0
