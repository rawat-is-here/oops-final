import os
import subprocess
import sys

def run_batch(batch_path):
    """Run a .bat file and return (returncode, stdout, stderr)."""
    try:
        # Use cmd
        result = subprocess.run(
            ['cmd', '/c', batch_path],
            capture_output=True,
            text=True,
            timeout=300
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "Command timed out"
    except Exception as e:
        return -1, "", str(e)