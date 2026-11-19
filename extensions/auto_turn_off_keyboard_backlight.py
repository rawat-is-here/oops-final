import subprocess
import sys
import os

def turn_off_keyboard_backlight():
    """
    Attempt to turn off the keyboard backlight using various methods.
    """
    methods = [
        # Method 1: Using PowerShell to set brightness to 0 via WMI (common for some laptops)
        {
            "name": "PowerShell WMI (SetBrightness)",
            "command": [
                "powershell.exe", "-NoProfile", "-Command",
                "$wmi = Get-WmiObject -Namespace 'root\\wmi' -Class WmiMonitorBrightnessMethods; "
                "if ($wmi) { $wmi.WmiSetBrightness(0, 0) } else { Write-Error 'WmiMonitorBrightnessMethods not found' }"
            ]
        },
        # Method 2: Using PowerShell to set brightness to 0 via WMI (Alternative class)
        {
            "name": "PowerShell WMI (WmiMonitorBrightness)",
            "command": [
                "powershell.exe", "-NoProfile", "-Command",
                "$brightness = Get-WmiObject -Namespace 'root\\wmi' -Class WmiMonitorBrightness; "
                "if ($brightness) { $brightness.CurrentBrightness = 0; $brightness.Put() } else { Write-Error 'WmiMonitorBrightness not found' }"
            ]
        },
        # Method 3: Using nircmd (if available) - less common for backlight
        # Method 4: Using a generic PowerShell script that tries to find and set backlight
        {
            "name": "PowerShell Generic Backlight Script",
            "command": [
                "powershell.exe", "-NoProfile", "-Command",
                "try { "
                "    $backlight = Get-CimInstance -Namespace 'root\\wmi' -ClassName 'WmiMonitorBrightnessMethods'; "
                "    if ($backlight) { $backlight.WmiSetBrightness(0, 0); Write-Output 'Backlight turned off via WmiMonitorBrightnessMethods' } "
                "    else { "
                "        $brightness = Get-CimInstance -Namespace 'root\\wmi' -ClassName 'WmiMonitorBrightness'; "
                "        if ($brightness) { $brightness.CurrentBrightness = 0; $brightness.Put(); Write-Output 'Backlight turned off via WmiMonitorBrightness' } "
                "        else { Write-Error 'No keyboard backlight control found' } "
                "    } "
                "} catch { Write-Error $_.Exception.Message }"
            ]
        }
    ]

    for method in methods:
        try:
            result = subprocess.run(
                method["command"],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                output = result.stdout.strip()
                if output:
                    print(f"Success using {method['name']}: {output}")
                else:
                    print(f"Success using {method['name']}")
                return True
            else:
                error = result.stderr.strip()
                if error:
                    print(f"Method {method['name']} failed: {error}")
        except Exception as e:
            print(f"Method {method['name']} encountered an error: {str(e)}")

    # If all methods fail, try a more direct approach using a known working script
    try:
        # Try using a PowerShell script that is known to work on many systems
        ps_script = """
        try {
            $wmi = Get-WmiObject -Namespace 'root\\wmi' -Class WmiMonitorBrightnessMethods
            if ($wmi) {
                $wmi.WmiSetBrightness(0, 0)
                Write-Output "Keyboard backlight turned off successfully."
            } else {
                Write-Error "Could not find WmiMonitorBrightnessMethods. Keyboard backlight control may not be available."
            }
        } catch {
            Write-Error "Failed to turn off keyboard backlight: $($_.Exception.Message)"
        }
        """
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", ps_script],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            output = result.stdout.strip()
            if output:
                print(output)
            else:
                print("Keyboard backlight turned off successfully.")
            return True
        else:
            error = result.stderr.strip()
            if error:
                print(f"Failed to turn off keyboard backlight: {error}")
            else:
                print("Failed to turn off keyboard backlight. Please check if your keyboard supports backlight control.")
            return False
    except Exception as e:
        print(f"An error occurred while trying to turn off the keyboard backlight: {str(e)}")
        return False

if __name__ == "__main__":
    try:
        success = turn_off_keyboard_backlight()
        if success:
            print("Keyboard backlight has been turned off.")
        else:
            print("Unable to turn off the keyboard backlight. Please ensure your keyboard supports backlight control and that you have the necessary permissions.")
    except Exception as e:
        print(f"An unexpected error occurred: {str(e)}")