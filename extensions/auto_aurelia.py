import os
import sys
import subprocess
import time
import glob
import shutil
import traceback

def find_aurelia_project():
    """Search for Aurelia project in active directory and subdirectories."""
    active_dir = os.getcwd()
    
    # Common Aurelia project indicators
    aurelia_indicators = [
        'aurelia_project',
        'aurelia.json',
        'package.json'  # Will check content for aurelia
    ]
    
    # First check if there's a directory or file with 'aurelia' in the name
    for item in os.listdir(active_dir):
        item_path = os.path.join(active_dir, item)
        if 'aurelia' in item.lower():
            if os.path.isdir(item_path):
                # Check if it's an Aurelia project
                if os.path.exists(os.path.join(item_path, 'package.json')):
                    return item_path
                if os.path.exists(os.path.join(item_path, 'aurelia_project')):
                    return item_path
            elif os.path.isfile(item_path):
                # Could be a script or config
                pass
    
    # Search for aurelia_project directory in subdirectories
    for root, dirs, files in os.walk(active_dir):
        # Skip node_modules and hidden directories
        dirs[:] = [d for d in dirs if d not in ['node_modules', '.git', '__pycache__']]
        
        if 'aurelia_project' in dirs:
            return root
        
        # Check for aurelia.json
        if 'aurelia.json' in files:
            return root
        
        # Check package.json for aurelia dependency
        if 'package.json' in files:
            try:
                with open(os.path.join(root, 'package.json'), 'r', encoding='utf-8') as f:
                    content = f.read()
                    if 'aurelia' in content.lower():
                        return root
            except:
                pass
    
    return None

def check_node_and_npm():
    """Check if Node.js and npm are installed."""
    try:
        node_version = subprocess.check_output(['node', '--version'], stderr=subprocess.STDOUT, timeout=10).decode('utf-8').strip()
        npm_version = subprocess.check_output(['npm', '--version'], stderr=subprocess.STDOUT, timeout=10).decode('utf-8').strip()
        return True, node_version, npm_version
    except Exception as e:
        return False, str(e), None

def install_dependencies(project_dir):
    """Install npm dependencies if node_modules doesn't exist."""
    node_modules = os.path.join(project_dir, 'node_modules')
    if not os.path.exists(node_modules):
        print("Installing dependencies...")
        try:
            result = subprocess.run(['npm', 'install'], cwd=project_dir, 
                                   capture_output=True, text=True, timeout=300)
            if result.returncode != 0:
                print(f"npm install warning: {result.stderr}")
        except Exception as e:
            print(f"Error during npm install: {e}")
            return False
    return True

def launch_aurelia(project_dir):
    """Launch the Aurelia development server."""
    print(f"Launching Aurelia from: {project_dir}")
    
    # Try common Aurelia start commands
    start_commands = [
        ['npm', 'start'],
        ['npm', 'run', 'start'],
        ['npx', 'aurelia', 'run'],
        ['npm', 'run', 'dev'],
        ['npm', 'run', 'serve']
    ]