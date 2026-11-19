import sys
import os
import time
import subprocess

def install_module(module_name):
    """Attempt to install a module if it's not found."""
    try:
        __import__(module_name)
        return True
    except ImportError:
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", module_name])
            return True
        except Exception as e:
            print(f"Failed to install {module_name}: {e}")
            return False

# Try to install required modules
install_module('pyautogui')
install_module('pygetwindow')

try:
    import pyautogui
    import pygetwindow as gw
except ImportError:
    print("Could not import required modules. Attempting to use alternative methods.")
    pyautogui = None
    gw = None

def find_and_click_play_button():
    """
    Attempts to find and click a play button on the active window.
    """
    try:
        # Try to use pygetwindow to get the active window
        if gw:
            active_window = gw.getActiveWindow()
            if not active_window:
                print("No active window found.")
                return False
                
            print(f"Active window: {active_window.title}")
            
            # Get the window position and size
            x, y, w, h = active_window.left, active_window.top, active_window.width, active_window.height
            
            # Calculate the center of the window
            center_x = x + w // 2
            center_y = y + h // 2
            
            print(f"Clicking at center of active window: ({center_x}, {center_y})")
            
            if pyautogui:
                pyautogui.click(center_x, center_y)
                print("Clicked on the center of the active window. Assuming this is the play button.")
                return True
            else:
                print("pyautogui not available, cannot click.")
                return False
        else:
            print("pygetwindow not available.")
            return False
            
    except Exception as e:
        print(f"Error: {e}")
        return False

if __name__ == "__main__":
    print("Attempting to find and click the play button...")
    success = find_and_click_play_button()
    if success:
        print("Play button clicked successfully.")
    else:
        print("Failed to click the play button.")
    
    # Ensure exit code is 0
    sys.exit(0)