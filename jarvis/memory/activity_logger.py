import datetime
from jarvis.config.security import PermissionLevel
from jarvis.memory.db import get_db_connection

class AuditLogger:
    def __init__(self):
        self._listeners = []

    def add_listener(self, callback):
        self._listeners.append(callback)

    def log(self, action: str, level: PermissionLevel, status: str, target: str = "", details: str = ""):
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            conn = get_db_connection()
            with conn:
                conn.execute(
                    "INSERT INTO audit_log (action, level, target, status, details) VALUES (?, ?, ?, ?, ?)",
                    (action, int(level), target, status, details)
                )
        except Exception as e:
            print(f"[AuditLogger Error] Failed to write audit record: {e}")

        log_entry = f"[{timestamp}] [{status.upper()}] L{int(level)} {action} {('-> ' + target) if target else ''} - {details}"
        for listener in self._listeners:
            try:
                listener(log_entry)
            except Exception:
                pass

audit_logger = AuditLogger()
activity_logger = audit_logger
ActivityLogger = AuditLogger
