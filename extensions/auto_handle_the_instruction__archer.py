import os
import subprocess
import sys

def find_archer_file():
    """
    Search for files containing the word 'archer' (case-insensitive) in the current directory.
    Prefer .bat files, then .cmd, then others.
    """
    try:
        entries = os.listdir('.')
    except Exception as e:
        print(f"Error accessing current directory: {e}")
        return None

    matches = []
    for entry in entries:
        if 'archer' in entry.lower():
            matches.append(entry)

    if not matches:
        return None

    # Prefer batch files
    for ext in ('.bat', '.cmd'):
        for m in matches:
            if m.lower().endswith(ext):
                return