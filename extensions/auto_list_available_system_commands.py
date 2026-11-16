import os
import sys
import platform
import shutil
import subprocess
import datetime

def get_system_info():
    """Gather basic system information."""
    info = {
        "OS": platform.system(),
        "OS Version": platform.version(),
        "Platform": platform.platform(),
        "Python Version": platform.python_version(),
        "Processor": platform.processor(),
        "Machine": platform.machine(),
        "Hostname": platform.node(),
        "Username": os.getlogin() if os.name != 'nt' else os.environ.get('USERNAME', 'Unknown'),
        "Active Directory": os.getcwd(),
        "Timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    return info

def get_available_commands():
    """List common available system commands and capabilities."""
    commands = [
        # File Operations
        ("file_list", "List files in current directory"),
        ("file_read", "Read contents of a file"),
        ("file_write", "Write content to a file"),
        ("file_delete", "Delete a file"),
        ("file_move", "Move or rename a file"),
        ("file_copy", "Copy a file"),
        ("dir_create", "Create a new directory"),
        ("dir_delete", "Delete a directory"),
        
        # System Information
        ("system_info", "Get system information (OS, Python version, etc.)"),
        ("disk_usage", "Check disk usage"),
        ("memory_usage", "Check memory usage"),
        ("process_list", "List running processes"),
        
        # Network
        ("ping", "Ping a host"),
        ("ip_config", "Show IP configuration"),
        ("dns_lookup", "Perform DNS lookup"),
        
        # Text Processing
        ("text_search", "Search for text in files"),
        ("text_replace", "Replace text in files"),
        ("text_convert", "Convert text encoding"),
        
        # Automation
        ("run_script", "Execute a Python script"),
        ("run_command", "Run a system command"),
        ("schedule_task", "Schedule a task (Windows)"),
        
        # Data Processing
        ("csv_read", "Read CSV file"),
        ("csv_write", "Write CSV file"),
        ("json_parse", "Parse JSON data"),
        ("json_serialize", "Serialize data to JSON"),
        
        # Web
        ("http_get", "Make HTTP GET request"),
        ("http_post", "Make HTTP POST request"),
        ("url_download", "Download file from URL"),
        
        # Utilities
        ("calculator", "Perform basic calculations"),
        ("date_time", "Get current date and time"),
        ("random_number", "Generate random number"),
        ("password_gen", "Generate secure password"),
        
        # AI/ML Capabilities
        ("text_generation", "Generate text using AI"),
        ("image_analysis", "Analyze images"),
        ("speech_to_text", "Convert speech to text"),
        ("text_to_speech", "Convert text to speech"),
        
        # R-CHER Specific
        ("jarvis_status", "Check Jarvis status"),
        ("memory_query", "Query Jarvis memory database"),
        ("hud_update", "Update HUD display"),
        ("automation_log", "View automation log"),
    ]
    return commands

def get_directory_contents():
    """Get contents of the active directory."""
    try:
        entries = os.listdir(os.getcwd())
        files = []
        dirs = []
        for entry in entries:
            full_path = os.path.join(os.getcwd(), entry)
            if os.path.isfile(full_path):
                files.append(entry)
            elif os.path.isdir(full_path):
                dirs.append(entry)
        return {"files": files, "directories": dirs}
    except Exception as e:
        return {"error": str(e)}