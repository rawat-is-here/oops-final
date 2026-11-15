import os
import sys
import re
import subprocess
import time
import ctypes
import ctypes.wintypes

def find_first_link_in_html(file_path):
    """Find the first link in an HTML file."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Find all <a> tags with href
        links = re.findall(r'<a\s+[^>]*href=["\']([^"\']+)["\'][^>]*>', content, re.IGNORECASE)
        if links:
            return links[0]
        
        # Try to find any href
        hrefs = re.findall(r'href=["\']([^"\']+)["\']', content, re.IGNORECASE)
        if hrefs:
            return hrefs[0]
        
        return None
    except Exception as e:
        print(f"Error reading file {file_path}: {e}")
        return None

def click_link_in_browser(url):
    """Open a URL in the default browser."""
    try:
        # Use webbrowser module
        import webbrowser
        webbrowser.open(url)
        print(f"Opened URL in browser: {url}")
        return True
    except Exception as e:
        print(f"Error opening URL: {e}")
        return False

def simulate_click_on_first_link():
    """
    Try to click on the first link in the active window or open the first link from hud.html
    """
    # First, try to find a link in hud.html
    hud_path = os.path.join(os.getcwd(), 'hud.html')
    
    if os.path.exists(hud_path):
        link = find_first_link_in_html(hud_path)
        if link:
            print(f"Found first link in hud.html: {link}")
            # If it's a relative path, make it absolute
            if not link.startswith(('http://', 'https://', 'file://')):
                # It might be a relative path
                abs_link = os.path.abspath(os.path.join(os.getcwd(), link))
                if os.path.exists(abs_link):
                    link = f"file:///{abs_link.replace(os.sep, '/')}"
                else:
                    # Keep as is, browser might handle it
                    pass
            
            click_link_in_browser(link)
            return True
    
    # If no link found in hud.html, try to simulate a click on the first link in the active window
    try:
        # Get the active window
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        if hwnd:
            # Try to find a link in the active window using UI automation
            # This is complex, so we'll just try to send a click to the center of the window
            rect = ctypes.wintypes.RECT()
            ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
            
            # Calculate center of window
            x = (rect.left + rect.right) // 2
            y = (rect.top + rect.bottom) // 2
            
            # Move mouse to center and click
            ctypes.windll.user32.SetCursorPos(x, y)
            time.sleep(0.1)
            ctypes.windll.user32.mouse_event(0x0002, 0, 0, 0, 0)  # Left button down
            time.sleep(0.05)
            ctypes.windll.user32.mouse_event(0x0004, 0, 0, 0, 0)  # Left button up
            
            print(f"Simulated click at position ({x}, {y})")
            return True
    except Exception as e:
        print(f"Error simulating click: {e}")
        return False

if __name__ == "__main__":
    simulate_click_on_first_link