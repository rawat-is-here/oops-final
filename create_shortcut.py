import os
import sys

def make_shortcut():
    desktop = None
    try:
        import win32com.client
        wscript = win32com.client.Dispatch("WScript.Shell")
        desktop = wscript.SpecialFolders("Desktop")
        script_dir = os.path.dirname(os.path.abspath(__file__))
        lnk_path = os.path.join(desktop, "R-CHER.lnk")
        s = wscript.CreateShortcut(lnk_path)
        s.TargetPath = os.path.join(script_dir, "run_rcher.vbs")
        s.WorkingDirectory = script_dir
        ico = os.path.join(script_dir, "jarvis", "assets", "rcher.ico")
        if os.path.exists(ico):
            s.IconLocation = ico
        s.Description = "R-CHER Autonomous Desktop Companion AI"
        s.Save()
        print(f"[SUCCESS] Desktop Shortcut created at: {lnk_path}")
        return True
    except Exception as e:
        print(f"[Shortcut Warning] {e}")
        return False

if __name__ == "__main__":
    make_shortcut()
