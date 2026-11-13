"""
JARVIS Memory Manager:
Persistent Long-Term Memory, User Preferences, Activity History Tracking,
and Contextual Anaphoric Reference Resolution ("that project", "document from yesterday", "same website").
"""
import os
import datetime
import time
from pathlib import Path
from jarvis.memory.db import get_db_connection
from jarvis.config.settings import AUTHORIZED_DIRECTORIES
from jarvis.config.security_policy import security_manager, PermissionLevel
from jarvis.memory.audit_logger import audit_logger

class MemoryManager:
    def __init__(self):
        self._init_defaults()

    def _init_defaults(self):
        """Seed useful default preferences if empty."""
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

    # -------------------------------------------------------------
    # Preferences Management (Searchable, Editable, Deletable)
    # -------------------------------------------------------------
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
        rows = conn.execute("SELECT key, value FROM preferences").fetchall()
        return {r["key"]: r["value"] for r in rows}

    # -------------------------------------------------------------
    # Activity History Tracking
    # -------------------------------------------------------------
    def record_activity(self, activity_type: str, entity_name: str, entity_path: str = "", details: str = ""):
        """Record an interaction event: 'project_open', 'file_read', 'website_visit', 'app_launch'."""
        try:
            conn = get_db_connection()
            with conn:
                conn.execute(
                    "INSERT INTO activity_history (activity_type, entity_name, entity_path, details) VALUES (?, ?, ?, ?)",
                    (activity_type, entity_name, entity_path, details)
                )
        except Exception as e:
            print(f"[MemoryManager Error] Failed to record activity: {e}")

    def get_recent_activities(self, activity_type: str = None, limit: int = 10) -> list[dict]:
        security_manager.check_permission("get_recent_activities", PermissionLevel.READ)
        conn = get_db_connection()
        query = "SELECT id, timestamp, activity_type, entity_name, entity_path, details FROM activity_history "
        params = []
        if activity_type:
            query += "WHERE activity_type = ? "
            params.append(activity_type)
        query += "ORDER BY id DESC LIMIT ?"
        params.append(limit)

        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    def get_last_opened_project(self) -> dict | None:
        recent = self.get_recent_activities(activity_type="project_open", limit=1)
        return recent[0] if recent else None

    def get_last_visited_website(self) -> dict | None:
        recent = self.get_recent_activities(activity_type="website_visit", limit=1)
        return recent[0] if recent else None

    def get_last_read_document(self) -> dict | None:
        recent = self.get_recent_activities(activity_type="file_read", limit=1)
        return recent[0] if recent else None

    def get_last_opened_folder(self) -> dict | None:
        recent = self.get_recent_activities(activity_type="folder_access", limit=1)
        return recent[0] if recent else None

    # -------------------------------------------------------------
    # Temporal Document Lookup ("from yesterday")
    # -------------------------------------------------------------
    def find_documents_from_date(self, days_ago: int = 1, base_dirs: list[str] = None) -> list[dict]:
        """
        Scan authorized folders for files modified within target day range.
        e.g., days_ago=1 searches files modified yesterday (00:00 to 23:59).
        """
        security_manager.check_permission("find_documents_from_date", PermissionLevel.READ)
        target_dirs = base_dirs or [os.path.normpath(d) for d in AUTHORIZED_DIRECTORIES if os.path.exists(d)]
        
        now = datetime.datetime.now()
        target_date = (now - datetime.timedelta(days=days_ago)).date()
        start_ts = datetime.datetime.combine(target_date, datetime.time.min).timestamp()
        end_ts = datetime.datetime.combine(target_date, datetime.time.max).timestamp()

        candidates = []
        for bdir in target_dirs:
            if not os.path.exists(bdir):
                continue
            for root, dirs, files in os.walk(bdir):
                dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("node_modules", "__pycache__", "venv")]
                for fname in files:
                    if fname.startswith("."):
                        continue
                    fpath = os.path.join(root, fname)
                    try:
                        mtime = os.path.getmtime(fpath)
                        if start_ts <= mtime <= end_ts:
                            candidates.append({
                                "path": fpath,
                                "filename": fname,
                                "mtime": mtime,
                                "mtime_formatted": datetime.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")
                            })
                    except (OSError, PermissionError):
                        continue

        candidates.sort(key=lambda x: x["mtime"], reverse=True)
        return candidates

    # -------------------------------------------------------------
    # Contextual & Anaphoric Reference Resolution
    # -------------------------------------------------------------
    def resolve_contextual_reference(self, text: str) -> dict | None:
        """
        Resolves phrases like:
          - "that project" / "the project we discussed" / "open the same project"
          - "the document from yesterday" / "document I was working on yesterday"
          - "the file we discussed earlier" / "that document" / "that file"
          - "the same website again" / "that website"
        """
        t_low = text.lower().strip()

        # 1. Project Reference
        if any(p in t_low for p in ("that project", "the project we discussed", "the project from earlier", "same project")):
            last_proj = self.get_last_opened_project()
            if last_proj:
                return {
                    "type": "project",
                    "name": last_proj["entity_name"],
                    "path": last_proj["entity_path"],
                    "reference": "last_opened_project"
                }

        # 2. Document from Yesterday
        if any(p in t_low for p in ("document from yesterday", "working on yesterday", "file from yesterday", "from yesterday")):
            yesterday_docs = self.find_documents_from_date(days_ago=1)
            if yesterday_docs:
                return {
                    "type": "document",
                    "path": yesterday_docs[0]["path"],
                    "filename": yesterday_docs[0]["filename"],
                    "candidates": yesterday_docs,
                    "reference": "document_from_yesterday"
                }
            else:
                # Fallback: check most recent document accessed in history
                last_doc = self.get_last_read_document()
                if last_doc:
                    return {
                        "type": "document",
                        "path": last_doc["entity_path"],
                        "filename": last_doc["entity_name"],
                        "reference": "recent_document_fallback"
                    }

        # 3. Document/File discussed earlier ("that document", "that file", "the file we discussed")
        if any(p in t_low for p in ("that document", "that file", "file we discussed", "document we discussed", "discussed earlier")):
            last_doc = self.get_last_read_document()
            if last_doc:
                return {
                    "type": "document",
                    "path": last_doc["entity_path"],
                    "filename": last_doc["entity_name"],
                    "reference": "last_read_document"
                }

        # 4. Website ("same website again", "that website", "that site")
        if any(p in t_low for p in ("same website again", "that website", "that site", "open the same site", "the same website")):
            last_site = self.get_last_visited_website()
            if last_site:
                return {
                    "type": "website",
                    "url": last_site["entity_path"],
                    "name": last_site["entity_name"],
                    "reference": "last_visited_website"
                }

        # 5. Folder reference ("so open the folder", "open the folder", "that folder", "the folder we discussed")
        if any(p in t_low for p in ("so open the folder", "open the folder", "that folder", "the folder")):
            last_fld = self.get_last_opened_folder()
            if last_fld:
                return {
                    "type": "folder",
                    "path": last_fld["entity_path"],
                    "name": last_fld["entity_name"],
                    "reference": "last_opened_folder"
                }

        return None

memory_manager = MemoryManager()
