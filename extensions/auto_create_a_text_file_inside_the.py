import os
import sys
from pathlib import Path

def main():
    try:
        # Get the desktop path
        desktop_path = Path.home() / "Desktop"
        
        # Check if desktop exists, if not try OneDrive Desktop
        if not desktop_path.exists():
            onedrive_desktop = Path.home() / "OneDrive" / "Desktop"
            if onedrive_desktop.exists():
                desktop_path = onedrive_desktop
            else:
                # Try to find desktop via environment variable
                desktop_env = os.environ.get("USERPROFILE", str(Path.home()))
                desktop_path = Path(desktop_env) / "Desktop"
        
        # Create the scratch folder if it doesn't exist
        scratch_folder = desktop_path / "scratch"
        scratch_folder.mkdir(parents=True, exist_ok=True)
        
        # Create a text file inside the scratch folder
        text_file = scratch_folder / "new_text_file.txt"
        
        # Write some content to the file
        with open(text_file, "w", encoding="utf-8") as f:
            f.write("This is a new text file created by R-CHER.\n")
            f.write(f"Created at: {Path(text_file).resolve()}\n")
        
        print(f"Successfully created text file: {text_file}")
        print(f"File location: {text_file.resolve()}")
        
    except PermissionError as e:
        print(f"Permission error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error creating text file: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()