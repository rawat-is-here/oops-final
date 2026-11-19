import subprocess
import re
from datetime import datetime, timedelta

def get_system_uptime():
    """
    Retrieves the system uptime using PowerShell.
    """
    try:
        # Use PowerShell to get the LastBootUpTime
        # This is more reliable than wmic on newer Windows versions
        ps_command = "Get-CimInstance Win32_OperatingSystem | Select-Object -ExpandProperty LastBootUpTime"
        
        # Execute the command
        result = subprocess.run(
            ['powershell.exe', '-NoProfile', '-Command', ps_command],
            capture_output=True,
            text=True,
            check=True
        )
        
        boot_time_str = result.stdout.strip()
        
        if not boot_time_str:
            raise ValueError("Empty output from PowerShell command")

        # The output format is typically: MM/DD/YYYY HH:MM:SS
        # We need to parse this. PowerShell returns a DateTime object string.
        # Let's try to parse it.
        # Common format: 05/20/2024 10:30:45
        # We can use datetime.strptime with a few common formats or just let Python handle it if we convert to ISO.
        # Actually, Get-CimInstance returns a string representation.
        # Let's try to parse it robustly.
        
        # Try standard formats
        formats = [
            "%m/%d/%Y %H:%M:%S",
            "%Y-%m-%d %H:%M:%S",
            "%d/%m/%Y %H:%M:%S"
        ]
        
        boot_time = None
        for fmt in formats:
            try:
                boot_time = datetime.strptime(boot_time_str, fmt)
                break
            except ValueError:
                continue
        
        if boot_time is None:
            # Fallback: Try to use the CIM instance directly via a different method or just report the raw string
            # But usually the first format works for US locale.
            # Let's try a more robust approach using the CIM instance's DateTime property directly if possible, 
            # but since we are parsing stdout, we stick to strptime.
            # If all fail, we can try to use the 'uptime' command if available (unlikely on standard Win)
            # Or we can just return the raw string as a fallback.
            raise ValueError(f"Could not parse boot time: {boot_time_str}")

        current_time = datetime.now()
        uptime = current_time - boot_time
        
        # Format the uptime for human readability
        days = uptime.days
        hours, remainder = divmod(uptime.seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        
        uptime_str = f"{days} days, {hours} hours, {minutes} minutes, {seconds} seconds"
        
        return uptime_str, boot_time_str

    except subprocess.CalledProcessError as e:
        raise Exception(f"PowerShell command failed: {e.stderr}")
    except Exception as e:
        raise Exception(f"Error getting uptime: {str(e)}")

if __name__ == "__main__":
    try:
        uptime_str, boot_time_str = get_system_uptime()
        print(f"System Uptime: {uptime_str}")
        print(f"Last Boot Time: {boot_time_str}")
    except Exception as e:
        print(f"Error: {str(e)}")