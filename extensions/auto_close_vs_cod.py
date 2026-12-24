import subprocess
import sys
import time

def close_vs_code():
    """
    Attempts to close Visual Studio Code using multiple methods.
    """
    # Method 1: Try to gracefully close using taskkill with /IM (Image Name)
    # VS Code process name is usually "Code.exe"
    try:
        result = subprocess.run(
            ["taskkill", "/IM", "Code.exe", "/F"],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            print("Successfully closed Visual Studio Code.")
            return True
        else:
            # Check if the error is "not found"
            if "not found" in result.stderr.lower() or "not running" in result.stderr.lower():
                print("Visual Studio Code is not running.")
                return True
            else:
                print(f"Taskkill failed: {result.stderr}")
    except Exception as e:
        print(f"Exception during taskkill: {e}")

    # Method 2: Try using PowerShell to stop the process
    try:
        ps_command = "Get-Process -Name 'Code' -ErrorAction SilentlyContinue | Stop-Process -Force"
        result = subprocess.run(
            ["powershell", "-Command", ps_command],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            print("Successfully closed Visual Studio Code via PowerShell.")
            return True
        else:
            print(f"PowerShell close failed: {result.stderr}")
    except Exception as e:
        print(f"Exception during PowerShell close: {e}")

    # Method 3: Try to find and kill by window title using pygetwindow (if available)
    try:
        import pygetwindow as gw
        windows = gw.getWindowsWithTitle("Visual Studio Code")
        if windows:
            for window in windows:
                try:
                    window.close()
                except Exception:
                    pass
            time.sleep(1)
            # Verify if closed
            remaining = gw.getWindowsWithTitle("Visual Studio Code")
            if not remaining:
                print("Successfully closed Visual Studio Code via window control.")
                return True
    except ImportError:
        pass
    except Exception as e:
        print(f"Exception during window close: {e}")

    # If all methods failed
    print("Failed to close Visual Studio Code.")
    return False

if __name__ == "__main__":
    success = close_vs_code()
    if not success:
        sys.exit(1)