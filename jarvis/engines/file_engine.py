"""
JARVIS File Intelligence Engine:
Searching, indexing, document reading (PDF, DOCX, Code, Text),
extractive summarization, and project discovery within authorized directory boundaries.
"""
import os
import datetime
from pathlib import Path
import pymupdf
import docx
from jarvis.config.settings import AUTHORIZED_DIRECTORIES
from jarvis.config.security_policy import security_manager, PermissionLevel
from jarvis.memory.audit_logger import audit_logger
from jarvis.memory.db import get_db_connection

class FileEngine:
    def __init__(self):
        self.authorized_dirs = [os.path.normpath(d) for d in AUTHORIZED_DIRECTORIES if os.path.exists(d)]

    def resolve_folder_path(self, folder_name: str) -> str:
        """Resolve common folder alias to absolute filesystem path, handling OneDrive setups."""
        f_low = folder_name.lower().strip()
        if "desktop" in f_low:
            onedrive_d = Path.home() / "OneDrive" / "Desktop"
            if onedrive_d.exists():
                return str(onedrive_d)
            return str(Path.home() / "Desktop")
        elif "document" in f_low:
            onedrive_doc = Path.home() / "OneDrive" / "Documents"
            if onedrive_doc.exists():
                return str(onedrive_doc)
            return str(Path.home() / "Documents")
        elif "download" in f_low:
            return str(Path.home() / "Downloads")
        elif "project" in f_low or "workspace" in f_low:
            from jarvis.config.settings import WORKSPACE_DIR
            return str(WORKSPACE_DIR)
        return str(Path.home())

    def list_folder_files(self, folder: str = "desktop", extension: str = "") -> list[dict]:
        """List files in target directory, optionally filtered by extension."""
        target_dir = self.resolve_folder_path(folder)
        ext = extension.lower().strip()
        if ext and not ext.startswith("."):
            ext = f".{ext}"
        types = [ext] if ext else None
        return self.search_files(file_types=types, base_dirs=[target_dir], limit=25)

    def search_files(self, query: str = "", file_types: list[str] = None, base_dirs: list[str] = None, limit: int = 30) -> list[dict]:
        """
        Fast disk search within authorized directories by filename, query string, or file extension.
        Sorted by modification time (most recent first).
        """
        security_manager.check_permission("search_files", PermissionLevel.READ)
        target_dirs = base_dirs or self.authorized_dirs
        query_lower = query.lower().strip()
        types_lower = [t.lower() if t.startswith(".") else f".{t.lower()}" for t in file_types] if file_types else []

        matches = []
        for bdir in target_dirs:
            if not os.path.exists(bdir):
                continue
            for root, dirs, files in os.walk(bdir):
                # Skip hidden directories like .git, node_modules, __pycache__
                dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("node_modules", "__pycache__", "venv", ".venv")]
                for fname in files:
                    if fname.startswith("."):
                        continue
                    ext = os.path.splitext(fname)[1].lower()
                    if types_lower and ext not in types_lower:
                        continue
                    if query_lower and query_lower not in fname.lower():
                        continue

                    fpath = os.path.join(root, fname)
                    try:
                        stat = os.stat(fpath)
                        matches.append({
                            "path": fpath,
                            "filename": fname,
                            "ext": ext,
                            "size": stat.st_size,
                            "mtime": stat.st_mtime,
                            "mtime_formatted": datetime.datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                        })
                    except (OSError, PermissionError):
                        continue

        # Sort descending by mtime (newest first)
        matches.sort(key=lambda x: x["mtime"], reverse=True)
        results = matches[:limit]
        audit_logger.log("search_files", PermissionLevel.READ, "SUCCESS", query, f"Found {len(results)} matches")
        return results

    def search_folders(self, query: str = "", base_dirs: list[str] = None, limit: int = 15) -> list[dict]:
        """
        Fast disk search within authorized directories specifically for folders/directories.
        Matches query against folder name.
        """
        security_manager.check_permission("search_folders", PermissionLevel.READ)
        target_dirs = base_dirs or self.authorized_dirs
        query_lower = query.lower().strip()
        matches = []
        for bdir in target_dirs:
            if not os.path.exists(bdir):
                continue
            for root, dirs, _ in os.walk(bdir):
                dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("node_modules", "__pycache__", "venv", ".venv")]
                for dname in dirs:
                    if query_lower in dname.lower():
                        dpath = os.path.join(root, dname)
                        try:
                            stat = os.stat(dpath)
                            matches.append({
                                "path": dpath,
                                "name": dname,
                                "mtime": stat.st_mtime,
                                "mtime_formatted": datetime.datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                            })
                        except (OSError, PermissionError):
                            continue
        matches.sort(key=lambda x: x["mtime"], reverse=True)
        results = matches[:limit]
        audit_logger.log("search_folders", PermissionLevel.READ, "SUCCESS", query, f"Found {len(results)} folders")
        return results

    def open_folder(self, folder_query_or_path: str) -> tuple[bool, str]:
        """
        Open a directory in native Windows File Explorer.
        Accepts an absolute path or a folder name to resolve.
        """
        import subprocess
        security_manager.check_permission("open_folder", PermissionLevel.NORMAL_CONTROL, target=folder_query_or_path)
        path = folder_query_or_path.strip().strip("'\"")

        if os.path.isabs(path) and os.path.isdir(path):
            target_path = path
        else:
            alias_path = self.resolve_folder_path(path)
            if os.path.exists(alias_path) and path.lower() in ("desktop", "documents", "downloads", "workspace"):
                target_path = alias_path
            else:
                results = self.search_folders(path, limit=1)
                if results:
                    target_path = results[0]["path"]
                else:
                    return False, f"folder '{path}' not found on laptop"

        try:
            os.startfile(target_path)
            audit_logger.log("open_folder", PermissionLevel.NORMAL_CONTROL, "SUCCESS", target_path, "Opened in Explorer")
            return True, f"opened folder '{os.path.basename(target_path)}'"
        except Exception:
            try:
                subprocess.Popen(["explorer.exe", target_path])
                audit_logger.log("open_folder", PermissionLevel.NORMAL_CONTROL, "SUCCESS", target_path, "Opened via explorer.exe")
                return True, f"opened folder '{os.path.basename(target_path)}'"
            except Exception as e2:
                audit_logger.log("open_folder", PermissionLevel.NORMAL_CONTROL, "FAILED", target_path, str(e2))
                return False, f"failed to open folder '{path}': {e2}"

    def find_latest_file(self, query: str = "", extension: str = None) -> dict | None:
        """Find the most recently modified file matching a query or extension."""
        extensions = [extension] if extension else None
        results = self.search_files(query=query, file_types=extensions, limit=10)
        return results[0] if results else None

    def read_document(self, file_path: str) -> dict:
        """
        Extract text from PDF, DOCX, code, or plaintext files.
        Enforces path sandboxing policy.
        """
        security_manager.check_permission("read_document", PermissionLevel.READ, target=file_path)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        ext = os.path.splitext(file_path)[1].lower()
        filename = os.path.basename(file_path)
        raw_text = ""
        meta = {"pages": 1, "type": ext}

        if ext == ".pdf":
            doc = pymupdf.open(file_path)
            meta["pages"] = len(doc)
            page_texts = [page.get_text() for page in doc]
            raw_text = "\n".join(page_texts)
            doc.close()

        elif ext in (".docx", ".doc"):
            doc = docx.Document(file_path)
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            raw_text = "\n".join(paragraphs)

        else:
            # Code, markdown, csv, or plain text
            for encoding in ("utf-8", "latin-1", "cp1252"):
                try:
                    with open(file_path, "r", encoding=encoding, errors="replace") as f:
                        raw_text = f.read()
                    break
                except Exception:
                    continue

        audit_logger.log("read_document", PermissionLevel.READ, "SUCCESS", filename, f"Read {len(raw_text)} chars")
        return {
            "path": file_path,
            "filename": filename,
            "ext": ext,
            "text": raw_text.strip(),
            "meta": meta
        }

    def summarize_document(self, file_path: str, max_sentences: int = 5) -> dict:
        """
        Summarizes key contents of a document.
        Returns document location, total length, and extracted summary bullet points.
        """
        doc_data = self.read_document(file_path)
        full_text = doc_data["text"]

        if not full_text:
            return {
                "path": file_path,
                "filename": doc_data["filename"],
                "summary": "Document appears to be empty.",
                "key_points": []
            }

        # Clean sentences
        import re
        raw_sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', full_text) if len(s.strip()) > 20]
        
        # Pick prominent sentences (heading-like, summary keywords, or first paragraphs)
        key_sentences = []
        for s in raw_sentences:
            s_low = s.lower()
            if any(k in s_low for k in ("conclusion", "summary", "report", "finding", "result", "objective", "key", "overview")):
                key_sentences.append(s)
            if len(key_sentences) >= max_sentences:
                break

        if len(key_sentences) < 3:
            key_sentences.extend(raw_sentences[:(max_sentences - len(key_sentences))])

        summary_text = " ".join(key_sentences[:max_sentences])
        return {
            "path": file_path,
            "filename": doc_data["filename"],
            "total_chars": len(full_text),
            "summary": summary_text,
            "key_points": key_sentences[:max_sentences]
        }

    def find_project_directory(self, project_name: str) -> str | None:
        """
        Locates the root folder of a project across authorized directories (e.g. 'FoodZone').
        """
        security_manager.check_permission("find_project_directory", PermissionLevel.READ)
        target = project_name.lower().strip()
        for base_dir in self.authorized_dirs:
            if not os.path.exists(base_dir):
                continue
            for root, dirs, _ in os.walk(base_dir):
                dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("node_modules", "__pycache__", "venv")]
                for d in dirs:
                    if target in d.lower():
                        match_path = os.path.join(root, d)
                        audit_logger.log("find_project_directory", PermissionLevel.READ, "SUCCESS", project_name, match_path)
                        return match_path
        return None

    def find_files_in_project(self, project_dir: str, extension: str = ".py") -> list[str]:
        """Find all files with specified extension in a project directory."""
        security_manager.check_permission("find_files_in_project", PermissionLevel.READ, target=project_dir)
        ext = extension.lower() if extension.startswith(".") else f".{extension.lower()}"
        matched = []
        for root, dirs, files in os.walk(project_dir):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("node_modules", "__pycache__", "venv")]
            for f in files:
                if f.lower().endswith(ext):
                    matched.append(os.path.join(root, f))
        return matched

    def create_directory(self, dir_name: str, parent_path: str = None) -> str:
        """
        Create a new folder within authorized Documents, Desktop, or Workspace.
        Level 3 (Modification) operation.
        """
        if parent_path is None:
            # Default to user's Documents
            parent_path = str(Path.home() / "Documents")

        target_path = os.path.normpath(os.path.join(parent_path, dir_name))
        security_manager.check_permission("create_directory", PermissionLevel.MODIFICATION, target=target_path)

        os.makedirs(target_path, exist_ok=True)
        verified = os.path.isdir(target_path)
        audit_logger.log(
            "create_directory",
            PermissionLevel.MODIFICATION,
            "SUCCESS" if verified else "FAILED",
            target_path
        )
        return target_path

    def index_files(self):
        """Index all files in authorized folders into SQLite file_index for instant retrieval."""
        security_manager.check_permission("index_files", PermissionLevel.READ)
        conn = get_db_connection()
        records = []
        for bdir in self.authorized_dirs:
            if not os.path.exists(bdir):
                continue
            for root, dirs, files in os.walk(bdir):
                dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("node_modules", "__pycache__", "venv")]
                for fname in files:
                    fpath = os.path.join(root, fname)
                    try:
                        stat = os.stat(fpath)
                        ext = os.path.splitext(fname)[1].lower()
                        records.append((fpath, fname, ext, stat.st_size, stat.st_mtime))
                    except (OSError, PermissionError):
                        continue

        with conn:
            conn.executemany("""
                INSERT OR REPLACE INTO file_index (path, filename, ext, size, mtime)
                VALUES (?, ?, ?, ?, ?)
            """, records)
        audit_logger.log("index_files", PermissionLevel.READ, "SUCCESS", details=f"Indexed {len(records)} files")
        return len(records)

file_engine = FileEngine()
