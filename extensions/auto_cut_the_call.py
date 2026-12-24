import subprocess
import sys
import time

def execute_command(cmd):
    try:
        subprocess.run(cmd, shell=True, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return True
    except Exception as e:
        print(f"Error executing command: {e}")
        return False

def main():
    print("Attempting to end the active call...")
    
    # Method 1: Try to close the active window (common for Teams, Zoom, etc.)
    # This is a generic approach. If a specific app is known, we could target it.
    # For now, we'll try to send Alt+F4 to the active window.
    try:
        import pyautogui
        # Press Alt+F4 to close the active window
        pyautogui.hotkey('alt', 'f4')
        print("Sent Alt+F4 to close the active window.")
        time.sleep(1)
        
        # Some apps might show a confirmation dialog. Try to press Enter or click "End Call" if visible.
        # This is a heuristic.
        pyautogui.press('enter')
        print("Pressed Enter to confirm if a dialog appeared.")
        
    except ImportError:
        print("pyautogui not installed. Trying alternative method.")
        # Fallback: Use PowerShell to close the active window
        ps_command = """
        Add-Type -AssemblyName System.Windows.Forms
        [System.Windows.Forms.SendKeys]::SendWait('%{F4}')
        """
        execute_command(f"powershell -Command \"{ps_command}\"")
        time.sleep(1)
        execute_command("powershell -Command \"[System.Windows.Forms.SendKeys]::SendWait('{ENTER}')\"")

    print("Call termination command executed.")

if __name__ == "__main__":
    main()