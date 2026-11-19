"""
JARVIS Configuration Settings
"""
import os
from pathlib import Path

# Base Paths
BASE_DIR = Path(__file__).resolve().parent.parent
WORKSPACE_DIR = BASE_DIR.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# Database
DB_PATH = DATA_DIR / "jarvis.db"

# Audio Settings
AUDIO_SAMPLE_RATE = 16000
AUDIO_CHANNELS = 1
SILENCE_THRESHOLD = 80   # RMS threshold (calibrated for laptop/desktop microphones)
SILENCE_DURATION = 1.3   # Natural conversational pause hangover before triggering end-of-speech
MAX_RECORDING_SECONDS = 15.0

# Voice Output Settings
TTS_RATE = 1  # SAPI Rate (-10 to 10)
TTS_VOLUME = 100  # 0 to 100
VOICE_LANGUAGE = "en"

# Security Defaults
DEFAULT_SECURITY_LEVEL = 3  # Level 3: Modification (File/Folder creation within authorized paths)
EMERGENCY_STOP_KEY = "<ctrl>+<alt>+s"

# HUD Auto-Vanish / Inactivity Timeout (Seconds of inactivity before HUD vanishes to background)
HUD_INACTIVITY_TIMEOUT_SECONDS = 120.0  # 2 minutes

# Primary User Directories (OneDrive prioritized if active)
ONEDRIVE_DIR = Path.home() / "OneDrive"
DESKTOP_DIR = (ONEDRIVE_DIR / "Desktop") if (ONEDRIVE_DIR / "Desktop").exists() else (Path.home() / "Desktop")
DOCUMENTS_DIR = (ONEDRIVE_DIR / "Documents") if (ONEDRIVE_DIR / "Documents").exists() else (Path.home() / "Documents")
DOWNLOADS_DIR = Path.home() / "Downloads"

# System Drives on Laptop (e.g. C:\, D:\, E:\)
import string
SYSTEM_DRIVES = [f"{d}:\\" for d in string.ascii_uppercase if os.path.exists(f"{d}:\\")]

# Authorized Directories Whitelist (Read/Write sandbox boundaries across all laptop drives)
AUTHORIZED_DIRECTORIES = list(dict.fromkeys([
    str(DESKTOP_DIR),
    str(DOCUMENTS_DIR),
    str(DOWNLOADS_DIR),
    str(WORKSPACE_DIR),
    str(Path.home() / "Desktop"),
    str(Path.home() / "Documents"),
] + SYSTEM_DRIVES))

# Protected Processes that cannot be closed by JARVIS in automated cleanups
PROTECTED_PROCESSES = [
    "explorer.exe",
    "python.exe",
    "pythonw.exe",
    "jarvis_core.exe",
    "code.exe",
    "antigravity.exe",
    "windowsterminal.exe",
    "cmd.exe",
    "powershell.exe",
    "System",
    "svchost.exe",
    "csrss.exe",
    "services.exe",
    "lsass.exe",
    "smss.exe",
    "wininit.exe",
    "winlogon.exe",
    "dwm.exe",
    "Taskmgr.exe"
]

# Chrome Executable Paths
CHROME_PATHS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe")
]

# VS Code Executable Paths
VSCODE_PATHS = [
    os.path.expandvars(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\bin\code.cmd"),
    os.path.expandvars(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe"),
    r"C:\Program Files\Microsoft VS Code\bin\code.cmd",
    r"C:\Program Files\Microsoft VS Code\Code.exe"
]
