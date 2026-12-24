import os
import subprocess
import sys

def find_folder(drive, name):
    """
    Recursively search for a folder with the given name in the specified drive.
    Returns the path if found, None otherwise.
    """
    root = f"{drive}:\\"
    if not os.path.exists(root):
        return None
        
    target_name = name.lower()
    
    # Use os.walk to traverse the directory tree
    # We catch PermissionError and OSError to skip inaccessible directories
    for dirpath, dirnames, filenames in os.walk(root):
        # Check if any of the directories in the current path match the target name
        for d in dirnames:
            if d.lower() == target_name:
                return os.path.join(dirpath, d)
        
        # Optimization: If we find a match, we can return immediately.
        # If not, we continue.
        # To speed up search, we could prune directories that are clearly not relevant, 
        # but for a general "find folder" task, we must search broadly.
        
    return None

def main():
    drive = "E"
    folder_name = "hakathons"
    
    print(f"Searching for folder '{folder_name}' on drive {drive}: ...")
    
    path = find_folder(drive, folder_name)
    
    if path:
        print(f"Found folder at: {path}")
        try:
            # Open the folder in File Explorer
            subprocess.Popen(["explorer", path])
            print(f"Opened folder '{folder_name}' in File Explorer.")
        except Exception as e:
            print(f"Error opening folder: {e}")
    else:
        print(f"Folder '{folder_name}' not found on drive {drive}:.")

if __name__ == "__main__":
    main()