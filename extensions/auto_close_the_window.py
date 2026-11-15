import sys
import os
import subprocess
import time

def find_and_close_window():
    """
    Attempt to close the active window or a specific window.
    Since the prior attempt noted 'vscode window not found', we will try to close
    the currently active window using pygetwindow or win32gui if available,
    or fall back to sending a close command to the foreground window.
    """
    try:
        # Try using win32gui first for more precise control
        try:
            import win32gui
            import win32con
            
            # Get the handle of the foreground window
            hwnd = win32gui.GetForegroundWindow()
            if hwnd:
                # Check if the window is visible
                if win32gui.IsWindowVisible(hwnd):
                    # Send WM_CLOSE message
                    win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
                    print("Successfully sent close command to the active window.")
                    return True
                else:
                    print("The foreground window is not visible.")
                    return False
            else:
                print("No foreground window found.")
                return False
                
        except ImportError:
            # Fallback if win32gui is not available
            try:
                import pygetwindow as gw
                # Try to get the active window
                # pygetwindow doesn't have a direct 'active' method, but we can try to find the topmost window
                # This is less reliable. Let's try to close the first window that is not minimized.
                windows = gw.getAllWindows()
                for w in windows:
                    if not w.isMinimized and w.title:
                        w.close()
                        print(f"Closed window: {w.title}")
                        return True
                print("No suitable window found to close.")
                return False
            except ImportError:
                # If pygetwindow is also not available, try using ctypes to send WM_CLOSE
                try:
                    import ctypes
                    import ctypes.wintypes
                    
                    user32 = ctypes.windll.user32
                    hwnd = user32.GetForegroundWindow()
                    if hwnd:
                        # WM_CLOSE = 0x0010
                        user32.PostMessageW(hwnd, 0x0010, 0, 0)
                        print("Successfully sent close command to the active window using ctypes.")
                        return True
                    else:
                        print("No foreground window found.")
                        return False
                except Exception as e:
                    print(f"Error with ctypes: {e}")
                    return False
            except Exception as e:
                print(f"Error with pygetwindow: {e}")
                return False
                
    except Exception as e:
        print(f"Error closing window: {e}")
        return False

if __name__ == "__main__":
    success = find_and_close_window()
    if success:
        print("Window close command executed.")
    else:
        print("Failed to close window.")
        sys.exit(1)