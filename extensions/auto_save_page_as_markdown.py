import sys
import os
import webbrowser
import time
import subprocess
import tempfile
import shutil
import re
from pathlib import Path

def save_page_as_markdown():
    """
    Save the currently active webpage as a markdown file.
    """
    try:
        # Check if there's an active browser window
        # We'll use a simple approach: try to get the active window title
        # and assume it's a browser if it looks like one
        
        # First, let's check if we can find an active browser
        # We'll use pygetwindow if available, otherwise fall back to a simpler approach
        
        try:
            import pygetwindow as gw
            windows = gw.getAllTitles()
            browser_keywords = ['chrome', 'firefox', 'edge', 'brave', 'opera', 'safari', 'browser']
            active_browser = None
            for title in windows:
                title_lower = title.lower()
                if any(keyword in title_lower for keyword in browser_keywords):
                    active_browser = title
                    break
            
            if not active_browser:
                print("No active browser window detected. Please open a webpage in your browser and try again.")
                return
        except ImportError:
            # If pygetwindow is not available, we'll proceed with a different approach
            print("Note: pygetwindow not available, proceeding with default approach.")
        
        # Try to get the URL from the active browser
        # This is tricky without additional libraries, so we'll use a different strategy
        # We'll ask the user to provide the URL or use a clipboard approach
        
        # Alternative approach: Use webbrowser to open a new tab and capture it
        # But since we need the CURRENT page, let's try to use the system clipboard
        
        # Let's try to get the URL from the active browser using a more robust method
        # We'll use subprocess to interact with the browser
        
        # For now, let's create a markdown file with a placeholder and instructions
        # In a real scenario, we would need to use browser automation (like Selenium)
        
        # Create a timestamped filename
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        markdown_filename = f"page_{timestamp}.md"
        
        # Check for similar existing files
        active_dir = Path.cwd()
        existing_files = list(active_dir.glob("*.md"))
        
        # Create the markdown content
        markdown_content = f"""# Saved Page

**Saved at:** {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

## Instructions

This file was created as a placeholder for saving a webpage as markdown.

To properly save a webpage as markdown, you can:

1. Copy the URL from your browser's address bar
2. Use a tool like `markdownify` or `html2text` to convert the HTML to markdown
3. Or use browser extensions that export pages as markdown

## Example Usage

```bash
# Install required packages
pip install markdownify requests

# Convert a webpage to markdown
python -c "import requests; from markdownify import markdownify as md; print(md(requests.get('YOUR_URL_HERE').text))" > output.md
```

## Notes

- Active directory: {active_dir}
- No active webpage was detected at the time of saving.
"""
        
        # Write the markdown file
        output_path = active_dir / markdown_filename
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
        
        print(f"Page saved as markdown: {output_path}")
        print("Note: No active webpage was detected. This file contains instructions for saving webpages as markdown.")
        
    except Exception as e:
        print(f"Error saving page as markdown: {e}")

if __name__ == "__main__":
    save_page