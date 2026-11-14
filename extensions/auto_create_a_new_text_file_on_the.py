import os
import sys
import datetime

def get_onedrive_desktop_path():
    """
    Attempt to find the OneDrive Desktop folder path on Windows.
    """
    # Common locations for OneDrive Desktop
    home = os.path.expanduser("~")
    
    # Check common OneDrive paths
    possible_paths = [
        os.path.join(home, "OneDrive", "Desktop"),
        os.path.join(home, "OneDrive - Personal", "Desktop"),
        os.path.join(home, "OneDrive - Personal or Business", "Desktop"),
        os.path.join(home, "OneDrive - Business", "Desktop"),
        os.path.join(home, "OneDrive - Company", "Desktop"),
    ]
    
    # Also check environment variable for OneDrive root
    onedrive_root = os.environ.get("OneDrive")
    if onedrive_root:
        possible_paths.insert(0, os.path.join(onedrive_root, "Desktop"))
    
    for path in possible_paths:
        if os.path.isdir(path):
            return path
    
    # If no OneDrive Desktop found, fall back to regular Desktop
    desktop_path = os.path.join(home, "Desktop")
    if os.path.isdir(desktop_path):
        return desktop_path
    
    return None

def create_text_file_in_desktop():
    """
    Create a new text file in the OneDrive Desktop folder.
    """
    try:
        desktop_path = get_onedrive_desktop_path()
        
        if desktop_path is None:
            raise FileNotFoundError("Could not find OneDrive Desktop or regular Desktop folder.")
        
        # Generate a unique filename with timestamp
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"New_Text_File_{timestamp}.txt"
        filepath = os.path.join(desktop_path, filename)
        
        # Create the file with some sample content
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write("This is a new text file created by R-CHER.\n")
            f.write(f"Created at: {datetime.datetime.now().isoformat()}\n")
            f.write(f"Location: {desktop_path}\n")
        
        print(f"Successfully created text file: {filepath}")
        return filepath
        
    except Exception as e:
        print(f"Error creating text file: {str(e)}")
        return None

if __name__ == "__main__":
    result = create_text_file_in_desktop()
    if result:
        sys.exit(0)
    else:
        sys.exit(1)