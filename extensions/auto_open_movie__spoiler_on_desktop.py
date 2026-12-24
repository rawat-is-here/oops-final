import os
import sys
import re
import subprocess
import time
from pathlib import Path

def find_movie_spoiler_file(directory):
    """
    Search for a file related to 'movie' and 'spoiler' in the given directory.
    """
    target_dir = Path(directory)
    if not target_dir.exists():
        return None

    # Keywords to look for
    keywords = ['movie', 'spoiler', 'film', 'cinema', 'plot', 'ending', 'reveal']
    
    # File extensions that might contain text or media
    relevant_extensions = ['.txt', '.md', '.doc', '.docx', '.pdf', '.jpg', '.jpeg', '.png', '.mp4', '.mkv', '.avi', '.mov', '.srt', '.vtt']
    
    candidates = []
    
    # Iterate through files and directories
    for item in target_dir.iterdir():
        name_lower = item.name.lower()
        
        # Check if it's a file or directory
        if item.is_file():
            # Check if the name contains any of the keywords
            score = 0
            for kw in keywords:
                if kw in name_lower:
                    score += 10
            # Bonus for having multiple keywords
            if 'movie' in name_lower and 'spoiler' in name_lower:
                score += 20
            elif 'spoiler' in name_lower:
                score += 15
            elif 'movie' in name_lower:
                score += 10
            
            # Check extension
            if item.suffix.lower() in relevant_extensions:
                score += 5
            
            if score > 0:
                candidates.append((score, item))
                
        elif item.is_dir():
            # Check if directory name contains keywords
            score = 0
            for kw in keywords:
                if kw in name_lower:
                    score += 5
            if score > 0:
                # Look inside the directory
                for sub_item in item.iterdir():
                    sub_name_lower = sub_item.name.lower()
                    sub_score = 0
                    for kw in keywords:
                        if kw in sub_name_lower:
                            sub_score += 10
                    if 'movie' in sub_name_lower and 'spoiler' in sub_name_lower:
                        sub_score += 20
                    elif 'spoiler' in sub_name_lower:
                        sub_score += 15
                    elif 'movie' in sub_name_lower:
                        sub_score += 10
                    
                    if sub_item.suffix.lower() in relevant_extensions:
                        sub_score += 5
                    
                    if sub_score > 0:
                        candidates.append((sub_score, sub_item))

    if not candidates:
        return None
    
    # Sort by score descending
    candidates.sort(key=lambda x: x[0], reverse=True)
    return candidates[0][1]

def open_file(file_path):
    """
    Open the file using the default application.
    """
    try:
        if sys.platform == 'win32':
            os.startfile(str(file_path))
        else:
            # Fallback for non-Windows (though task specifies Windows)
            subprocess.Popen(['xdg-open', str(file_path)])
        return True
    except Exception as e:
        print(f"Error opening file: {e}")
        return False

def main():
    active_dir = r"C:\Users\akash\OneDrive\Desktop"
    
    # First, check if there's a 'Movies' folder and look inside it
    movies_folder = Path(active_dir) / "Movies"
    if movies_folder.exists() and movies_folder.is_dir():
        # Look for spoiler files inside the Movies folder
        for item in movies_folder.iterdir():
            name_lower = item.name.lower()
            if 'spoiler' in name_lower or ('movie' in name_lower and 'spoiler' in name_lower):
                if open_file(item):
                    print(f"Opened movie spoiler file: {item.name}")
                    return
    
    # If not found in Movies folder, search the entire desktop
    file_path = find_movie_spoiler_file(active_dir)
    
    if file_path:
        if open_file(file_path):
            print(f"Opened movie spoiler file: {file_path.name}")
        else:
            print("Failed to open the movie spoiler file.")
    else:
        print("Could not find a movie spoiler file on the desktop, sir.")

if __name__ == "__main__":
    main()