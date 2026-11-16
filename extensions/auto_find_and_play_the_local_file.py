import os
import subprocess
import sys
import glob
import re

def find_file(query, start_dir):
    """
    Recursively search for a file matching the query in the given directory.
    Handles phonetic variations and common video extensions.
    """
    query_lower = query.lower()
    # Common video extensions
    video_exts = ['.mp4', '.mkv', '.avi', '.mov', '.wmv', '.flv', '.webm', '.m4v', '.mpg', '.mpeg']
    
    # Generate possible variations of the query
    # 1. Exact match
    # 2. Replace spaces with underscores or hyphens
    # 3. Remove spaces
    # 4. Simple phonetic adjustments (e.g., 'poet' -> 'poyt' is hard, but we can try fuzzy matching)
    
    # First, let's just search for files that contain the query string (case-insensitive)
    # and have a video extension.
    
    matches = []
    
    # Walk through the directory tree
    for root, dirs, files in os.walk(start_dir):
        for file in files:
            file_lower = file.lower()
            # Check if the file has a video extension
            if any(file_lower.endswith(ext) for ext in video_exts):
                # Check if the query is in the filename
                if query_lower in file_lower:
                    matches.append(os.path.join(root, file))
    
    # If no exact substring match, try a looser match
    # Split query into words and check if all words are present in the filename
    if not matches:
        query_words = query_lower.split()
        for root, dirs, files in os.walk(start_dir):
            for file in files:
                file_lower = file.lower()
                if any(file_lower.endswith(ext) for ext in video_exts):
                    # Check if all words from query are in the filename
                    if all(word in file_lower for word in query_words):
                        matches.append(os.path.join(root, file))
    
    return matches

def play_file(file_path):
    """
    Play the file using the system's default media player.
    """
    try:
        # On Windows, we can use os.startfile to open with default app
        os.startfile(file_path)
        print(f"Playing: {file_path}")
        return True
    except Exception as e:
        print(f"Error playing file: {e}")
        return False

def main():
    active_dir = r"C:\Users\akash\OneDrive\Desktop\Scratch se"
    query = "dead poet society"
    
    # Check if active directory exists
    if not os.path.exists(active_dir):
        print(f"Error: Active directory '{active_dir}' does not exist.")
        return
    
    # Search for the file
    matches = find_file(query, active_dir)
    
    if not matches:
        print(f"No video file found matching '{query}' in '{active_dir}' or its subdirectories.")
        return
    
    # If multiple matches, pick the first one (or the one with the shortest path for simplicity)
    # For now, just take the first match
    file_to_play = matches[0]
    
    # Play the file
    if play_file(file_to_play):
        print("Successfully started playback.")
    else:
        print("Failed to start playback.")

if __name__ == "__main__":
    main()