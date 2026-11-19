import os
import sys
import subprocess
import time
import re
import sqlite3
import json
from datetime import datetime

def read_latest_whatsapp_message_from_manas():
    """
    Attempt to read the latest WhatsApp message from Manas.
    This is a best-effort approach since WhatsApp doesn't have a public API for desktop.
    We'll try several methods:
    1. Check if there's a local WhatsApp database or cache
    2. Try to use PowerShell to interact with WhatsApp if it's running
    3. Check for any exported conversations in the active directory
    """
    
    active_dir = os.getcwd()
    
    # Method 1: Check for any conversation files in the active directory
    conversation_files = []
    for root, dirs, files in os.walk(active_dir):
        for file in files:
            if 'manas' in file.lower() or 'whatsapp' in file.lower():
                conversation_files.append(os.path.join(root, file))
    
    if conversation_files:
        print(f"Found potential conversation files: {conversation_files}")
        # Try to read the most recent one
        latest_file = max(conversation_files, key=os.path.getmtime)
        try:
            with open(latest_file, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            # Try to extract the last message
            lines = [line.strip() for line in content.split('\n') if line.strip()]
            if lines:
                last_message = lines[-1]
                print(f"Latest message from file: {last_message}")
                return last_message
        except Exception as e:
            print(f"Error reading conversation file: {e}")
    
    # Method 2: Try to use PowerShell to check if WhatsApp is running and get its window title
    try:
        result = subprocess.run(
            ['powershell.exe', '-NoProfile', '-Command', 
             'Get-Process | Where-Object {$_.ProcessName -like "*whatsapp*" -or $_.ProcessName -like "*wa*"} | Select-Object ProcessName, MainWindowTitle | Format-List'],
            capture_output=True, text=True, timeout=10
        )
        if result.stdout.strip():
            print(f"WhatsApp process info: {result.stdout.strip()}")
    except Exception as e:
        print(f"Could not check WhatsApp process: {e}")
    
    # Method 3: Try to use UI automation to read WhatsApp window
    try:
        # Try to use pywinauto if available
        try:
            from pywinauto import Application
            app = Application(backend='uia').connect(title_re='.*WhatsApp.*')
            window = app.top_window()
            # Try to get the text from the window
            text = window.window_text()
            if text:
                print(f"WhatsApp window text: {text[:500]}")
                # Try to find messages from Manas
                manas_messages = re.findall(r'Manas\s*:\s*(.+?)(?=\n|$)', text, re.IGNORECASE)
                if manas_messages:
                    latest = manas_messages[-1].strip()
                    print(f"Latest message from Manas: {latest}")
                    return latest
        except ImportError:
            print("pywinauto not available, trying alternative method")
        except Exception as e:
            print(f"UI automation error: {e}")
    except Exception as e:
        print(f"UI automation failed: {e}")
    
    # Method 4: Check if there's a jarvis_memory.db