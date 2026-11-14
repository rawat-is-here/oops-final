@echo off
setlocal
cd /d "%~dp0"

if not exist bin mkdir bin

echo ========================================================
echo   Compiling R-CHER C++ Native Backend (All 5 Phases)
echo ========================================================

set GXX=C:\MinGW\bin\g++.exe
set CXXFLAGS=-O3 -std=c++14 -Wall -Wno-unknown-pragmas
set INCLUDES=-Iinclude
set LIBS=-lws2_32 -lwininet -lole32 -loleaut32 -lpsapi -luser32 -lshell32 -lgdi32
set SOURCES=src\sqlite3.o src\AudioEngine.cpp src\OsEngine.cpp src\InputEngine.cpp src\MemoryEngine.cpp src\SpeechSynthesizer.cpp src\BrowserAutomation.cpp src\HudWindow.cpp src\HttpClient.cpp src\Brain.cpp src\IpcServer.cpp src\SelfEvolution.cpp src\JarvisCore.cpp

echo [1/2] Building standalone jarvis_core.exe...
%GXX% %CXXFLAGS% %INCLUDES% %SOURCES% src\main.cpp -o bin\jarvis_core.exe %LIBS%
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Compilation of jarvis_core.exe failed!
    exit /b %ERRORLEVEL%
)

echo [2/2] Building shared library jarvis_core.dll...
%GXX% %CXXFLAGS% -shared -DBUILDING_JARVIS_DLL %INCLUDES% %SOURCES% -o bin\jarvis_core.dll %LIBS%
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Compilation of jarvis_core.dll failed!
    exit /b %ERRORLEVEL%
)

echo.
echo [SUCCESS] Built bin\jarvis_core.exe and bin\jarvis_core.dll successfully!
echo ========================================================
