import os
import string
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
WORKSPACE_DIR = BASE_DIR.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

DB_PATH = DATA_DIR / "jarvis.db"

AUDIO_SAMPLE_RATE = 16000
AUDIO_CHANNELS = 1
SILENCE_THRESHOLD = 80
SILENCE_DURATION = 1.3
MAX_RECORDING_SECONDS = 15.0

TTS_RATE = 1
TTS_VOLUME = 100
VOICE_LANGUAGE = "en"

DEFAULT_SECURITY_LEVEL = 3
EMERGENCY_STOP_KEY = "<ctrl>+<alt>+s"
HUD_INACTIVITY_TIMEOUT_SECONDS = 120.0

ONEDRIVE_DIR = Path.home() / "OneDrive"
DESKTOP_DIR = (ONEDRIVE_DIR / "Desktop") if (ONEDRIVE_DIR / "Desktop").exists() else (Path.home() / "Desktop")
DOCUMENTS_DIR = (ONEDRIVE_DIR / "Documents") if (ONEDRIVE_DIR / "Documents").exists() else (Path.home() / "Documents")
DOWNLOADS_DIR = Path.home() / "Downloads"

SYSTEM_DRIVES = [f"{d}:\\" for d in string.ascii_uppercase if os.path.exists(f"{d}:\\")]

AUTHORIZED_DIRECTORIES = list(dict.fromkeys([
    str(DESKTOP_DIR),
    str(DOCUMENTS_DIR),
    str(DOWNLOADS_DIR),
    str(WORKSPACE_DIR),
    str(Path.home() / "Desktop"),
    str(Path.home() / "Documents"),
] + SYSTEM_DRIVES))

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

CHROME_PATHS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe")
]

VSCODE_PATHS = [
    os.path.expandvars(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\bin\code.cmd"),
    os.path.expandvars(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe"),
    r"C:\Program Files\Microsoft VS Code\bin\code.cmd",
    r"C:\Program Files\Microsoft VS Code\Code.exe"
]
