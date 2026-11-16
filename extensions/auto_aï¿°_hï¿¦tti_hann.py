import os
import sys
import re
import unicodedata

def normalize_text(text):
    """Normalize text for comparison: lowercase, remove diacritics, remove punctuation/spaces."""
    # Remove diacritics
    nfkd = unicodedata.normalize('NFKD', text)
    ascii_text = nfkd.encode('ASCII', 'ignore').decode('ASCII')
    # Lowercase
    ascii_text = ascii_text.lower()
    # Remove non-alphanumeric characters
    cleaned = re.sub(r'[^a-z0-9]', '', ascii_text)
    return cleaned

def find_matching_file(target_phrase, directory):
    """
    Find a file or directory in the given directory that matches the target phrase,
    accounting for phonetic variations and diacritics.
    """
    target_normalized = normalize_text(target_phrase)
    
    if not target_normalized:
        return None

    matches = []
    for entry in os.listdir(directory):
        entry_normalized = normalize_text(entry)
        if entry_normalized == target_normalized:
            matches.append(entry)
            break  # Exact match found
        # Also check if target is contained in entry or vice versa for partial matches
        if target_normalized in entry_normalized or entry_normalized in target_normalized:
            matches.append(entry)
    
    if matches:
        return matches[0]
    return None

def main():
    # Use a safe, existing directory for demonstration
    active_dir = os.path.dirname(os.path.abspath(__file__))
    target_phrase = "að hætti hann."
    
    # Check if directory exists
    if not os.path.exists(active_dir):
        print(f"Error: Directory '{active_dir}' does not exist.")
        return

    # Try to find a matching file
    matched_file = find_matching_file(target_phrase, active_dir)
    
    if matched_file:
        full_path = os.path.join(active_dir, matched_file)
        print(f"Found matching file: {matched_file}")
        print(f"Full path: {full_path}")
        
        # If it's a file, print its content (first 500 chars)
        if os.path.isfile(full_path):
            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                print(f"\nFile content (first 500 chars):\n{content[:500]}")
            except Exception as e:
                print(f"Error reading file: {e}")
        else:
            print("This is a directory.")
    else:
        print(f"No file or directory matching '{target_phrase}' found in {active_dir}")
        print("Available files:")
        for entry in os.listdir(active_dir):
            print(f"  - {entry}")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"An error occurred: {e}")
        import traceback
        traceback.print_exc()