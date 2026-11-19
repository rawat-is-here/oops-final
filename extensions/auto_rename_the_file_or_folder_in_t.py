import os
import shutil
import re

def find_lecture_slide_dir(base_dir):
    """Find the 'lecture slide' directory or similar in the base directory."""
    target_names = ['lecture slide', 'lecture_slide', 'lecture slides', 'lecture_slides', 'lecture', 'slides', 'ya']
    
    # Check immediate children
    for item in os.listdir(base_dir):
        item_path = os.path.join(base_dir, item)
        if os.path.isdir(item_path):
            item_lower = item.lower().strip()
            for target in target_names:
                if item_lower == target or target in item_lower:
                    return item_path
            # Also check for 'ya' which might be a phonetic variation
            if item_lower == 'ya':
                return item_path
    
    # If not found in immediate children, do a shallow search
    for root, dirs, files in os.walk(base_dir):
        # Don't go too deep
        depth = root.replace(base_dir, '').count(os.sep)
        if depth > 2:
            continue
        for d in dirs:
            d_lower = d.lower().strip()
            for target in target_names:
                if d_lower == target or target in d_lower:
                    return os.path.join(root, d)
            if d_lower == 'ya':
                return os.path.join(root, d)
    
    return None

def main():
    base_dir = os.getcwd()
    print(f"Active directory: {base_dir}")
    
    # Find the lecture slide directory
    lecture_dir = find_lecture_slide_dir(base_dir)
    
    if lecture_dir is None:
        print("Error: Could not find a 'lecture slide' directory or similar in the active directory.")
        print("Existing directories:")
        for item in os.listdir(base_dir):
            if os.path.isdir(os.path.join(base_dir, item)):
                print(f"  - {item}")
        return
    
    print(f"Found lecture slide directory: {lecture_dir}")
    
    # List contents of the lecture slide directory
    try:
        contents = os.listdir(lecture_dir)
    except Exception as e:
        print(f"Error reading directory {lecture_dir}: {e}")
        return
    
    print(f"Contents: {contents}")
    
    # Look for files/folders with 'ya' or similar phonetic variations that need renaming
    # Common phonetic variations: 'ya', 'yaa', 'yaah', 'yah', 'yaa', 'ya '
    phonetic_variations = ['ya', 'yaa', 'yah', 'yaah', 'yaa', 'ya ']
    
    items_to_rename = []
    for item in contents:
        item_lower = item.lower().strip()
        for variation in phonetic_variations:
            if item_lower == variation.strip() or item_lower.startswith(variation.strip()):
                items_to_rename.append(item)
                break
    
    if not items_to_rename:
        # If no 'ya' items found, check if the directory itself needs renaming
        # Or if there are files that look like they need a proper name
        print("No items with 'ya' variation found in the lecture slide directory.")
        print("Checking if the directory name itself needs correction...")
        
        # Check if the directory name contains 'ya'
        dir_name = os.path.basename(lecture_dir).lower().strip()
        if 'ya' in dir_name:
            # Rename the directory itself
            new_dir_name = 'lecture_slides'
            new_dir_path = os.path.join(os.path.dirname(lecture_dir), new_dir_name)
            if os.path.exists(new_dir_path):
                print(f"Error: {new_dir_path} already exists.")
            else:
                os.rename(lecture_dir, new_dir_path)
                print(f"Renamed directory to: {new_dir_path}")