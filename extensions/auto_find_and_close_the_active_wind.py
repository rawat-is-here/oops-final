import sys
import ctypes
import ctypes.wintypes
import time

def find_and_close_ctk_window():
    """
    Find and close the active window with title 'ctk' or containing 'ctk' in its title.
    """
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    
    # EnumWindows callback
    EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.wintypes.HWND, ctypes.wintypes.LPARAM)
    
    found_windows = []
    
    def enum_callback(hwnd, lparam):
        if user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                title = buf.value
                if 'ctk' in title.lower():
                    found_windows.append((hwnd, title))
        return True
    
    # Enumerate all windows
    user32.EnumWindows(EnumWindowsProc(enum_callback), 0)
    
    if not found_windows:
        print("No window with 'ctk' in its title was found.")
        return False
    
    # Try to find the active window first
    active_hwnd = user32.GetForegroundWindow()
    target_hwnd = None
    target_title = None
    
    for hwnd, title in found_windows:
        if hwnd == active_hwnd:
            target_hwnd = hwnd
            target_title = title
            break
    
    # If no active window match, take the first one found
    if target_hwnd is None:
        target_hwnd = found_windows[0][0]
        target_title = found_windows[0][1]
    
    print(f"Found window: '{target_title}' (HWND: {target_hwnd})")
    
    # Close the window
    result = user32.PostMessageW(target_hwnd, 0x0010, 0, 0)  # WM_CLOSE
    
    if result:
        print(f"Successfully sent close message to window '{target_title}'.")
        return True
    else:
        print(f"Failed to close window '{target_title}'.")
        return False

def main():
    try:
        success = find_and_close_ctk_window()
        if success:
            print("Task completed successfully.")
        else:
            print("Task completed with no matching window found.")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()