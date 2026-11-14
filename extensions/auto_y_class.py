import os
import sys
import re
import glob
import html
import json

def find_html_files(directory="."):
    """Recursively find all HTML files in the directory."""
    html_files = []
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.lower().endswith(('.html', '.htm')):
                html_files.append(os.path.join(root, file))
    return html_files

def extract_classes_from_html(html_content):
    """Extract class names from HTML content."""
    classes = set()
    # Find all class attributes
    # Pattern: class="..." or class='...'
    # We need to handle multi-line and various quote styles
    class_pattern = re.compile(r'class\s*=\s*["\']([^"\']*)["\']', re.IGNORECASE)
    
    for match in class_pattern.finditer(html_content):
        class_value = match.group(1)
        # Split by whitespace
        for cls in class_value.split():
            if cls:
                classes.add(cls)
                
    return classes

def main():
    try:
        # Determine search directory
        # Default to current directory, or accept argument if provided
        search_dir = "."
        if len(sys.argv) > 1:
            search_dir = sys.argv[1]
            
        if not os.path.exists(search_dir):
            print(f"Error: Directory '{search_dir}' does not exist.")
            sys.exit(1)
            
        print(f"Searching for HTML files in: {os.path.abspath(search_dir)}")
        
        html_files = find_html_files(search_dir)
        
        if not html_files:
            print("No HTML files found.")
            return
            
        print(f"Found {len(html_files)} HTML file(s).")
        
        all_classes = set()
        file_class_map = {}
        
        for file_path in html_files:
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                classes = extract_classes_from_html(content)
                all_classes.update(classes)
                if classes:
                    file_class_map[file_path] = sorted(classes)
            except Exception as e:
                print(f"Warning: Could not read {file_path}: {e}")
                
        print("\n--- Summary ---")
        print(f"Total unique classes found: {len(all_classes)}")
        
        if all_classes:
            print("\n--- All Unique Classes ---")
            for cls in sorted(all_classes):
                print(cls)
                
            print("\n--- Classes per File ---")
            for file_path, classes in sorted(file_class_map.items()):
                print(f"{file_path}: {', '.join(classes)}")
        else:
            print("No classes found in the HTML files.")
            
    except Exception as e:
        print(f"An error occurred: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()