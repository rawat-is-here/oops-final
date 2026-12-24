import os
import sys
import time
import psutil

def find_rcher_process():
    """Find the R-CHER process by name or command line."""
    target_names = ['python.exe', 'pythonw.exe', 'R-CHER.exe', 'rcher.exe']
    target_keywords = ['r-cher', 'rcher', 'main.py', 'jarvis']
    
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            name = proc.info['name'].lower()
            cmdline = ' '.join(proc.info['cmdline'] or []).lower()
            
            # Check if it's a Python process running R-CHER
            if name in target_names:
                if any(keyword in cmdline for keyword in target_keywords):
                    # Exclude the current process
                    if proc.info['pid'] != os.getpid():
                        return proc
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
    return None

def main():
    try:
        # Find the R-CHER process
        rcher_proc = find_rcher_process()
        
        if rcher_proc:
            pid = rcher_proc.info['pid']
            print(f"Closing R-CHER process (PID: {pid})...")
            
            # Terminate the process
            rcher_proc.terminate()
            
            # Wait for the process to terminate
            try:
                rcher_proc.wait(timeout=5)
                print("R-CHER has been closed successfully.")
            except psutil.TimeoutExpired:
                # Force kill if it didn't terminate gracefully
                rcher_proc.kill()
                print("R-CHER has been force-closed.")
        else:
            print("R-CHER process not found. It may already be closed.")
            
    except Exception as e:
        print(f"Error closing R-CHER: {str(e)}")

if __name__ == "__main__":
    main()