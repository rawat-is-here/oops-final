"""
JARVIS Windows Startup Execution Manager:
Configures JARVIS (python main.py / JarvisHUD) to launch silently on laptop boot / user logon.
"""
import os
import sys
from pathlib import Path

STARTUP_DIR = Path(os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"))
WORKSPACE_DIR = Path(__file__).resolve().parent.parent.parent

def setup_autostart(enable: bool = True) -> bool:
    """Register or unregister JARVIS in the Windows Startup Folder."""
    vbs_startup_path = STARTUP_DIR / "JarvisAutoStart.vbs"
    if not enable:
        if vbs_startup_path.exists():
            vbs_startup_path.unlink()
        return False

    python_exe = sys.executable
    pythonw_exe = Path(python_exe).parent / "pythonw.exe"
    runner = str(pythonw_exe) if pythonw_exe.exists() else python_exe
    main_py = str(WORKSPACE_DIR / "main.py")

    vbs_content = (
        'Set WshShell = CreateObject("WScript.Shell")\r\n'
        f'WshShell.CurrentDirectory = "{WORKSPACE_DIR}"\r\n'
        f'WshShell.Run """{runner}"" ""{main_py}""", 0, False\r\n'
    )
    vbs_startup_path.write_text(vbs_content, encoding="utf-8")
    return True

def is_autostart_enabled() -> bool:
    """Check if the Windows startup launcher exists and is active."""
    return (STARTUP_DIR / "JarvisAutoStart.vbs").exists()

if __name__ == "__main__":
    setup_autostart(True)
    print(f"JARVIS Autostart Status: {'ENABLED' if is_autostart_enabled() else 'DISABLED'}")
