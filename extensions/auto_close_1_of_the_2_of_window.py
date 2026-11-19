import sys
import os
import ctypes
import ctypes.wintypes
import time
import subprocess

def get_all_windows():
    """Get all visible top-level windows."""
    windows = []
    
    def enum_windows_proc(hwnd, lParam):
        if ctypes.windll.user32.IsWindowVisible(hwnd):
            length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                ctypes.windll.user32.GetWindowTextW(hwnd, buf, length + 1)
                title = buf.value
                if title.strip():
                    windows.append((hwnd, title))
        return True
    
    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.wintypes.HWND, ctypes.wintypes.LPARAM)
    EnumWindows = ctypes.windll.user32.EnumWindows
    EnumWindows(WNDENUMPROC(enum_windows_proc), 0)
    
    return windows

def close_window(hwnd):
    """Close a window by sending WM_CLOSE message."""
    WM_CLOSE = 0x0010
    return ctypes.windll.user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)

def main():
    try:
        # Get all visible windows
        windows = get_all_windows()
        
        if not windows:
            print("No visible windows found.")
            return
        
        # Filter out common system windows and keep only user-facing windows
        # Exclude windows with empty titles or system-related titles
        user_windows = []
        for hwnd, title in windows:
            # Skip some common non-user windows
            title_lower = title.lower()
            if any(skip in title_lower for skip in ['program manager', 'desktop', 'windows terminal', 'command prompt', 'powershell']):
                continue
            user_windows.append((hwnd, title))
        
        if not user_windows:
            print("No user-facing windows found to close.")
            return
        
        # Sort by creation time or just take the first one
        # We'll close the first window in the list
        hwnd_to_close, title_to_close = user_windows[0]
        
        print(f"Closing window: '{title_to_close}' (HWND: {hwnd_to_close})")
        
        # Close the window
        result = close_window(hwnd_to_close)
        
        if result:
            print(f"Successfully closed window: '{title_to_close}'")
        else:
            print(f"Failed to close window: '{title_to_close}'")
        
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()