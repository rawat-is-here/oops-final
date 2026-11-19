import os
import datetime
import time
from pathlib import Path
from jarvis.memory.db import get_db_connection
from jarvis.config.settings import AUTHORIZED_DIRECTORIES
from jarvis.config.security import security_manager, PermissionLevel
from jarvis.memory.activity_logger import audit_logger

class MemoryManager:
    def __init__(self):
        self._init_defaults()

    def _init_defaults(self):
        defaults = {
            "preferred_browser": "Chrome",
            "preferred_editor": "VS Code",
            "preferred_pomodoro_site": "https://pomofocus.io",
            "preferred_search_engine": "Google",
            "study_mode_keep_apps": "chrome,code",
        }
        conn = get_db_connection()
        with conn:
            for k, v in defaults.items():
                conn.execute("INSERT OR IGNORE INTO preferences (key, value) VALUES (?, ?)", (k, v))

    def set_preference(self, key: str, value: str):
        security_manager.check_permission("set_preference", PermissionLevel.MODIFICATION)
        conn = get_db_connection()
        with conn:
            conn.execute(
                "INSERT INTO preferences (key, value, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=CURRENT_TIMESTAMP",
                (key.strip().lower(), str(value).strip())
            )
        audit_logger.log("set_preference", PermissionLevel.MODIFICATION, "SUCCESS", key, str(value))

    def get_preference(self, key: str, default: str = None) -> str:
        security_manager.check_permission("get_preference", PermissionLevel.READ)
        conn = get_db_connection()
        row = conn.execute("SELECT value FROM preferences WHERE key = ?", (key.strip().lower(),)).fetchone()
        return row[0] if row else default

    def delete_preference(self, key: str) -> bool:
        security_manager.check_permission("delete_preference", PermissionLevel.MODIFICATION)
        conn = get_db_connection()
        with conn:
            cursor = conn.execute("DELETE FROM preferences WHERE key = ?", (key.strip().lower(),))
            deleted = cursor.rowcount > 0
        audit_logger.log("delete_preference", PermissionLevel.MODIFICATION, "SUCCESS" if deleted else "WARNING", key)
        return deleted

    def list_preferences(self) -> dict:
        security_manager.check_permission("list_preferences", PermissionLevel.READ)
        conn = get_db_connection()
        rows = conn.execute("SELECT key, value FROM preferences ORDER BY key ASC").fetchall()
        return {r[0]: r[1] for r in rows}

    def record_activity(self, activity_type: str, entity_name: str, entity_path: str = None, details: str = None):
        try:
            conn = get_db_connection()
            with conn:
                conn.execute(
                    "INSERT INTO activity_history (activity_type, entity_name, entity_path, details) "
                    "VALUES (?, ?, ?, ?)",
                    (activity_type, entity_name, entity_path, details)
                )
        except Exception as e:
            print(f"[MemoryManager Error] Failed to record activity: {e}")

    def get_last_accessed_file(self) -> dict:
        conn = get_db_connection()
        row = conn.execute(
            "SELECT entity_name, entity_path, timestamp FROM activity_history "
            "WHERE activity_type IN ('file_found', 'file_read', 'file_write', 'file_download') "
            "ORDER BY timestamp DESC LIMIT 1"
        ).fetchone()
        if row:
            return {"entity_name": row[0], "entity_path": row[1], "timestamp": row[2]}
        return None

    def get_last_opened_folder(self) -> dict:
        conn = get_db_connection()
        row = conn.execute(
            "SELECT entity_name, entity_path, timestamp FROM activity_history "
            "WHERE activity_type = 'folder_access' "
            "ORDER BY timestamp DESC LIMIT 1"
        ).fetchone()
        if row:
            return {"entity_name": row[0], "entity_path": row[1], "timestamp": row[2]}
        return None

    def get_recent_activities(self, limit: int = 10, activity_type: str = None) -> list:
        conn = get_db_connection()
        if activity_type:
            rows = conn.execute(
                "SELECT activity_type, entity_name, entity_path, details, timestamp "
                "FROM activity_history WHERE activity_type = ? "
                "ORDER BY timestamp DESC LIMIT ?",
                (activity_type, limit)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT activity_type, entity_name, entity_path, details, timestamp "
                "FROM activity_history ORDER BY timestamp DESC LIMIT ?",
                (limit,)
            ).fetchall()
        return [
            {
                "activity_type": r[0],
                "entity_name": r[1],
                "entity_path": r[2],
                "details": r[3],
                "timestamp": r[4]
            }
            for r in rows
        ]

    def resolve_anaphoric_reference(self, phrase: str) -> dict:
        p_low = phrase.lower().strip()
        last_file = self.get_last_accessed_file()
        last_folder = self.get_last_opened_folder()

        if any(w in p_low for w in ("that folder", "this folder", "the folder", "active folder", "same folder", "in that folder", "in the folder")):
            if last_folder:
                return {
                    "type": "folder",
                    "entity_name": last_folder["entity_name"],
                    "entity_path": last_folder["entity_path"],
                    "resolved": True
                }

        if any(w in p_low for w in ("that file", "this file", "the file", "that document", "this document", "the document", "that one", "it")):
            if last_file:
                return {
                    "type": "file",
                    "entity_name": last_file["entity_name"],
                    "entity_path": last_file["entity_path"],
                    "resolved": True
                }

        if any(w in p_low for w in ("yesterday", "last night", "prior day")):
            yesterday_str = (datetime.date.today() - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
            conn = get_db_connection()
            row = conn.execute(
                "SELECT entity_name, entity_path FROM activity_history "
                "WHERE date(timestamp) = ? ORDER BY timestamp DESC LIMIT 1",
                (yesterday_str,)
            ).fetchone()
            if row:
                return {
                    "type": "historic",
                    "entity_name": row[0],
                    "entity_path": row[1],
                    "resolved": True
                }

        if any(w in p_low for w in ("that website", "that page", "the website", "same site")):
            conn = get_db_connection()
            row = conn.execute(
                "SELECT entity_name, entity_path FROM activity_history "
                "WHERE activity_type = 'website_visit' ORDER BY timestamp DESC LIMIT 1"
            ).fetchone()
            if row:
                return {
                    "type": "website",
                    "entity_name": row[0],
                    "entity_path": row[1],
                    "resolved": True
                }

        return {"resolved": False, "note": "Could not resolve anaphoric entity from activity history."}

    def clear_session_memory(self):
        conn = get_db_connection()
        with conn:
            conn.execute("DELETE FROM activity_history")
            conn.execute("DELETE FROM conversations")
        audit_logger.log("clear_session_memory", PermissionLevel.MODIFICATION, "SUCCESS", details="Cleared session memory")

memory_manager = MemoryManager()
