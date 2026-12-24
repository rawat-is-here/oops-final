import subprocess
import time
import psutil

def close_file_explorer():
    """
    Closes all File Explorer windows on Windows.
    """
    # Method 1: Use PowerShell to close all Explorer windows
    try:
        # This command closes all File Explorer windows
        ps_command = "Get-Process -Name explorer -ErrorAction SilentlyContinue | Where-Object {$_.MainWindowTitle -ne ''} | ForEach-Object { $_.CloseMainWindow() }"
        subprocess.run(['powershell', '-Command', ps_command], check=False, capture_output=True, text=True)
        
        # Alternative: Use taskkill to close explorer windows (more aggressive)
        # This will close all explorer processes, which might be too aggressive
        # subprocess.run(['taskkill', '/IM', 'explorer.exe', '/F'], check=False, capture_output=True, text=True)
        
        time.sleep(1)
        
        # Check if any explorer windows are still open
        remaining = 0
        for proc in psutil.process_iter(['name', 'title']):
            try:
                if proc.info['name'] == 'explorer.exe' and proc.info['title']:
                    remaining += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass
        
        if remaining == 0:
            print("File Explorer has been closed successfully.")
        else:
            print(f"Attempted to close File Explorer, but {remaining} window(s) may still be open.")
            
    except Exception as e:
        print(f"Error closing File Explorer: {str(e)}")

if __name__ == "__main__":
    close_file_explorer()