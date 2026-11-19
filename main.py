"""
R-CHER (Archer): Reliable Companion Handling Everyday Requests
Main Entrypoint
"""
import os
import sys

# Ensure safe execution under pythonw.exe where stdout/stderr may be None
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
from jarvis.memory.audit_logger import audit_logger
from jarvis.config.security_policy import PermissionLevel

def main():
    print("=" * 60)
    print("  R-CHER (Archer) — Reliable Companion Handling Everyday Requests")
    print("=" * 60)
    print("[1/3] Initializing SQLite Memory & Audit Stores...")
    init_db()

    print("[2/3] Registering System Telemetry & Actuator Engines...")
    audit_logger.log("system_init", PermissionLevel.READ, "SUCCESS", details="Phase 1 subsystems initialized")

    print("[3/3] Launching R-CHER Desktop Interface HUD...")
    from jarvis.ui.app import run_app
    run_app()

if __name__ == "__main__":
    main()
