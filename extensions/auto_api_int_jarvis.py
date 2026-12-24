import os
import re
import glob

def find_api_int_jarvis():
    """
    Searches for 'api int jarvis' or similar patterns in the codebase.
    """
    search_term = "api int jarvis"
    # Also search for variations like "API_INT_JARVIS" or "api_int_jarvis"
    variations = [
        "api int jarvis",
        "API_INT_JARVIS",
        "api_int_jarvis",
        "ApiIntJarvis",
        "jarvis"
    ]
    
    results = []
    
    # Define file extensions to search
    extensions = ['.h', '.hpp', '.cpp', '.c', '.cc', '.txt', '.md', '.def', '.bat', '.py']
    
    # Get current directory
    current_dir = os.getcwd()
    
    # Walk through the directory tree
    for root, dirs, files in os.walk(current_dir):
        # Skip common non-source directories if needed, but let's check all for now
        for file in files:
            if any(file.endswith(ext) for ext in extensions):
                filepath = os.path.join(root, file)
                try:
                    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                        lines = f.readlines()
                        for i, line in enumerate(lines, 1):
                            # Check for the specific phrase or variations
                            if "api int jarvis" in line.lower():
                                results.append(f"{filepath}:{i}: {line.strip()}")
                            elif "API_INT_JARVIS" in line:
                                results.append(f"{filepath}:{i}: {line.strip()}")
                            elif "api_int_jarvis" in line:
                                results.append(f"{filepath}:{i}: {line.strip()}")
                except Exception as e:
                    pass
    
    return results

def main():
    print("Searching for 'api int jarvis' in the codebase...")
    results = find_api_int_jarvis()
    
    if results:
        print(f"Found {len(results)} occurrence(s):")
        for res in results:
            print(res)
    else:
        print("No occurrences of 'api int jarvis' found in the codebase.")
        # Let's also list the files to confirm we are looking in the right place
        print("\nFiles in current directory:")
        for item in os.listdir('.'):
            print(f"  - {item}")

if __name__ == "__main__":
    main()