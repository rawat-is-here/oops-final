import os
import sys
import subprocess
import platform

def find_folder_by_name(root, target_name):
    """Recursively search for a folder with the given name."""
    target_lower = target_name.lower()
    for dirpath, dirnames, filenames in os.walk(root):
        for d in dirnames:
            if d.lower() == target_lower:
                return os.path.join(dirpath, d)
    return None

def main():
    try:
        # Determine the OneDrive path
        onedrive_path = None
        # Check common OneDrive locations
        home = os.path.expanduser("~")
        possible_paths = [
            os.path.join(home, "OneDrive"),
            os.path.join(home, "OneDrive - Personal"),
            os.path.join(home, "OneDrive - Personal or Business"),
            os.path.join(home, "OneDrive - Business"),
            os.path.join(home, "OneDrive - Company"),
        ]
        
        for p in possible_paths:
            if os.path.exists(p):
                onedrive_path = p
                break
        
        if not onedrive_path:
            # Try to find OneDrive folder in home directory
            for item in os.listdir(home):
                if item.lower().startswith("onedrive"):
                    full_path = os.path.join(home, item)
                    if os.path.isdir(full_path):
                        onedrive_path = full_path
                        break
        
        if not onedrive_path:
            print("Error: Could not find OneDrive folder in user home directory.")
            return
        
        print(f"OneDrive path found: {onedrive_path}")
        
        # Search for 'scratch safe' folder within OneDrive
        target_folder = find_folder_by_name(onedrive_path, "scratch safe")
        
        if not target_folder:
            # Also check Desktop directly in case it's not in OneDrive
            desktop_path = os.path.join(home, "Desktop")
            if os.path.exists(desktop_path):
                target_folder = find_folder_by_name(desktop_path, "scratch safe")
            
            if not target_folder:
                print("Error: Folder 'scratch safe' not found in OneDrive or Desktop.")
                return
        
        print(f"Found folder: {target_folder}")
        
        # Open the folder
        if platform.system() == "Windows":
            subprocess.Popen(["explorer", target_folder])
            print(f"Opened folder: {target_folder}")
        else:
            print("Error: This script is designed for Windows.")
            
    except Exception as e:
        print(f"An error occurred: {str(e)}")

if __name__ == "__main__":
    main()