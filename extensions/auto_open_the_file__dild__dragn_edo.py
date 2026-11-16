import os
import sys
import subprocess
import re
import unicodedata
from pathlib import Path

def normalize_string(s):
    """Normalize a string for fuzzy matching."""
    # Remove punctuation and extra spaces
    s = re.sub(r'[^\w\s]', '', s)
    s = re.sub(r'\s+', ' ', s).strip().lower()
    return s

def find_best_match(target, files):
    """Find the best matching file from the list."""
    target_norm = normalize_string(target)
    
    # First, try exact match
    for f in files:
        if normalize_string(f) == target_norm:
            return f
    
    # Try partial match
    for f in files:
        f_norm = normalize_string(f)
        if target_norm in f_norm or f_norm in target_norm:
            return f
    
    # Try fuzzy match using simple similarity
    best_match = None
    best_score = 0
    for f in files:
        f_norm = normalize_string(f)
        # Simple character overlap score
        common = sum(1 for c in target_norm if c in f_norm)
        score = common / max(len(target_norm), len(f_norm), 1)
        if score > best_score:
            best_score = score
            best_match = f
    
    if best_score > 0.5:
        return best_match
    
    return None

def open_file(file_path):
    """Open a file using the default application."""
    try:
        if sys.platform == 'win32':
            os.startfile(file_path)
        else:
            subprocess.Popen(['xdg-open', file_path])
        return True
    except Exception as e:
        print(f"Error opening file: {e}")
        return False

def main():
    active_dir = r"C:\Users\akash\OneDrive\Desktop\Scratch se"
    target = "dild, dragn edo"
    
    # List files in the active directory
    try:
        files = os.listdir(active_dir)
    except Exception as e:
        print(f"Error listing directory: {e}")
        return
    
    # Filter to only files (not directories)
    files = [f for f in files if os.path.isfile(os.path.join(active_dir, f))]
    
    # Try to find the best match
    match = find_best_match(target, files)
    
    if match:
        full_path = os.path.abspath(match)
        print(f"Opening file: {os.path.basename(full_path) or match}")
        if open_file(full_path):
            print(f"Successfully started: {os.path.basename(full_path) or match}")
        else:
            print(f"Failed to open: {os.path.basename(full_path) or match}")
    else:
        print(f"No matching file found for '{target}' in {active_dir}")
        print("Available files:")
        for f in files:
            print(f"  - {f}")

if __name__ == "__main__":
    main()