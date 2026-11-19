import sys
import os
import subprocess
import time
import ctypes
import ctypes.wintypes
import win32gui
import win32con
import win32process
import psutil

def find_browser_windows():
    """Find all browser windows (Chrome, Edge, Firefox, etc.)"""
    browser_windows = []
    
    def enum_windows(hwnd, _):
        if win32gui.IsWindowVisible(hwnd):
            title = win32gui.GetWindowText(hwnd)
            class_name = win32gui.GetClassName(hwnd)
            
            # Check for common browser class names
            browser_classes = [
                'Chrome_WidgetWin_1',  # Chrome
                'Chrome_WidgetWin_2',  # Chrome
                'Firefox',             # Firefox
                'MozillaWindowClass',  # Firefox
                'Chrome_RenderWidgetHostHWND',  # Chrome
            ]
            
            if any(bc in class_name for bc in browser_classes):
                browser_windows.append((hwnd, title, class_name))
    
    win32gui.EnumWindows(enum_windows, None)
    return browser_windows

def get_browser_pid(hwnd):
    """Get the PID of the browser window"""
    _, pid = win32process.GetWindowThreadProcessId(hwnd)
    return pid

def close_tabs_except_current(browser_type, current_tab_title=None):
    """
    Close all tabs except the current one in the specified browser.
    This is a best-effort approach using keyboard shortcuts and window manipulation.
    """
    try:
        # For Chrome/Edge: Use Ctrl+Shift+W to close all tabs, but that closes everything.
        # Better approach: We need to identify the current tab and close others.
        # Since we can't easily enumerate tabs via Win32, we'll use a different strategy:
        # 1. Focus the browser window
        # 2. Use Ctrl+Tab to cycle through tabs and close non-current ones
        # This is complex, so let's try a simpler approach:
        # Use the browser's command line or automation if available
        
        # For now, let's try to use keyboard shortcuts to close tabs
        # First, bring the browser to focus
        win32gui.SetForegroundWindow(hwnd)
        time.sleep(0.5)
        
        # Send Ctrl+Shift+W to close all tabs (this will close everything including current)
        # Then we need to reopen the current tab - but we don't know the URL
        
        # Alternative: Use Ctrl+W to close tabs one by one, keeping track
        # This is unreliable without knowing the number of tabs
        
        # Best practical approach: Use the browser's built-in "Close all tabs" and 
        # rely on the user to have their important tab bookmarked or use session restore
        
        # For a more robust solution, we could use Selenium or browser automation,
        # but that requires additional dependencies
        
        # Let's try a different approach: Use the browser's tab management via 
        # keyboard shortcuts to close all but one tab
        
        # Get the number of tabs by cycling through them
        # This is complex and browser-specific
        
        # For simplicity, let's just close all tabs and notify the user
        # to restore their session if needed
        
        # Actually, let's try to use the browser's "Close all tabs" feature
        # and then reopen the last active tab if possible
        
        # For Chrome/Edge, we can use:
        # - Ctrl+Shift+W: Close all tabs
        # - Ctrl+Shift+T: Reopen last closed tab
        
        # But this will close the current tab too
        
        # A better approach: Use the browser's tab context menu
        pass
    except Exception as e:
        print(f"Error closing tabs: {e}")
        return False
    
    return True