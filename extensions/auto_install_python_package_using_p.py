import sys
import subprocess
import os

def main():
    # Check if a package name is provided as an argument
    if len(sys.argv) < 2:
        print("Error: No package name provided. Usage: python script.py <package_name>")
        return

    package_name = sys.argv[1]
    
    # Construct the pip install command
    # Use sys.executable to ensure we're using the correct Python's pip
    cmd = [sys.executable, "-m", "pip", "install", package_name]
    
    print(f"Attempting to install package: {package_name}")
    print(f"Command: {' '.join(cmd)}")
    
    try:
        # Run the pip install command
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace'
        )
        
        if result.returncode == 0:
            print(f"Success: Package '{package_name}' installed successfully.")
            if result.stdout:
                print("Output:")
                print(result.stdout)
        else:
            print(f"Error: Failed to install package '{package_name}'.")
            if result.stderr:
                print("Error Output:")
                print(result.stderr)
            if result.stdout:
                print("Standard Output:")
                print(result.stdout)
                
    except Exception as e:
        print(f"An unexpected error occurred: {str(e)}")

if __name__ == "__main__":
    main()