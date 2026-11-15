import os
import sys
import re
from pathlib import Path

def search_for_term(term, search_dir):
    """
    Search for a term in files within the specified directory.
    Returns a list of findings.
    """
    findings = []
    term_lower = term.lower()
    
    # Check if the search directory exists
    if not os.path.exists(search_dir):
        return [f"Error: Directory '{search_dir}' does not exist."]
    
    # Walk through the directory
    for root, dirs, files in os.walk(search_dir):
        for file in files:
            file_path = os.path.join(root, file)
            try:
                # Skip binary files and large files
                if os.path.getsize(file_path) > 10 * 1024 * 1024:  # Skip files > 10MB
                    continue
                
                # Try to read the file
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                except Exception:
                    # Try other encodings
                    try:
                        with open(file_path, 'r', encoding='latin-1', errors='ignore') as f:
                            content = f.read()
                    except Exception:
                        continue
                
                # Search for the term (case-insensitive)
                if term_lower in content.lower():
                    # Find line numbers
                    lines = content.splitlines()
                    matching_lines = []
                    for i, line in enumerate(lines, 1):
                        if term_lower in line.lower():
                            matching_lines.append((i, line.strip()))
                    
                    if matching_lines:
                        findings.append({
                            'file': file_path,
                            'matches': matching_lines[:5]  # Limit to first 5 matches per file
                        })
            except Exception as e:
                continue
    
    return findings

def main():
    # The user asked to search in 'desktop/cso' but the active directory is different
    # Let's check both the requested path and the active directory
    active_dir = r"C:\Users\akash\OneDrive\Desktop\Scratch se"
    requested_dir = r"C:\Users\akash\OneDrive\Desktop\cso"
    
    search_term = "Pawan Singh"
    
    # First, check if the requested directory exists
    if os.path.exists(requested_dir):
        print(f"Searching for '{search_term}' in: {requested_dir}")
        findings = search_for_term(search_term, requested_dir)
    else:
        print(f"Requested directory '{requested_dir}' does not exist.")
        print(f"Searching for '{search_term}' in active directory: {active_dir}")
        findings = search_for_term(search_term, active_dir)
    
    if findings:
        print(f"\nFound {len(findings)} file(s) containing '{search_term}':\n")
        for finding in findings:
            print(f"File: {finding['file']}")
            for line_num, line_content in finding['matches']:
                print(f"  Line {line_num}: {line_content[:100]}")
            print()
    else:
        print(f"\nNo occurrences of '{search_term}' found in the searched directory.")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Error: {str(e)}")
        sys.exit(1)