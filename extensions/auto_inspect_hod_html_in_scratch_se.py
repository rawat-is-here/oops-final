import os
import re
import sys

def main():
    active_dir = r"C:\Users\akash\OneDrive\Desktop\Scratch se"
    
    # Resolve phonetic variations: user said 'hod.html', but file is 'hud.html'
    target_filename = "hod.html"
    resolved_filename = None
    
    # Check if the exact file exists
    if os.path.exists(os.path.join(active_dir, target_filename)):
        resolved_filename = target_filename
    else:
        # Look for similar files (e.g., hud.html)
        try:
            files = os.listdir(active_dir)
            # Simple fuzzy match: check if any file starts with 'h' and ends with '.html'
            candidates = [f for f in files if f.lower().endswith('.html') and f.lower().startswith('h')]
            if candidates:
                # Prefer 'hud.html' if it exists
                for c in candidates:
                    if c.lower() == 'hud.html':
                        resolved_filename = c
                        break
                if not resolved_filename and candidates:
                    resolved_filename = candidates[0]
        except Exception as e:
            print(f"Error listing directory: {e}")
            sys.exit(1)
    
    if not resolved_filename:
        print(f"File '{target_filename}' not found in {active_dir}. No similar HTML files found.")
        sys.exit(1)
    
    filepath = os.path.join(active_dir, resolved_filename)
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        print(f"Error reading file '{filepath}': {e}")
        sys.exit(1)
    
    # Count div tags (opening tags)
    # Match <div ...> but not </div>
    div_pattern = re.compile(r'<div\b', re.IGNORECASE)
    matches = div_pattern.findall(content)
    count = len(matches)
    
    print(f"File inspected: {resolved_filename}")
    print(f"Number of <div> tags: {count}")

if __name__ == "__main__":
    main()