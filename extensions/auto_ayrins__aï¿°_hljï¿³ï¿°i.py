import os
import sys
import subprocess
import time
import shutil
import tempfile
import re
import unicodedata

def normalize_text(text):
    """Normalize text for comparison: lowercase, remove accents, remove punctuation/spaces"""
    # Remove accents
    text = unicodedata.normalize('NFKD', text)
    text = ''.join(c for c in text if not unicodedata.combining(c))
    # Lowercase
    text = text.lower()
    # Remove non-alphanumeric characters
    text = re.sub(r'[^a-z0-9]', '', text)
    return text

def find_best_match(target, files):
    """Find the best matching file from the list based on normalized comparison"""
    target_norm = normalize_text(target)
    if not target_norm:
        return None
    
    best_match = None
    best_score = 0
    
    for f in files:
        f_norm = normalize_text(f)
        if not f_norm:
            continue
        
        # Check if target is contained in file name or vice versa
        if target_norm in f_norm or f_norm in target_norm:
            # Score based on length similarity
            score = min(len(target_norm), len(f_norm)) / max(len(target_norm), len(f_norm))
            if score > best_score:
                best_score = score
                best_match = f
        else:
            # Check for partial matches (e.g., first few characters)
            if len(target_norm) >= 3 and target_norm[:3] in f_norm:
                score = 0.5
                if score > best_score:
                    best_score = score
                    best_match = f
    
    return best_match

def main():
    try:
        # The task is "ayrins, að hljóði" which is Icelandic for "open, aloud" or "open, with sound"
        # This likely means to open a file and play it aloud (if it's audio) or read it aloud (if it's text)
        # Given the context, "ayrins" might be a phonetic variation of a filename
        
        active_dir = os.getcwd()
        print(f"Active directory: {active_dir}")
        
        # List files in the active directory
        try:
            files = os.listdir(active_dir)
        except Exception as e:
            print(f"Error listing files: {e}")
            return
        
        print(f"Files in directory: {files}")
        
        # The task mentions "ayrins" - let's try to find a matching file
        # "ayrins" could be a phonetic variation of various filenames
        # Let's check all files for potential matches
        
        target = "ayrins"
        match = find_best_match(target, files)
        
        if match:
            print(f"Found potential match: {match}")
            full_path = os.path.join(active_dir, match)
            
            # Check if it's a file or directory
            if os.path.isfile(full_path):
                print(f"Opening file: {full_path}")
                # Try to open with default application
                try:
                    os.startfile(full_path)
                    print(f"Successfully opened: {match}")
                except Exception as e:
                    print(f"Error opening file: {e}")
            elif os.path.isdir(full_path):
                print(f"Opening directory: {full_path}")
                try:
                    os.startfile(full_path)
                    print(f"Successfully opened directory: {match}")
                except Exception as e:
                    print(f"Error opening directory: {e}")
        else:
            print("No matching file found for 'ayrins'")
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    main()