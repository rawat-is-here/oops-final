import os
import sys

if sys.stdout is None:
    try:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    except Exception:
        pass
if sys.stderr is None:
    try:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")
    except Exception:
        pass

from jarvis.memory.db import init_db
from jarvis.memory.activity_logger import audit_logger
from jarvis.config.security import PermissionLevel

def main():
    print("Starting R-CHER...")
    init_db()
    audit_logger.log("system_init", PermissionLevel.READ, "SUCCESS", details="Subsystems initialized")
    from jarvis.ui.app import run_app
    run_app()

if __name__ == "__main__":
    main()
