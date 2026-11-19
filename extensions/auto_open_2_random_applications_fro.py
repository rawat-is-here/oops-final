import subprocess
import random
import os
import sys

def get_installed_applications():
    """
    Get a list of installed applications on Windows using PowerShell.
    Returns a list of application names.
    """
    try:
        # Use PowerShell to get installed applications
        ps_command = """
        Get-ItemProperty HKLM:\\\\SOFTWARE\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Uninstall\\\\*,
                         HKLM:\\\\SOFTWARE\\\\WOW6432Node\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Uninstall\\\\*,
                         HKCU:\\\\SOFTWARE\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Uninstall\\\\* -ErrorAction SilentlyContinue |
        Select-Object DisplayName, DisplayIcon, InstallLocation, UninstallString |
        Where-Object { $_.DisplayName -ne $null } |
        Select-Object -ExpandProperty DisplayName
        """
        
        # Alternative simpler approach
        ps_command_simple = "Get-ItemProperty 'HKLM:\\\\SOFTWARE\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Uninstall\\\\*', 'HKLM:\\\\SOFTWARE\\\\WOW6432Node\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Uninstall\\\\*', 'HKCU:\\\\SOFTWARE\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Uninstall\\\\*' -ErrorAction SilentlyContinue | Select-Object -ExpandProperty DisplayName | Where-Object { $_ -ne $null }"
        
        result = subprocess.run(
            ['powershell.exe', '-NoProfile', '-Command', ps_command_simple],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            apps = [line.strip() for line in result.stdout.splitlines() if line.strip()]
            return apps
        else:
            print(f"PowerShell error: {result.stderr}")
            return []
            
    except Exception as e:
        print(f"Error getting installed applications: {e}")
        return []

def open_application(app_name):
    """
    Attempt to open an application by name using 'start' command.
    Returns True if successful, False otherwise.
    """
    try:
        # Try to start the application
        result = subprocess.run(
            ['cmd', '/c', 'start', '', app_name],
            capture_output=True,
            text=True,
            timeout=10
        )
        return result.returncode == 0
    except Exception as e:
        print(f"Error opening {app_name}: {e}")
        return False

def main():
    print("Searching for installed applications...")
    
    # Get list of installed applications
    apps = get_installed_applications()
    
    if not apps:
        print("No installed applications found.")
        return
    
    print(f"Found {len(apps)} installed applications.")
    
    # Select 2 random applications
    if len(apps) >= 2:
        selected_apps = random.sample(apps, 2)
    else:
        selected_apps = apps
    
    print(f"Selected applications: {', '.join(selected_apps)}")
    
    # Open each selected application
    opened_apps = []
    for app in selected_apps:
        print(f"Opening: {app}")
        if open_application(app):
            opened_apps.append(app)
            print(f"Successfully opened: {app}")
        else:
            print(f"Failed to open: {app}")
    
    if opened_apps:
        print(f"Successfully opened {len(opened_apps)} application(s): {', '.join(opened_apps)}")
    else:
        print("Failed to open any applications.")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Unexpected error: {e}")