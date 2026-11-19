import os
import subprocess
import sys
import platform

def main():
    try:
        # Check if we are on Windows
        if platform.system() != "Windows":
            print("This script is designed for Windows. Current OS: " + platform.system())
            return

        # Define the safe PowerShell command to list directory contents
        # Using Get-ChildItem with -Force to include hidden files, and formatting for readability
        ps_command = "Get-ChildItem -Force | Format-Table Name, Length, LastWriteTime -AutoSize"
        
        # Execute the command safely
        # shell=True is used because we are invoking PowerShell
        # We use subprocess.run to capture output
        result = subprocess.run(
            ["powershell", "-Command", ps_command],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace'
        )

        if result.returncode != 0:
            print("Error executing PowerShell command:")
            print(result.stderr)
        else:
            print("Current Directory Contents:")
            print("-" * 50)
            print(result.stdout)
            
            # Also print the current working directory for context
            print("-" * 50)
            print(f"Active Directory: {os.getcwd()}")

    except Exception as e:
        print(f"An error occurred: {str(e)}")

if __name__ == "__main__":
    main()