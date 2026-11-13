"""
JARVIS: Autonomous Voice-Controlled Desktop AI Agent
Main Entrypoint
"""
import sys
from jarvis.memory.db import init_db
from jarvis.memory.audit_logger import audit_logger
from jarvis.config.security_policy import PermissionLevel

def main():
    print("=" * 60)
    print("  J.A.R.V.I.S. — Intelligent Desktop AI Agent (Phase 1)")
    print("=" * 60)
    print("[1/3] Initializing SQLite Memory & Audit Stores...")
    init_db()

    print("[2/3] Registering System Telemetry & Actuator Engines...")
    audit_logger.log("system_init", PermissionLevel.READ, "SUCCESS", details="Phase 1 subsystems initialized")

    print("[3/3] Launching JARVIS Desktop Interface HUD...")
    from jarvis.ui.app import run_app
    run_app()

if __name__ == "__main__":
    main()
