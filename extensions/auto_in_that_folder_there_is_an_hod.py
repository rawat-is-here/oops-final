import os
import sys
import glob

def find_hod_html_file():
    """Find the HOD HTML file in the current directory or subdirectories."""
    # First, check the current directory
    current_dir = os.getcwd()
    
    # Look for files with 'hod' in the name and .html extension
    patterns = [
        "*.html",
        "*.htm"
    ]
    
    for pattern in patterns:
        for filepath in glob.glob(os.path.join(current_dir, pattern)):
            filename = os.path.basename(filepath).lower()
            if 'hod' in filename:
                return filepath
    
    # If not found in current directory, search subdirectories
    for root, dirs, files in os.walk(current_dir):
        for file in files:
            if file.lower().endswith(('.html', '.htm')) and 'hod' in file.lower():
                return os.path.join(root, file)
    
    return None

def edit_hod_html_file(filepath):
    """Edit the HOD HTML file by adding a comment or making a simple modification."""
    try:
        # Read the file
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Check if the file already has our marker
        marker = "<!-- Edited by R-CHER -->"
        if marker in content:
            print(f"File already edited: {filepath}")
            return True
        
        # Add a comment at the end of the file
        if not content.endswith('\n'):
            content += '\n'
        content += marker + '\n'
        
        # Write back to the file
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"Successfully edited: {filepath}")
        print(f"Added marker: {marker}")
        return True
        
    except Exception as e:
        print(f"Error editing file {filepath}: {str(e)}")
        return False

def main():
    try:
        # Find the HOD HTML file
        filepath = find_hod_html_file()
        
        if filepath is None:
            print("Error: Could not find an HOD HTML file in the current directory or subdirectories.")
            print(f"Current directory: {os.getcwd()}")
            return 1
        
        print(f"Found HOD HTML file: {filepath}")
        
        # Edit the file
        success = edit_hod_html_file(filepath)
        
        if success:
            print("Task completed successfully.")
            return 0
        else:
            print("Task failed.")
            return 1
            
    except Exception as e:
        print(f"Unexpected error: {str(e)}")
        return 1

if __name__ == "__main__":
    sys.exit(main())