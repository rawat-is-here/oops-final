import os
import sys
import re
import traceback

def find_lecture_file(root_dir, keywords):
    """
    Search recursively for a file whose name contains all the given keywords.
    
    Args:
        root_dir: The root directory to start searching from.
        keywords: A list of keywords that must all be present in the filename.
        
    Returns:
        The path to the first matching file, or None if no match is found.
    """
    keywords_lower = [kw.lower() for kw in keywords]
    
    for dirpath, dirnames, filenames in os.walk(root_dir):
        for filename in filenames:
            filename_lower = filename.lower()
            if all(kw in filename_lower for kw in keywords_lower):
                return os.path.join(dirpath, filename)
    return None


def open_lecture():
    """
    Find and open lecture number 21 with the title 'how is this biologically possible?'
    """
    # Define the keywords to search for
    keywords = ["21", "how", "is", "this", "biologically", "possible"]
    
    # Search common directories
    search_dirs = [
        os.path.expanduser("~"),
        os.path.expanduser("~/Documents"),
        os.path.expanduser("~/Downloads"),
        os.path.expanduser("~/Desktop"),
        os.getcwd()
    ]
    
    found_file = None
    for search_dir in search_dirs:
        if os.path.exists(search_dir):
            found_file = find_lecture_file(search_dir, keywords)
            if found_file:
                break
    
    if found_file:
        print(f"Found lecture file: {found_file}")
        # Try to open the file
        try:
            if found_file.lower().endswith(('.pdf', '.doc', '.docx', '.txt', '.md')):
                # Open with default application
                if sys.platform == 'win32':
                    os.startfile(found_file)
                elif sys.platform == 'darwin':
                    os.system(f'open "{found_file}"')
                else:
                    os.system(f'xdg-open "{found_file}"')
            else:
                # Try to open as text file
                with open(found_file, 'r',encoding='utf-8',) as f:
                    content = f.read()
                    print(content)
        except Exception as e:
            print(f"Error opening file: {e}")
            traceback.print_exc()
    else:
        print("Lecture file not found. Please ensure the file exists in one of the searched directories.")
        print("Searched directories:")
        for d in search_dirs:
            print(f"  - {d}")


if __name__ == "__main__":
    open_lecture()