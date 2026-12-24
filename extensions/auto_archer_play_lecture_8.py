import subprocess
import sys
import os

def main():
    try:
        # Attempt to open Archer app and play Lecture 8
        # First, try to find and launch the Archer application
        archer_paths = [
            r"C:\Program Files\Archer\Archer.exe",
            r"C:\Program Files (x86)\Archer\Archer.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\Archer\Archer.exe"),
            os.path.expandvars(r"%APPDATA%\Archer\Archer.exe"),
        ]
        
        archer_exe = None
        for path in archer_paths:
            if os.path.exists(path):
                archer_exe = path
                break
        
        if archer_exe:
            # Launch Archer
            subprocess.Popen([archer_exe])
            import time
            time.sleep(3)
            
            # Now try to use keyboard shortcuts or UI automation to navigate to Lecture 8
            # Use pyautogui to simulate navigation
            try:
                import pyautogui
                import time
                
                # Wait for app to load
                time.sleep(2)
                
                # Try to navigate to Lecture 8 using keyboard
                # Common patterns: arrow keys, number keys, or search
                # First, try pressing keys to navigate
                pyautogui.press('tab')
                time.sleep(0.5)
                
                # Try to find lecture 8 - might need to scroll or use search
                # Let's try typing "lecture 8" or "8"
                pyautogui.typewrite(['8'], interval=0.1)
                time.sleep(0.5)
                pyautogui.press('enter')
                
                print("Archer launched and navigation to Lecture 8 attempted.")
                
            except ImportError:
                print("Archer launched. Please manually navigate to Lecture 8.")
        else:
            # Try to open Archer via start menu or search
            try:
                subprocess.Popen(['powershell', '-Command', 'Start-Process "archer"'], shell=True)
                import time
                time.sleep(3)
                print("Archer launch attempted via Start menu. Please navigate to Lecture 8.")
            except Exception as e:
                print(f"Could not launch Archer: {e}")
                
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()