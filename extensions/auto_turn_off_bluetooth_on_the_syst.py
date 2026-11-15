import subprocess
import sys
import os

def turn_off_bluetooth():
    """
    Attempt to turn off Bluetooth on Windows using various methods.
    """
    methods = [
        {
            "name": "PowerShell Disable-NetAdapter",
            "command": ["powershell", "-Command", "Get-NetAdapter | Where-Object {$_.InterfaceDescription -like '*Bluetooth*'} | Disable-NetAdapter -Confirm:$false"]
        },
        {
            "name": "PowerShell Set-Service (bthserv)",
            "command": ["powershell", "-Command", "Stop-Service -Name 'bthserv' -Force -ErrorAction SilentlyContinue; Set-Service -Name 'bthserv' -StartupType Disabled -ErrorAction SilentlyContinue"]
        },
        {
            "name": "PowerShell Disable Bluetooth Radio",
            "command": ["powershell", "-Command", "Get-NetAdapter | Where-Object {$_.InterfaceDescription -like '*Bluetooth*'} | ForEach-Object { Disable-NetAdapter -Name $_.Name -Confirm:$false }"]
        }
    ]
    
    for method in methods:
        try:
            result = subprocess.run(
                method["command"],
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode == 0:
                print(f"Successfully turned off Bluetooth using: {method['name']}")
                return True
            else:
                print(f"Method '{method['name']}' returned non-zero exit code: {result.returncode}")
                if result.stderr:
                    print(f"Stderr: {result.stderr.strip()}")
        except subprocess.TimeoutExpired:
            print(f"Method '{method['name']}' timed out.")
        except Exception as e:
            print(f"Method '{method['name']}' failed with error: {str(e)}")
    
    # Fallback: Try to disable Bluetooth via registry or device manager
    try:
        # Try using devmgmt to disable Bluetooth devices
        result = subprocess.run(
            ["powershell", "-Command", 
             "Get-PnpDevice -Class 'Bluetooth' -ErrorAction SilentlyContinue | Disable-PnpDevice -Confirm:$false -ErrorAction SilentlyContinue"],
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode == 0:
            print("Successfully disabled Bluetooth devices via PnP.")
            return True
        else:
            print(f"PnP disable method returned non-zero exit code: {result.returncode}")
            if result.stderr:
                print(f"Stderr: {result.stderr.strip()}")
    except Exception as e:
        print(f"PnP disable method failed with error: {str(e)}")
    
    return False

def main():
    print("Attempting to turn off Bluetooth on the system...")
    success = turn_off_bluetooth()
    if success:
        print("Bluetooth has been turned off.")
    else:
        print("Failed to turn off Bluetooth. Please ensure you have administrator privileges and that Bluetooth is available on this system.")
        sys.exit(1)

if __name__ == "__main__":
    main()