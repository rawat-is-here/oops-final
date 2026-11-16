import os
import sys
import re
import difflib
import shutil
import zipfile
import time
from pathlib import Path

def main():
    active_dir = os.getcwd()
    print(f"Active Directory: {active_dir}")
    
    # The task is "ZIPOD 200 tablet"
    # This likely refers to a file or folder related to "Zipod 200" or "Zipod Tablet"
    # Let's search for files/folders that might match "zipod", "200", "tablet"
    
    target_keywords = ["zipod", "200", "tablet"]
    
    # First, let's list all files and folders to see what's there
    all_items = []
    for item in os.listdir(active_dir):
        item_path = os.path.join(active_dir, item)
        all_items.append((item, os.path.isfile(item_path)))
        
    print("\nExisting items in directory:")
    for item, is_file in all_items:
        type_str = "FILE" if is_file else "FOLDER"
        print(f"  [{type_str}] {item}")
    
    # Search for matches
    matches = []
    for item, is_file in all_items:
        item_lower = item.lower()
        score = 0
        for kw in target_keywords:
            if kw in item_lower:
                score += 1
        if score > 0:
            matches.append((item, is_file, score))
    
    print(f"\nPotential matches for 'ZIPOD 200 tablet': {len(matches)}")
    for item, is_file, score in matches:
        type_str = "FILE" if is_file else "FOLDER"
        print(f"  [{type_str}] {item} (score: {score})")
    
    # If no direct match, try fuzzy matching
    if not matches:
        print("\nNo direct keyword matches found. Trying fuzzy matching...")
        # Try to find files with similar names
        all_names = [item for item, _ in all_items]
        for kw in target_keywords:
            close_matches = difflib.get_close_matches(kw, all_names, n=3, cutoff=0.4)
            if close_matches:
                print(f"  Fuzzy matches for '{kw}': {close_matches}")
    
    # Since the task is ambiguous and no clear file matches "ZIPOD 200 tablet",
    # let's check if there's a file that could be related to a tablet or zipod
    # Maybe it's a project folder or a specific file
    
    # Let's also check if there's a file with "zip" in the name
    zip_files = [item for item, is_file in all_items if "zip" in item.lower()]
    if zip_files:
        print(f"\nFiles with 'zip' in name: {zip_files}")
    
    # Check for any file with "200" in the name
    files_200 = [item for item, is_file in all_items if "200" in item.lower()]
    if files_200:
        print(f"Files with '200' in name: {files_200}")
    
    # Check for any file with "tablet" in the name
    files_tablet = [item for item, is_file in all_items if "tablet" in item.lower()]
    if files_tablet:
        print(f"Files with 'tablet' in name: {files_tablet}")
    
    # Since we can't find a clear match,