import sys
import ctypes
import ctypes.wintypes

# Define necessary constants
WM_CLOSE = 0x0010
SW_HIDE = 0

# Define the window title to find
TARGET_TITLE = "goodbye"

def find_window_by_title(title):
    """Find a top-level window by its exact title."""
    found = []
    
    def enum_callback(hwnd, lparam):
        if ctypes.windll.user32.IsWindowVisible(hwnd):
            length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                ctypes.windll.user32.GetWindowTextW(hwnd, buf, length + 1)
                if buf.value == title:
                    found.append(hwnd)
        return True
    
    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.wintypes.HWND, ctypes.wintypes.LPARAM)
    callback = WNDENUMPROC(enum_callback)
    ctypes.windll.user32.EnumWindows(callback, 0)
    
    return found[0] if found else None

def close_window(hwnd):
    """Close a window by sending WM_CLOSE message."""
    if hwnd:
        result = ctypes.windll.user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
        return result != 0
    return False

def main():
    try:
        hwnd = find_window_by_title(TARGET_TITLE)
        if hwnd:
            if close_window(hwnd):
                print(f"Successfully closed window with title '{TARGET_TITLE}' (HWND: {hwnd})")
            else:
                print(f"Failed to close window with title '{TARGET_TITLE}' (HWND: {hwnd})")
        else:
            print(f"No active window found with title '{TARGET_TITLE}'")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()