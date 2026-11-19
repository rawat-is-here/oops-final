import os
import sys
import time
import subprocess
import psutil

def find_rcher_processes():
    """Find all R-CHER related processes."""
    rcher_processes = []
    target_keywords = ['r-cher', 'rcher', 'jarvis', 'main.py', 'hud.html']
    
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            name = proc.info['name'].lower()
            cmdline = ' '.join(proc.info['cmdline'] or []).lower()
            
            # Check if this is an R-CHER related process
            is_rcher = False
            for keyword in target_keywords:
                if keyword in name or keyword in cmdline:
                    # Exclude this script itself
                    if 'close_yourself' in cmdline or 'close yourself' in cmdline:
                        continue
                    is_rcher = True
                    break
            
            if is_rcher:
                rcher_processes.append(proc)
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
    
    return rcher_processes

def close_rcher():
    """Close all R-CHER related processes."""
    processes = find_rcher_processes()
    
    if not processes:
        print("No R-CHER processes found to close.")
        return True
    
    closed_count = 0
    for proc in processes:
        try:
            proc.terminate()
            closed_count += 1
            print(f"Terminated process: {proc.info['name']} (PID: {proc.info['pid']})")
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    
    # Wait for processes to terminate
    gone, alive = psutil.wait_procs(processes, timeout=5)
    
    # Force kill any remaining processes
    for proc in alive:
        try:
            proc.kill()
            print(f"Force killed process: {proc.info['name']} (PID: {proc.info['pid']})")
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    
    print(f"Successfully closed {closed_count} R-CHER process(es).")
    return True

def main():
    try:
        print("Closing R-CHER...")
        success = close_rcher()
        if success:
            print("R-CHER has been closed. Goodbye!")
        else:
            print("Failed to close R-CHER.")
    except Exception as e:
        print(f"Error closing R-CHER: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()