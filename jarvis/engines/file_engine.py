"""
R-CHER File Intelligence Engine — OOP C++ Architecture
=======================================================
Designed following C++ OOP principles:
  - ABSTRACTION    : FileEngineBase ABC defines the pure virtual interface
  - ENCAPSULATION  : Private/protected members (_authorized_dirs, _SKIP_DIRS)
  - INHERITANCE    : Specialised subclasses inherit from FileEngineBase
  - POLYMORPHISM   : FileEngine façade dispatches at runtime via type hierarchy

Class Hierarchy (mirrors a C++ pure-virtual class tree):
  FileEngineBase          ← abstract base  (like C++ ABC with pure virtuals)
    ├─ FileNavigator      ← directory traversal, path resolution, listing
    ├─ FileSearchEngine   ← fuzzy search, metadata, indexing
    ├─ DocumentReader     ← PDF / DOCX / TXT / Markdown extraction + summary
    ├─ MediaFileHandler   ← open audio / video / images in native apps
    ├─ CodeFileHandler    ← open code / scripts in VS Code / editor
    └─ FileOperationsEngine ← copy, move, rename, delete, create, watch, tree

  FileEngine (Façade/Composite) ← single import point, owns all subsystems
"""

from __future__ import annotations

import os
import re
import shutil
import datetime
import difflib
import subprocess
import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional

import pymupdf
import docx

from jarvis.config.settings import AUTHORIZED_DIRECTORIES
from jarvis.config.security_policy import security_manager, PermissionLevel
from jarvis.memory.audit_logger import audit_logger
from jarvis.memory.db import get_db_connection

# ─────────────────────────────────────────────────────────────────────────────
# MODULE-LEVEL CONSTANTS  (encapsulated, not leaked to callers)
# ─────────────────────────────────────────────────────────────────────────────
_SKIP_DIRS: frozenset[str] = frozenset({
    "node_modules", "__pycache__", "venv", ".venv", ".git", ".idea", "dist", "build",
    "$recycle.bin", "$winreagent", "system volume information", "windows", "appdata", "config.msi",
    "program files", "program files (x86)", "programdata", "msocache", "recovery", "perflogs",
    "xampp", "mingw", "python314", "site-packages", "virtual machines"
})


# ─────────────────────────────────────────────────────────────────────────────
# ABSTRACT BASE CLASS  —  Pure Virtual Interface (C++ ABC equivalent)
# ─────────────────────────────────────────────────────────────────────────────
class FileEngineBase(ABC):
    """
    Abstract interface for all file-engine subsystems.
    Mirrors a C++ class with pure virtual methods — subclasses MUST implement
    every @abstractmethod or they cannot be instantiated.
    """

    # Protected class-level attribute shared by all subclasses (encapsulation)
    _authorized_dirs: list[str] = []

    @classmethod
    def _init_authorized_dirs(cls) -> None:
        """Initialise shared authorised directory list (called once by FileEngine)."""
        cls._authorized_dirs = [
            os.path.normpath(d) for d in AUTHORIZED_DIRECTORIES if os.path.exists(d)
        ]

    @staticmethod
    def _is_hidden(name: str) -> bool:
        """Encapsulated helper: returns True for hidden / skip directories."""
        return name.startswith(".") or name.lower() in _SKIP_DIRS

    @abstractmethod
    def get_subsystem_name(self) -> str:
        """Pure virtual: return the human-readable name of this subsystem."""
        ...


# ─────────────────────────────────────────────────────────────────────────────
# 1. FileNavigator  —  Directory traversal, path resolution, listing
# ─────────────────────────────────────────────────────────────────────────────
class FileNavigator(FileEngineBase):
    """
    Handles directory traversal, path aliasing, and listing.
    Encapsulates: _resolve_onedrive_path, _get_stat_dict
    Inherits: FileEngineBase (abstract interface)
    """

    def get_subsystem_name(self) -> str:
        return "FileNavigator"

    @staticmethod
    def get_desktop_dir() -> Path:
        """Encapsulated helper: returns user's primary Desktop (OneDrive prioritized)."""
        from jarvis.config.settings import DESKTOP_DIR
        return DESKTOP_DIR

    @staticmethod
    def get_documents_dir() -> Path:
        """Encapsulated helper: returns user's primary Documents (OneDrive prioritized)."""
        from jarvis.config.settings import DOCUMENTS_DIR
        return DOCUMENTS_DIR

    @staticmethod
    def get_downloads_dir() -> Path:
        return Path.home() / "Downloads"

    @staticmethod
    def _resolve_onedrive_path(candidate: Path) -> str:
        """Return OneDrive-aware path if it exists, else fallback."""
        onedrive = Path.home() / "OneDrive" / candidate.name
        return str(onedrive if onedrive.exists() else Path.home() / candidate.name)

    @staticmethod
    def _get_stat_dict(path: str) -> dict:
        """Encapsulated stat extraction used across subclasses."""
        try:
            stat = os.stat(path)
            mtime = stat.st_mtime
            ctime = stat.st_ctime
            size = stat.st_size
            return {
                "size": size,
                "size_kb": round(size / 1024, 2),
                "mtime": mtime,
                "ctime": ctime,
                "mtime_formatted": datetime.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S"),
                "ctime_formatted": datetime.datetime.fromtimestamp(ctime).strftime("%Y-%m-%d %H:%M:%S"),
            }
        except (OSError, PermissionError):
            return {"size": 0, "size_kb": 0.0, "mtime": 0, "ctime": 0,
                    "mtime_formatted": "N/A", "ctime_formatted": "N/A"}

    def resolve_folder_path(self, folder_name: str) -> str:
        r"""
        Cognitive C++ OOP folder resolution adhering to user hierarchy:
        1. Exact absolute path check
        2. Exact standard container aliases (when query is solely about the container)
        3. Prepositional Parent-Child decomposition (e.g. "scratch folder on desktop", "demo days on desktop")
        4. Drive roots and drive subfolders (D:\Virtual Machines, E:\College Life)
        5. Direct child scanning across Desktop, Documents, Downloads, and Workspace
        6. Substring / Token match against all known child folders
        7. Fallback to container root only when no child name is present
        """
        if not folder_name:
            return str(self.get_desktop_dir())

        raw = str(folder_name).strip().strip("'\"")

        # 1. Is it already a valid absolute directory?
        if os.path.isabs(raw) and os.path.isdir(raw):
            return os.path.normpath(raw)

        desktop = self.get_desktop_dir()
        documents = self.get_documents_dir()
        downloads = self.get_downloads_dir()
        from jarvis.config.settings import WORKSPACE_DIR

        f_low = raw.lower().replace("\\", "/").strip()

        # 2. Exact standard container aliases (when query is solely about the container)
        CONTAINER_ALIASES = {
            "desktop": str(desktop), "the desktop": str(desktop), "my desktop": str(desktop),
            "onedrive desktop": str(desktop), "one drive desktop": str(desktop), "onedrive/desktop": str(desktop),
            "document": str(documents), "documents": str(documents), "my documents": str(documents),
            "onedrive documents": str(documents), "one drive documents": str(documents),
            "download": str(downloads), "downloads": str(downloads), "my downloads": str(downloads),
            "workspace": str(WORKSPACE_DIR), "project": str(WORKSPACE_DIR), "scratch se": str(WORKSPACE_DIR),
            "d drive": "D:\\", "drive d": "D:\\", "d:": "D:\\", "d:\\": "D:\\",
            "e drive": "E:\\", "drive e": "E:\\", "e:": "E:\\", "e:\\": "E:\\",
            "c drive": "C:\\", "drive c": "C:\\", "c:": "C:\\", "c:\\": "C:\\"
        }
        if f_low in CONTAINER_ALIASES:
            return CONTAINER_ALIASES[f_low]

        # 3. Prepositional Parent-Child decomposition (e.g. "scratch folder on desktop", "demo days on desktop")
        prep_match = re.search(r'^(.*?)\s+\b(on|in|inside|under|at|from)\s+(.+)$', f_low)
        prep_match_inv = re.search(r'^\b(on|in|inside|under|at|from)\s+([a-z0-9_\s:]+?)\s+(?:open\s+)?(folder\s+)?(.+)$', f_low)

        child_raw, parent_raw = None, None
        if prep_match:
            child_raw = prep_match.group(1).strip()
            parent_raw = prep_match.group(3).strip()
        elif prep_match_inv:
            parent_raw = prep_match_inv.group(2).strip()
            child_raw = prep_match_inv.group(4).strip()

        if child_raw and parent_raw:
            clean_child = re.sub(r'\b(open|launch|folder|directory|the|a|an|my)\b', '', child_raw).strip()
            parent_dir = None
            if any(w in parent_raw for w in ('desktop', 'one drive desktop', 'onedrive desktop')):
                parent_dir = desktop
            elif any(w in parent_raw for w in ('document', 'documents')):
                parent_dir = documents
            elif any(w in parent_raw for w in ('download', 'downloads')):
                parent_dir = downloads
            elif any(w in parent_raw for w in ('d drive', 'drive d', 'd:')):
                parent_dir = Path('D:\\')
            elif any(w in parent_raw for w in ('e drive', 'drive e', 'e:')):
                parent_dir = Path('E:\\')
            elif any(w in parent_raw for w in ('c drive', 'drive c', 'c:')):
                parent_dir = Path('C:\\')

            if parent_dir and parent_dir.exists():
                if clean_child:
                    # Exact match
                    for entry in os.scandir(parent_dir):
                        if entry.is_dir() and entry.name.lower() == clean_child:
                            return entry.path
                    # Containment match (e.g. 'scratch' in 'scratch se')
                    for entry in os.scandir(parent_dir):
                        if entry.is_dir() and not self._is_hidden(entry.name):
                            e_low = entry.name.lower()
                            if clean_child in e_low or e_low in clean_child:
                                return entry.path
                    # Token set overlap
                    c_set = set(clean_child.split())
                    for entry in os.scandir(parent_dir):
                        if entry.is_dir() and not self._is_hidden(entry.name):
                            e_set = set(entry.name.lower().replace('-', ' ').replace('_', ' ').split())
                            if c_set.issubset(e_set) or e_set.issubset(c_set):
                                return entry.path
                return str(parent_dir)

        # 4. Drive root and drive subfolder handling (e.g. "D:", "D drive", "E:\College Life", "virtual machines on d")
        drive_match = re.search(r'\b([a-zA-Z])(?:\:|\s*(?:drive|disk))\b', f_low) or re.search(r'\b(?:drive|disk)\s*([a-zA-Z])\b', f_low)
        if drive_match:
            d_letter = drive_match.group(1).upper()
            d_root = f"{d_letter}:\\"
            if os.path.exists(d_root):
                clean_sub = f_low
                clean_sub = re.sub(r'\b([a-zA-Z])(?:\:|\s*(?:drive|disk))\b', '', clean_sub)
                clean_sub = re.sub(r'\b(?:drive|disk)\s*([a-zA-Z])\b', '', clean_sub)
                clean_sub = clean_sub.replace("\\", " ").replace("/", " ")
                clean_sub = re.sub(r'\b(in|on|at|the|folder|directory|a|an)\b', '', clean_sub).strip()
                if clean_sub:
                    try:
                        for entry in os.scandir(d_root):
                            if entry.is_dir() and not self._is_hidden(entry.name):
                                if clean_sub in entry.name.lower() or entry.name.lower() in clean_sub:
                                    return entry.path
                    except Exception:
                        pass
                    cand = os.path.join(d_root, clean_sub)
                    if os.path.exists(cand):
                        return cand
                return d_root

        # 5. Direct relative path or simple child of known roots
        for prefix, hub in [
            ('desktop/', desktop), ('onedrive desktop/', desktop), ('one drive desktop/', desktop),
            ('documents/', documents), ('onedrive documents/', documents), ('downloads/', downloads)
        ]:
            if f_low.startswith(prefix):
                sub = raw[len(prefix):].strip('/\\')
                cand = hub / sub
                if cand.exists() and cand.is_dir():
                    return str(cand.resolve())
                # Case-insensitive path resolution for sub components
                curr = hub
                parts = [p for p in re.split(r'[/\\/]+', sub) if p]
                matched_all = True
                for part in parts:
                    p_clean = part.lower().strip()
                    found = None
                    try:
                        for entry in os.scandir(curr):
                            if entry.is_dir() and entry.name.lower() == p_clean:
                                found = Path(entry.path)
                                break
                        if not found:
                            for entry in os.scandir(curr):
                                if entry.is_dir() and (p_clean in entry.name.lower() or entry.name.lower() in p_clean):
                                    found = Path(entry.path)
                                    break
                    except Exception:
                        pass
                    if found:
                        curr = found
                    else:
                        matched_all = False
                        break
                if matched_all and curr.is_dir():
                    return str(curr.resolve())

        for root in (desktop, documents, downloads, WORKSPACE_DIR):
            try:
                cand = root / raw
                if cand.exists() and cand.is_dir():
                    return str(cand.resolve())
            except Exception:
                pass

        # 6. Deep hierarchical subfolder scanning across hubs (BFS depth 1 to 3)
        clean_child = re.sub(r'\b(open|launch|folder|directory|the|a|an|my)\b', '', f_low).strip()
        if clean_child in CONTAINER_ALIASES:
            return CONTAINER_ALIASES[clean_child]

        if clean_child:
            for hub in (desktop, documents, downloads, WORKSPACE_DIR):
                if not hub.exists():
                    continue
                queue = [(hub, 1)]
                while queue:
                    current_dir, depth = queue.pop(0)
                    try:
                        for entry in os.scandir(current_dir):
                            if entry.is_dir() and not self._is_hidden(entry.name):
                                e_low = entry.name.lower()
                                if e_low == clean_child or clean_child in e_low or e_low in clean_child:
                                    return entry.path
                                if depth < 3:
                                    queue.append((Path(entry.path), depth + 1))
                    except Exception:
                        pass

        # 7. Fallback based on broader keywords only if no specific child folder was matched
        if "desktop" in f_low:
            return str(desktop)
        if "document" in f_low:
            return str(documents)
        if "download" in f_low:
            return str(downloads)

        return ""

    def list_directory(self, path: str, show_hidden: bool = False, limit: int = 50) -> dict:
        """List all files and sub-folders at path with metadata."""
        security_manager.check_permission("list_directory", PermissionLevel.READ, target=path)
        resolved = path if (path and os.path.isabs(path)) else (self.resolve_folder_path(path) or str(self.get_desktop_dir()))
        if not os.path.isdir(resolved):
            return {"path": resolved, "files": [], "folders": [], "total": 0, "error": "Not a directory"}

        files_out, folders_out = [], []
        try:
            entries = list(os.scandir(resolved))
        except PermissionError:
            return {"path": resolved, "files": [], "folders": [], "total": 0, "error": "Permission denied"}

        for entry in entries:
            if not show_hidden and self._is_hidden(entry.name):
                continue
            stat_d = self._get_stat_dict(entry.path)
            if entry.is_file(follow_symlinks=False):
                ext = os.path.splitext(entry.name)[1].lower()
                files_out.append({"name": entry.name, "path": entry.path, "ext": ext, **stat_d})
            elif entry.is_dir(follow_symlinks=False):
                folders_out.append({"name": entry.name, "path": entry.path, **stat_d})

        files_out.sort(key=lambda x: x["mtime"], reverse=True)
        folders_out.sort(key=lambda x: x["name"].lower())
        audit_logger.log("list_directory", PermissionLevel.READ, "SUCCESS", resolved,
                         f"Listed {len(files_out)} files, {len(folders_out)} folders")
        return {"path": resolved, "files": files_out[:limit], "folders": folders_out[:limit],
                "total": len(files_out) + len(folders_out)}

    def get_file_tree(self, path: str, depth: int = 2) -> dict:
        """Return hierarchical directory tree up to depth levels."""
        security_manager.check_permission("get_file_tree", PermissionLevel.READ, target=path)
        resolved = self.resolve_folder_path(path) if not os.path.isabs(path) else path

        def _build(current: str, rem: int) -> dict:
            node = {"name": os.path.basename(current), "path": current, "children": []}
            if rem <= 0 or not os.path.isdir(current):
                return node
            try:
                for entry in sorted(os.scandir(current), key=lambda e: e.name.lower()):
                    if self._is_hidden(entry.name):
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        node["children"].append(_build(entry.path, rem - 1))
                    else:
                        node["children"].append({"name": entry.name, "path": entry.path, "children": []})
            except PermissionError:
                pass
            return node

        return _build(resolved, depth)

    def get_recent_files(self, n: int = 10, extensions: Optional[list[str]] = None) -> list[dict]:
        """Return the N most recently modified files across all authorized directories."""
        security_manager.check_permission("get_recent_files", PermissionLevel.READ)
        exts = {e.lower() if e.startswith(".") else f".{e.lower()}" for e in extensions} if extensions else None
        all_files: list[dict] = []
        for bdir in self._authorized_dirs:
            if not os.path.exists(bdir):
                continue
            for root, dirs, files in os.walk(bdir):
                dirs[:] = [d for d in dirs if not self._is_hidden(d)]
                for fname in files:
                    if fname.startswith("."):
                        continue
                    ext = os.path.splitext(fname)[1].lower()
                    if exts and ext not in exts:
                        continue
                    fpath = os.path.join(root, fname)
                    stat_d = self._get_stat_dict(fpath)
                    if stat_d["mtime"] > 0:
                        all_files.append({"filename": fname, "path": fpath, "ext": ext, **stat_d})
        all_files.sort(key=lambda x: x["mtime"], reverse=True)
        return all_files[:n]

    def get_file_metadata(self, file_path: str) -> dict:
        """Return rich metadata for a single file."""
        security_manager.check_permission("get_file_metadata", PermissionLevel.READ, target=file_path)
        if not os.path.exists(file_path):
            return {"error": f"File not found: {file_path}"}
        stat_d = self._get_stat_dict(file_path)
        fname = os.path.basename(file_path)
        ext = os.path.splitext(fname)[1].lower()
        return {"filename": fname, "path": file_path, "ext": ext,
                "is_file": os.path.isfile(file_path), "is_dir": os.path.isdir(file_path), **stat_d}


# ─────────────────────────────────────────────────────────────────────────────
# 2. FileSearchEngine  —  Fuzzy search + indexing
# ─────────────────────────────────────────────────────────────────────────────
class FileSearchEngine(FileEngineBase):
    """Fuzzy filename search, folder search, and SQLite-backed indexing."""

    def get_subsystem_name(self) -> str:
        return "FileSearchEngine"

    @staticmethod
    def _compute_match_confidence(query: str, candidate_name: str) -> float:
        """Encapsulated confidence scorer [0.0–1.0]."""
        q = query.strip().lower()
        c = candidate_name.strip().lower()
        if not q or not c:
            return 0.0
        if q == c:
            return 1.0

        STOP = frozenset({"folder", "directory", "the", "a", "an", "file", "named", "called",
                          "on", "in", "desktop", "documents", "downloads", "my", "find", "show",
                          "search", "there", "is", "please", "open"})

        def tokenize(s: str) -> list[str]:
            return [w for w in re.split(r"[\s.\-_]+", s) if w not in STOP]

        q_toks, c_toks = tokenize(q), tokenize(c)
        q_clean = " ".join(q_toks) or q
        c_clean = " ".join(c_toks) or c
        if q_clean == c_clean:
            return 0.98

        q_set, c_set = set(q_toks), set(c_toks)
        common = q_set & c_set if (q_set and c_set) else set()
        matcher = difflib.SequenceMatcher(None, q_clean, c_clean)
        if not common and matcher.real_quick_ratio() < 0.50 and matcher.quick_ratio() < 0.50:
            return 0.0

        token_score = 0.0
        if q_set and c_set:
            exact_overlap = len(common) / max(len(q_set), 1)
            similar_words = 0.0
            for qw in q_set:
                best = max((difflib.SequenceMatcher(None, qw, cw).ratio() for cw in c_set), default=0.0)
                if best >= 0.70:
                    similar_words += best
            word_sim_ratio = similar_words / max(len(q_set), 1)
            token_score = max(exact_overlap, word_sim_ratio)

        seq_ratio = matcher.ratio()

        if len(q_toks) > 1:
            # Multi-word queries: rely primarily on token overlap (75%) + sequence ratio (25%)
            base_score = 0.75 * token_score + 0.25 * seq_ratio
        else:
            # Single token: direct sequence ratio or token score
            base_score = seq_ratio if token_score > 0 else (seq_ratio * 0.5 if seq_ratio < 0.60 else seq_ratio)
            if len(q_set) == 1:
                for qw in q_set:
                    if len(qw) >= 4 and any(qw in cw for cw in c_set):
                        base_score = max(base_score, 0.75)
                        break

        for ext in (".html", ".htm", ".txt", ".py", ".json", ".md", ".bat", ".pptx", ".pdf",
                    ".docx", ".cpp", ".h", ".hpp", ".js", ".ts", ".cs"):
            if ext in q:
                base_score = min(1.0, base_score + 0.15) if c.endswith(ext) else max(0.0, base_score - 0.20)
                break

        return round(min(1.0, max(0.0, base_score)), 3)

    def search_files(self, query: str = "", file_types=None, base_dirs=None,
                     limit: int = 30, min_confidence: float = 0.50,
                     folder_hint: Optional[str] = None) -> list[dict]:
        """Fast disk search within authorized dirs by filename, query, or extension."""
        security_manager.check_permission("search_files", PermissionLevel.READ)
        types_lower = ([t.lower() if t.startswith(".") else f".{t.lower()}" for t in file_types]
                       if file_types else [])
        query_strip = query.strip()
        matches: list[dict] = []

        # 1. Search folder_hint first if provided
        if folder_hint and os.path.isdir(folder_hint):
            for root, dirs, files in os.walk(folder_hint):
                dirs[:] = [d for d in dirs if not self._is_hidden(d)]
                for fname in files:
                    if fname.startswith("."):
                        continue
                    ext = os.path.splitext(fname)[1].lower()
                    if types_lower and ext not in types_lower:
                        continue
                    conf = self._compute_match_confidence(query_strip, fname) if query_strip else 1.0
                    if conf < min_confidence:
                        continue
                    fpath = os.path.join(root, fname)
                    try:
                        stat = os.stat(fpath)
                        matches.append({
                            "path": fpath, "filename": fname, "ext": ext,
                            "confidence": conf, "confidence_percent": round(conf * 100, 1),
                            "size": stat.st_size, "mtime": stat.st_mtime,
                            "mtime_formatted": datetime.datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                        })
                    except (OSError, PermissionError):
                        continue
            if matches and max(m["confidence"] for m in matches) >= 0.75:
                matches.sort(key=lambda x: (x["confidence"], x["mtime"]), reverse=True)
                return matches[:limit]

        # 2. Search entire system unless specific base_dirs provided
        if base_dirs:
            target_dirs = [base_dirs] if isinstance(base_dirs, str) else list(base_dirs)
        else:
            from jarvis.config.settings import DESKTOP_DIR, DOCUMENTS_DIR, DOWNLOADS_DIR, WORKSPACE_DIR, SYSTEM_DRIVES
            user_hubs = [
                str(DESKTOP_DIR), str(DOWNLOADS_DIR), str(DOCUMENTS_DIR), str(WORKSPACE_DIR),
                str(Path.home() / "Pictures"), str(Path.home() / "Music"), str(Path.home() / "Videos"),
            ]
            other_drives = [d for d in SYSTEM_DRIVES if os.path.exists(d) and not d.upper().startswith("C:")]
            c_user = os.path.join("C:\\", "Users", os.getenv("USERNAME", ""))
            target_dirs = list(dict.fromkeys(user_hubs + [c_user] + other_drives))

        for bdir in target_dirs:
            if not os.path.exists(bdir):
                continue
            is_drive_root = (len(bdir.rstrip("\\/")) <= 2 and (bdir.endswith(":\\") or bdir.endswith(":")))
            is_user_root = (os.path.normpath(bdir) == os.path.normpath(os.path.join("C:\\", "Users", os.getenv("USERNAME", ""))))
            base_depth = bdir.count(os.sep)
            for root, dirs, files in os.walk(bdir):
                depth = root.count(os.sep) - base_depth
                if (is_drive_root and depth > 4) or (is_user_root and depth > 1):
                    dirs[:] = []
                    continue
                dirs[:] = [d for d in dirs if not self._is_hidden(d)]
                for fname in files:
                    if fname.startswith("."):
                        continue
                    ext = os.path.splitext(fname)[1].lower()
                    if types_lower and ext not in types_lower:
                        continue
                    conf = self._compute_match_confidence(query_strip, fname) if query_strip else 1.0
                    if conf < min_confidence:
                        continue
                    fpath = os.path.join(root, fname)
                    try:
                        stat = os.stat(fpath)
                        matches.append({
                            "path": fpath, "filename": fname, "ext": ext,
                            "confidence": conf, "confidence_percent": round(conf * 100, 1),
                            "size": stat.st_size, "mtime": stat.st_mtime,
                            "mtime_formatted": datetime.datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                        })
                    except (OSError, PermissionError):
                        continue
            # Early exit if we found a 100% confidence match in the user hubs
            if matches and any(m["confidence"] >= 0.95 for m in matches):
                break

        matches.sort(key=lambda x: (x["confidence"], x["mtime"]), reverse=True)
        results = matches[:limit]
        audit_logger.log("search_files", PermissionLevel.READ, "SUCCESS", query,
                         f"Found {len(results)} matches (>= {int(min_confidence*100)}% conf)")
        return results

    def search_folders(self, query: str = "", base_dirs=None, limit: int = 15,
                       min_confidence: float = 0.50) -> list[dict]:
        """Fast folder search across entire system unless base_dirs specified."""
        security_manager.check_permission("search_folders", PermissionLevel.READ)
        if base_dirs:
            target_dirs = [base_dirs] if isinstance(base_dirs, str) else list(base_dirs)
        else:
            from jarvis.config.settings import DESKTOP_DIR, DOCUMENTS_DIR, DOWNLOADS_DIR, WORKSPACE_DIR, SYSTEM_DRIVES
            user_hubs = [
                str(DESKTOP_DIR), str(DOWNLOADS_DIR), str(DOCUMENTS_DIR), str(WORKSPACE_DIR),
                str(Path.home() / "Pictures"), str(Path.home() / "Music"), str(Path.home() / "Videos"),
            ]
            other_drives = [d for d in SYSTEM_DRIVES if os.path.exists(d) and not d.upper().startswith("C:")]
            c_user = os.path.join("C:\\", "Users", os.getenv("USERNAME", ""))
            target_dirs = list(dict.fromkeys(user_hubs + [c_user] + other_drives))

        query_strip = query.strip()
        matches: list[dict] = []
        for bdir in target_dirs:
            if not os.path.exists(bdir):
                continue
            is_drive_root = (len(bdir.rstrip("\\/")) <= 2 and (bdir.endswith(":\\") or bdir.endswith(":")))
            is_user_root = (os.path.normpath(bdir) == os.path.normpath(os.path.join("C:\\", "Users", os.getenv("USERNAME", ""))))
            base_depth = bdir.count(os.sep)
            for root, dirs, _ in os.walk(bdir):
                depth = root.count(os.sep) - base_depth
                if (is_drive_root and depth > 4) or (is_user_root and depth > 1):
                    dirs[:] = []
                    continue
                dirs[:] = [d for d in dirs if not self._is_hidden(d)]
                for dname in dirs:
                    conf = self._compute_match_confidence(query_strip, dname) if query_strip else 1.0
                    if conf >= min_confidence:
                        dpath = os.path.join(root, dname)
                        try:
                            stat = os.stat(dpath)
                            matches.append({
                                "path": dpath, "name": dname,
                                "confidence": conf, "confidence_percent": round(conf * 100, 1),
                                "mtime": stat.st_mtime,
                                "mtime_formatted": datetime.datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                            })
                        except (OSError, PermissionError):
                            continue
            # Early break if an exact match is discovered in user hubs
            if matches and any(m["confidence"] >= 0.95 for m in matches):
                break
        matches.sort(key=lambda x: (x["confidence"], x["mtime"]), reverse=True)
        results = matches[:limit]
        audit_logger.log("search_folders", PermissionLevel.READ, "SUCCESS", query,
                         f"Found {len(results)} folders (>= {int(min_confidence*100)}% conf)")
        return results

    def find_latest_file(self, query: str = "", extension: Optional[str] = None) -> Optional[dict]:
        exts = [extension] if extension else None
        results = self.search_files(query=query, file_types=exts, limit=10)
        return results[0] if results else None

    def find_project_directory(self, project_name: str) -> Optional[str]:
        security_manager.check_permission("find_project_directory", PermissionLevel.READ)
        target = project_name.lower().strip()
        for base_dir in self._authorized_dirs:
            if not os.path.exists(base_dir):
                continue
            for root, dirs, _ in os.walk(base_dir):
                dirs[:] = [d for d in dirs if not self._is_hidden(d)]
                for d in dirs:
                    if target in d.lower():
                        match_path = os.path.join(root, d)
                        audit_logger.log("find_project_directory", PermissionLevel.READ, "SUCCESS",
                                         project_name, match_path)
                        return match_path
        return None

    def find_files_in_project(self, project_dir: str, extension: str = ".py") -> list[str]:
        security_manager.check_permission("find_files_in_project", PermissionLevel.READ, target=project_dir)
        ext = extension.lower() if extension.startswith(".") else f".{extension.lower()}"
        matched: list[str] = []
        for root, dirs, files in os.walk(project_dir):
            dirs[:] = [d for d in dirs if not self._is_hidden(d)]
            for f in files:
                if f.lower().endswith(ext):
                    matched.append(os.path.join(root, f))
        return matched

    def resolve_file_in_folder(self, filename_or_query: str, folder_path=None,
                               min_confidence: float = 0.50) -> Optional[str]:
        if folder_path is None or not os.path.exists(folder_path):
            return None
        query = filename_or_query.strip()
        direct = os.path.join(folder_path, query)
        if os.path.exists(direct) and os.path.isfile(direct):
            return direct
        try:
            files = [f for f in os.listdir(folder_path) if os.path.isfile(os.path.join(folder_path, f))]
        except Exception:
            return None
        candidates = [(self._compute_match_confidence(query, f), f) for f in files
                      if self._compute_match_confidence(query, f) >= min_confidence]
        if candidates:
            candidates.sort(key=lambda x: x[0], reverse=True)
            return os.path.join(folder_path, candidates[0][1])
        return None

    def index_files(self) -> int:
        security_manager.check_permission("index_files", PermissionLevel.READ)
        conn = get_db_connection()
        records: list[tuple] = []
        for bdir in self._authorized_dirs:
            if not os.path.exists(bdir):
                continue
            for root, dirs, files in os.walk(bdir):
                dirs[:] = [d for d in dirs if not self._is_hidden(d)]
                for fname in files:
                    fpath = os.path.join(root, fname)
                    try:
                        stat = os.stat(fpath)
                        records.append((fpath, fname, os.path.splitext(fname)[1].lower(), stat.st_size, stat.st_mtime))
                    except (OSError, PermissionError):
                        continue
        with conn:
            conn.executemany(
                "INSERT OR REPLACE INTO file_index (path, filename, ext, size, mtime) VALUES (?, ?, ?, ?, ?)",
                records)
        audit_logger.log("index_files", PermissionLevel.READ, "SUCCESS", details=f"Indexed {len(records)} files")
        return len(records)

    # Backward-compat public alias
    def compute_match_confidence(self, query: str, candidate_name: str) -> float:
        return self._compute_match_confidence(query, candidate_name)


# ─────────────────────────────────────────────────────────────────────────────
# 3. DocumentReader  —  PDF / DOCX / TXT reading + summarisation
# ─────────────────────────────────────────────────────────────────────────────
class DocumentReader(FileEngineBase):
    """Reads and summarises documents. Polymorphic dispatch by file extension."""

    def get_subsystem_name(self) -> str:
        return "DocumentReader"

    def _read_pdf(self, file_path: str) -> tuple[str, dict]:
        doc = pymupdf.open(file_path)
        pages = len(doc)
        text = "\n".join(page.get_text() for page in doc)
        doc.close()
        return text, {"pages": pages, "type": ".pdf"}

    def _read_docx(self, file_path: str) -> tuple[str, dict]:
        doc = docx.Document(file_path)
        text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        return text, {"pages": 1, "type": ".docx"}

    def _read_plaintext(self, file_path: str) -> tuple[str, dict]:
        raw = ""
        for enc in ("utf-8", "latin-1", "cp1252"):
            try:
                with open(file_path, "r", encoding=enc, errors="replace") as f:
                    raw = f.read()
                break
            except Exception:
                continue
        return raw, {"pages": 1, "type": os.path.splitext(file_path)[1].lower()}

    def read_document(self, file_path: str) -> dict:
        """Extract text — polymorphic dispatch by extension."""
        security_manager.check_permission("read_document", PermissionLevel.READ, target=file_path)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        ext = os.path.splitext(file_path)[1].lower()
        filename = os.path.basename(file_path)
        if ext == ".pdf":
            raw_text, meta = self._read_pdf(file_path)
        elif ext in (".docx", ".doc"):
            raw_text, meta = self._read_docx(file_path)
        else:
            raw_text, meta = self._read_plaintext(file_path)
        audit_logger.log("read_document", PermissionLevel.READ, "SUCCESS", filename, f"Read {len(raw_text)} chars")
        return {"path": file_path, "filename": filename, "ext": ext, "text": raw_text.strip(), "meta": meta}

    def summarize_document(self, file_path: str, max_sentences: int = 5) -> dict:
        doc_data = self.read_document(file_path)
        full_text = doc_data["text"]
        if not full_text:
            return {"path": file_path, "filename": doc_data["filename"],
                    "summary": "Document appears to be empty.", "key_points": []}
        raw_sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', full_text) if len(s.strip()) > 20]
        KEYWORDS = frozenset({"conclusion", "summary", "report", "finding", "result",
                               "objective", "key", "overview", "introduction", "abstract"})
        key_sentences = [s for s in raw_sentences if any(k in s.lower() for k in KEYWORDS)][:max_sentences]
        if len(key_sentences) < 3:
            key_sentences.extend(raw_sentences[:(max_sentences - len(key_sentences))])
        return {
            "path": file_path, "filename": doc_data["filename"], "total_chars": len(full_text),
            "summary": " ".join(key_sentences[:max_sentences]),
            "key_points": key_sentences[:max_sentences],
        }

    def edit_file(self, filename_or_query: str, folder_path=None, target_block: str = "",
                  replacement_block: str = "", append_text: str = "", instruction: str = "") -> tuple[bool, str]:
        """In-place file editing: exact replace → LLM-semantic → append → open in editor."""
        target_path = _searcher.resolve_file_in_folder(filename_or_query, folder_path)
        if not target_path or not os.path.exists(target_path):
            return False, f"File matching '{filename_or_query}' was not found."
        fname = os.path.basename(target_path)
        try:
            with open(target_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
            new_content: Optional[str] = None
            if target_block and target_block in content and "<" not in target_block:
                new_content = content.replace(target_block, replacement_block, 1)
            elif instruction or target_block or replacement_block:
                try:
                    from jarvis.core.llm_provider import llm_manager
                    prompt = (
                        f"Task: {instruction or f'Replace {target_block} with {replacement_block}'}\n"
                        f"Return ONLY valid JSON with keys \"old_block\" and \"new_block\".\n\n"
                        f"File Content:\n{content[:8000]}"
                    )
                    res = llm_manager.provider.generate(prompt=prompt,
                        system_prompt="Expert code editor. Output valid JSON only.",
                        max_tokens=600, temperature=0.1)
                    m = re.search(r"\{.*\}", res, re.DOTALL)
                    if m:
                        data = json.loads(m.group(0))
                        old_blk, new_blk = data.get("old_block", ""), data.get("new_block", "")
                        if old_blk and old_blk in content:
                            new_content = content.replace(old_blk, new_blk, 1)
                except Exception:
                    pass
            if new_content is None and append_text:
                new_content = (content if content.endswith("\n") else content + "\n") + append_text + "\n"
            if new_content is None:
                return _code_handler.open_in_editor(target_path)
            with open(target_path, "w", encoding="utf-8") as f:
                f.write(new_content)
            audit_logger.log("edit_file", PermissionLevel.MODIFICATION, "SUCCESS", target_path, "Modified")
            return True, f"Successfully updated '{fname}', sir."
        except Exception as e:
            return False, f"Failed to edit '{fname}': {e}"


# ─────────────────────────────────────────────────────────────────────────────
# 4. MediaFileHandler  —  Open audio / video / images in native apps
# ─────────────────────────────────────────────────────────────────────────────
class MediaFileHandler(FileEngineBase):
    """Polymorphic media opener: dispatch by MIME/extension category."""

    _AUDIO_EXTS: frozenset[str] = frozenset({".mp3", ".wav", ".flac", ".aac", ".m4a", ".ogg", ".wma"})
    _IMAGE_EXTS: frozenset[str] = frozenset({".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".svg", ".ico"})
    _VIDEO_EXTS: frozenset[str] = frozenset({".mp4", ".mkv", ".avi", ".mov", ".wmv", ".webm", ".flv"})
    _DOC_EXTS:   frozenset[str] = frozenset({".pdf", ".docx", ".doc", ".pptx", ".ppt", ".xlsx", ".xls"})

    def get_subsystem_name(self) -> str:
        return "MediaFileHandler"

    def _open_native(self, path: str) -> tuple[bool, str]:
        try:
            os.startfile(path)
            return True, path
        except Exception as e:
            return False, str(e)

    def open_media_file(self, file_path: str) -> tuple[bool, str]:
        """Polymorphic open: dispatch by file category."""
        security_manager.check_permission("open_file", PermissionLevel.NORMAL_CONTROL, target=file_path)
        fname = os.path.basename(file_path)
        ext = os.path.splitext(file_path)[1].lower()
        ok, err = self._open_native(file_path)
        if ext in self._AUDIO_EXTS:
            return (True, f"Opened music track '{fname}' in media player, sir.") if ok else (False, f"Could not launch media player: {err}")
        if ext in self._IMAGE_EXTS:
            return (True, f"Opened image '{fname}' in photo viewer, sir.") if ok else (False, f"Could not open image: {err}")
        if ext in self._VIDEO_EXTS:
            return (True, f"Opened video '{fname}' in media player, sir.") if ok else (False, f"Could not play video: {err}")
        if ext in self._DOC_EXTS:
            return (True, f"Opened document '{fname}', sir.") if ok else (False, f"Could not open document: {err}")
        return (True, f"Opened '{fname}' in default application, sir.") if ok else (False, f"Failed to open '{fname}': {err}")

    @property
    def all_media_exts(self) -> frozenset[str]:
        return self._AUDIO_EXTS | self._IMAGE_EXTS | self._VIDEO_EXTS | self._DOC_EXTS


# ─────────────────────────────────────────────────────────────────────────────
# 5. CodeFileHandler  —  Open code / scripts in VS Code or fallback editor
# ─────────────────────────────────────────────────────────────────────────────
class CodeFileHandler(FileEngineBase):
    """Opens code and script files in VS Code (or fallback editor)."""

    _CODE_EXTS: frozenset[str] = frozenset({
        ".py", ".js", ".ts", ".html", ".css", ".json", ".cpp", ".c", ".h", ".hpp",
        ".bat", ".sh", ".yml", ".yaml", ".md", ".txt", ".toml", ".ini", ".cfg",
        ".cs", ".java", ".go", ".rs", ".rb", ".php", ".swift", ".kt",
    })

    def get_subsystem_name(self) -> str:
        return "CodeFileHandler"

    def _try_vscode(self, path: str) -> bool:
        try:
            subprocess.Popen(["code", path], shell=True)
            return True
        except Exception:
            return False

    def open_in_editor(self, file_path: str) -> tuple[bool, str]:
        security_manager.check_permission("open_file_in_editor", PermissionLevel.NORMAL_CONTROL, target=file_path)
        fname = os.path.basename(file_path)
        if self._try_vscode(file_path):
            return True, f"Opened '{fname}' in VS Code, sir."
        try:
            os.startfile(file_path)
            return True, f"Opened '{fname}' in default editor, sir."
        except Exception as e:
            return False, f"Failed to open '{fname}' in editor: {e}"

    def is_code_file(self, ext: str) -> bool:
        return ext.lower() in self._CODE_EXTS


# ─────────────────────────────────────────────────────────────────────────────
# 6. FileOperationsEngine  —  Copy, move, rename, delete, create, watch
# ─────────────────────────────────────────────────────────────────────────────
class FileOperationsEngine(FileEngineBase):
    """Handles all mutating file/folder operations."""

    def get_subsystem_name(self) -> str:
        return "FileOperationsEngine"

    @staticmethod
    def _safe_destination(src: str, dst_dir: str) -> str:
        fname = os.path.basename(src)
        dst = os.path.join(dst_dir, fname)
        if not os.path.exists(dst):
            return dst
        base, ext = os.path.splitext(fname)
        for i in range(1, 1000):
            candidate = os.path.join(dst_dir, f"{base}_copy{i}{ext}")
            if not os.path.exists(candidate):
                return candidate
        return dst

    @staticmethod
    def _send_to_recycle(path: str) -> bool:
        try:
            ps = (f'$shell = New-Object -ComObject Shell.Application; '
                  f'$item = $shell.Namespace(0).ParseName("{path}"); '
                  f'$item.InvokeVerb("delete")')
            subprocess.run(["powershell", "-Command", ps], capture_output=True, timeout=10)
            return not os.path.exists(path)
        except Exception:
            return False

    def copy_file(self, src: str, dst_dir: str) -> tuple[bool, str]:
        security_manager.check_permission("copy_file", PermissionLevel.MODIFICATION, target=src)
        if not os.path.isfile(src):
            return False, f"Source file not found: {src}"
        if not os.path.isdir(dst_dir):
            os.makedirs(dst_dir, exist_ok=True)
        dst = self._safe_destination(src, dst_dir)
        try:
            shutil.copy2(src, dst)
            ok = os.path.exists(dst)
            audit_logger.log("copy_file", PermissionLevel.MODIFICATION, "SUCCESS" if ok else "FAILED", src, dst)
            return (True, f"Copied '{os.path.basename(src)}' to '{dst_dir}', sir.") if ok else (False, f"Copy failed.")
        except Exception as e:
            return False, f"Copy failed: {e}"

    def move_file(self, src: str, dst_dir: str) -> tuple[bool, str]:
        security_manager.check_permission("move_file", PermissionLevel.MODIFICATION, target=src)
        if not os.path.isfile(src):
            return False, f"Source file not found: {src}"
        if not os.path.isdir(dst_dir):
            os.makedirs(dst_dir, exist_ok=True)
        dst = self._safe_destination(src, dst_dir)
        try:
            shutil.move(src, dst)
            ok = os.path.exists(dst)
            audit_logger.log("move_file", PermissionLevel.MODIFICATION, "SUCCESS" if ok else "FAILED", src, dst)
            return (True, f"Moved '{os.path.basename(src)}' to '{dst_dir}', sir.") if ok else (False, "Move failed.")
        except Exception as e:
            return False, f"Move failed: {e}"

    def rename_file(self, file_path: str, new_name: str) -> tuple[bool, str]:
        security_manager.check_permission("rename_file", PermissionLevel.MODIFICATION, target=file_path)
        if not os.path.exists(file_path):
            return False, f"File not found: {file_path}"
        new_path = os.path.join(os.path.dirname(file_path), new_name)
        try:
            os.rename(file_path, new_path)
            ok = os.path.exists(new_path)
            audit_logger.log("rename_file", PermissionLevel.MODIFICATION, "SUCCESS" if ok else "FAILED", file_path, new_path)
            return (True, f"Renamed to '{new_name}', sir.") if ok else (False, "Rename failed.")
        except Exception as e:
            return False, f"Rename failed: {e}"

    def delete_file(self, file_path: str, permanent: bool = False) -> tuple[bool, str]:
        security_manager.check_permission("delete_file", PermissionLevel.MODIFICATION, target=file_path)
        if not os.path.exists(file_path):
            return False, f"File not found: {file_path}"
        fname = os.path.basename(file_path)
        try:
            if permanent:
                os.remove(file_path)
                ok = not os.path.exists(file_path)
            else:
                ok = self._send_to_recycle(file_path)
            audit_logger.log("delete_file", PermissionLevel.MODIFICATION, "SUCCESS" if ok else "FAILED",
                             file_path, "permanent" if permanent else "recycled")
            verb = "Permanently deleted" if permanent else "Sent to Recycle Bin"
            return (True, f"{verb} '{fname}', sir.") if ok else (False, f"Delete failed for '{fname}'.")
        except Exception as e:
            return False, f"Delete failed: {e}"

    def create_directory(self, dir_name: str, parent_path: Optional[str] = None) -> str:
        if parent_path is None:
            parent_path = str(Path.home() / "Documents")
        target_path = os.path.normpath(os.path.join(parent_path, dir_name))
        security_manager.check_permission("create_directory", PermissionLevel.MODIFICATION, target=target_path)
        os.makedirs(target_path, exist_ok=True)
        audit_logger.log("create_directory", PermissionLevel.MODIFICATION,
                         "SUCCESS" if os.path.isdir(target_path) else "FAILED", target_path)
        return target_path

    def create_file(self, filename: str, folder_path=None, content: str = "") -> dict:
        if folder_path is None or not os.path.exists(folder_path):
            from jarvis.config.settings import WORKSPACE_DIR
            folder_path = str(WORKSPACE_DIR)
        clean_name = os.path.basename(filename).strip() or "new_file.txt"
        if not os.path.splitext(clean_name)[1]:
            clean_name += ".txt"
        target_path = os.path.normpath(os.path.join(folder_path, clean_name))
        security_manager.check_permission("create_file", PermissionLevel.MODIFICATION, target=target_path)
        try:
            with open(target_path, "w", encoding="utf-8") as f:
                f.write(content)
            ok = os.path.exists(target_path)
            audit_logger.log("create_file", PermissionLevel.MODIFICATION, "SUCCESS" if ok else "FAILED",
                             target_path, f"{len(content)} chars")
            return {"success": ok, "path": target_path, "filename": clean_name}
        except Exception as e:
            audit_logger.log("create_file", PermissionLevel.MODIFICATION, "FAILED", target_path, str(e))
            return {"success": False, "error": str(e)}

    def open_folder(self, folder_query_or_path: str, min_confidence: float = 0.50) -> tuple[bool, str]:
        """Open directory in Windows File Explorer."""
        security_manager.check_permission("open_folder", PermissionLevel.NORMAL_CONTROL, target=folder_query_or_path)
        path = folder_query_or_path.strip().strip("'\"")
        if os.path.isabs(path) and os.path.isdir(path):
            target_path, conf_note = path, ""
        else:
            alias_path = _navigator.resolve_folder_path(path)
            if alias_path and os.path.isdir(alias_path):
                target_path, conf_note = alias_path, ""
            else:
                results = _searcher.search_folders(path, limit=1, min_confidence=min_confidence)
                if results and results[0]["confidence"] >= min_confidence:
                    target_path = results[0]["path"]
                    conf_note = f" ({results[0]['confidence_percent']}% match)"
                else:
                    return False, f"No matching folder found for '{path}' (confidence score below {int(min_confidence*100)}%)."
        try:
            os.startfile(target_path)
        except Exception:
            try:
                subprocess.Popen(["explorer.exe", target_path])
            except Exception as e2:
                audit_logger.log("open_folder", PermissionLevel.NORMAL_CONTROL, "FAILED", target_path, str(e2))
                return False, f"Failed to open folder '{path}': {e2}"

        # Update context tracker with active focused folder and index immediate files
        try:
            _context_tracker._last_focused_folder = target_path
            subfiles = []
            for entry in os.scandir(target_path):
                if entry.is_file() and not self._is_hidden(entry.name):
                    ext = os.path.splitext(entry.name)[1].lower()
                    subfiles.append({"name": entry.name, "filename": entry.name, "path": entry.path, "ext": ext})
            if subfiles:
                _context_tracker.record_files_found(subfiles, folder=target_path, query=path)
        except Exception:
            pass

        audit_logger.log("open_folder", PermissionLevel.NORMAL_CONTROL, "SUCCESS", target_path, "Opened in Explorer")
        return True, f"Opened folder '{os.path.basename(target_path)}'{conf_note}, sir."

    def watch_folder(self, path: str, callback, interval: float = 2.0):
        """Non-blocking folder watcher: runs in background thread."""
        import threading
        import time

        def _watch():
            snapshot: dict[str, float] = {}
            try:
                for entry in os.scandir(path):
                    snapshot[entry.path] = entry.stat().st_mtime
            except Exception:
                return
            while True:
                time.sleep(interval)
                try:
                    current: dict[str, float] = {e.path: e.stat().st_mtime for e in os.scandir(path)}
                    for p, mtime in current.items():
                        if p not in snapshot:
                            callback({"type": "created", "path": p})
                        elif mtime != snapshot[p]:
                            callback({"type": "modified", "path": p})
                    for p in snapshot:
                        if p not in current:
                            callback({"type": "deleted", "path": p})
                    snapshot = current
                except Exception:
                    break

        t = threading.Thread(target=_watch, daemon=True)
        t.start()
        return t


# ─────────────────────────────────────────────────────────────────────────────
# 7. FileContextTracker  —  Context & State Management (OOP C++ Design)
# ─────────────────────────────────────────────────────────────────────────────
class FileContextTracker(FileEngineBase):
    """
    Context & State Management for File Intelligence.
    Maintains an active conversation context stack of referenced, listed, and accessed files.
    Follows OOP C++ encapsulation principles with protected state and strong typing.
    """
    def __init__(self):
        self._last_referenced_file: Optional[dict] = None
        self._last_focused_folder: Optional[str] = None
        self._recent_files_by_ext: dict[str, list[dict]] = {}
        self._recent_history: list[dict] = []

    def get_subsystem_name(self) -> str:
        return "FileContextTracker"

    def record_files_found(self, files: list[dict], folder: str = "", query: str = "") -> None:
        """Record files returned by search or directory listing into active context."""
        import time
        if folder:
            self._last_focused_folder = folder
        if not files:
            return
        for f in files:
            ext = f.get("ext", "").lower()
            fname = f.get("filename") or f.get("name")
            if not ext and fname:
                ext = os.path.splitext(fname)[1].lower()
            rec = {
                "name": fname,
                "path": f.get("path"),
                "ext": ext,
                "folder": folder or os.path.dirname(f.get("path", "")),
                "timestamp": time.time()
            }
            if ext:
                if ext not in self._recent_files_by_ext:
                    self._recent_files_by_ext[ext] = []
                self._recent_files_by_ext[ext] = [r for r in self._recent_files_by_ext[ext] if r["path"] != rec["path"]]
                self._recent_files_by_ext[ext].insert(0, rec)
                self._recent_files_by_ext[ext] = self._recent_files_by_ext[ext][:10]

            self._recent_history = [r for r in self._recent_history if r["path"] != rec["path"]]
            self._recent_history.insert(0, rec)
            self._recent_history = self._recent_history[:25]

        # First found item becomes the most salient active file reference
        if self._recent_history:
            self._last_referenced_file = self._recent_history[0]

    def record_file_access(self, file_path: str, action: str = "open") -> None:
        """Record explicit file interaction (open, read, edit)."""
        import time
        if not file_path or not os.path.exists(file_path):
            return
        fname = os.path.basename(file_path)
        ext = os.path.splitext(fname)[1].lower()
        folder = os.path.dirname(file_path)
        rec = {
            "name": fname,
            "path": file_path,
            "ext": ext,
            "folder": folder,
            "timestamp": time.time(),
            "action": action
        }
        self._last_referenced_file = rec
        self._last_focused_folder = folder
        if ext:
            if ext not in self._recent_files_by_ext:
                self._recent_files_by_ext[ext] = []
            self._recent_files_by_ext[ext] = [r for r in self._recent_files_by_ext[ext] if r["path"] != rec["path"]]
            self._recent_files_by_ext[ext].insert(0, rec)
        self._recent_history = [r for r in self._recent_history if r["path"] != rec["path"]]
        self._recent_history.insert(0, rec)
        self._recent_history = self._recent_history[:25]

    def get_last_file(self, extension: Optional[str] = None) -> Optional[dict]:
        """Retrieve most relevant recent file, optionally filtered by extension."""
        if extension:
            ext = extension.lower() if extension.startswith(".") else f".{extension.lower()}"
            if ext in self._recent_files_by_ext and self._recent_files_by_ext[ext]:
                return self._recent_files_by_ext[ext][0]
            for r in self._recent_history:
                if r.get("ext", "").lower() == ext:
                    return r
        return self._last_referenced_file

    def get_active_folder(self) -> Optional[str]:
        return self._last_focused_folder

    def get_context_summary(self) -> str:
        """Generates concise context grounding string for LLM planning."""
        parts = []
        if self._last_referenced_file:
            rf = self._last_referenced_file
            parts.append(f"Active Referenced File: \"{rf['name']}\" at \"{rf['path']}\" (type: {rf.get('ext')})")
        if self._last_focused_folder:
            parts.append(f"Active Focused Folder: \"{self._last_focused_folder}\"")
        return "\n".join(parts)


# ─────────────────────────────────────────────────────────────────────────────
# 8. FileAnaphoraResolver  —  Anaphoric Reference Resolution Engine
# ─────────────────────────────────────────────────────────────────────────────
class FileAnaphoraResolver(FileEngineBase):
    """
    Anaphoric Reference Resolution Engine.
    Resolves conversational pronouns ("that file", "that pdf file", "open it", "the file", "that document")
    to concrete filesystem paths by interrogating FileContextTracker and active folder contents.
    """
    _ANAPHORA_PATTERNS = frozenset({
        "that file", "that pdf", "that pdf file", "that document", "that image",
        "that photo", "that picture", "that video", "that movie", "that song", "that track",
        "the file", "the pdf", "the pdf file", "the document", "the video", "the movie",
        "open it", "open that", "open that file", "open that pdf", "open that pdf file then",
        "open that document", "open the file", "open the pdf", "open that one",
        "read it", "read that", "read that file", "read that pdf", "read that document",
        "that one", "it", "pdf file", "the pdf file then", "that pdf file then",
        "downloaded file", "the downloaded file", "the download", "latest download",
        "recent download", "download", "downloaded pdf", "downloaded document",
        "downloaded image", "downloaded video"
    })

    def get_subsystem_name(self) -> str:
        return "FileAnaphoraResolver"

    def is_anaphoric_reference(self, text: str) -> bool:
        """Check if query is a contextual reference rather than an explicit filename."""
        t_low = text.lower().strip().strip("'\"")
        if t_low in self._ANAPHORA_PATTERNS:
            return True
        for p in self._ANAPHORA_PATTERNS:
            if p in t_low and len(t_low.split()) <= 6:
                return True
        return False

    def extract_extension_hint(self, text: str) -> Optional[str]:
        """Extract expected extension from conversational context."""
        t_low = text.lower()
        if "pdf" in t_low:
            return ".pdf"
        if any(w in t_low for w in ("movie", "video", "mp4", "mkv")):
            return ".mp4"
        if any(w in t_low for w in ("image", "photo", "picture", "png", "jpg", "jpeg")):
            return ".png"
        if any(w in t_low for w in ("music", "song", "audio", "track", "mp3")):
            return ".mp3"
        if any(w in t_low for w in ("doc", "docx", "word")):
            return ".docx"
        if any(w in t_low for w in ("presentation", "ppt", "pptx", "slide")):
            return ".pptx"
        if any(w in t_low for w in ("text", "txt")):
            return ".txt"
        return None

    def resolve(
        self,
        query: str,
        tracker: FileContextTracker,
        folder_hint: Optional[str] = None
    ) -> Optional[str]:
        """
        Resolves an anaphoric query to an absolute filepath.
        1. Checks FileContextTracker with extension hint
        2. If not found, checks active folder on disk for files matching extension hint
        3. If only one such file exists in active folder, resolves directly to it
        """
        ext_hint = self.extract_extension_hint(query)

        # 1. Check tracker for matching recent file
        cand = tracker.get_last_file(extension=ext_hint)
        if cand and cand.get("path") and os.path.exists(cand["path"]):
            return cand["path"]

        # 2. Check Downloads directory if query refers to download
        is_dl = any(w in query.lower() for w in ("download", "downloaded"))
        if is_dl:
            from jarvis.config.settings import DOWNLOADS_DIR
            dl_dir = DOWNLOADS_DIR if (DOWNLOADS_DIR and DOWNLOADS_DIR.exists()) else (Path.home() / "Downloads")
            if dl_dir.exists():
                try:
                    entries = [
                        entry.path for entry in os.scandir(dl_dir)
                        if entry.is_file() and not self._is_hidden(entry.name) and
                        (not ext_hint or entry.name.lower().endswith(ext_hint))
                    ]
                    if entries:
                        entries.sort(key=lambda p: os.path.getmtime(p), reverse=True)
                        return entries[0]
                except Exception:
                    pass

        # 3. Check active folder or folder hint on disk
        target_folder = folder_hint or tracker.get_active_folder()
        if target_folder and os.path.exists(target_folder) and os.path.isdir(target_folder):
            try:
                entries = [
                    entry.path for entry in os.scandir(target_folder)
                    if entry.is_file() and not self._is_hidden(entry.name) and
                    (not ext_hint or entry.name.lower().endswith(ext_hint))
                ]
                if entries:
                    entries.sort(key=lambda p: os.path.getmtime(p), reverse=True)
                    return entries[0]
            except Exception:
                pass

        # 4. Fallback for generic "open it" when nothing was tracked yet: check Downloads directory
        dl_fallback = Path.home() / "Downloads"
        if dl_fallback.exists() and query.strip().lower() in ("it", "open it", "that file", "the file"):
            try:
                entries = [
                    entry.path for entry in os.scandir(dl_fallback)
                    if entry.is_file() and not self._is_hidden(entry.name) and
                    (not ext_hint or entry.name.lower().endswith(ext_hint))
                ]
                if entries:
                    entries.sort(key=lambda p: os.path.getmtime(p), reverse=True)
                    return entries[0]
            except Exception:
                pass

        return None


# ─────────────────────────────────────────────────────────────────────────────
# MODULE-LEVEL SINGLETONS for internal cross-references between subsystems
# ─────────────────────────────────────────────────────────────────────────────
FileEngineBase._init_authorized_dirs()
_navigator = FileNavigator()
_searcher = FileSearchEngine()
_code_handler = CodeFileHandler()
_context_tracker = FileContextTracker()
_anaphora_resolver = FileAnaphoraResolver()


# ─────────────────────────────────────────────────────────────────────────────
# FAÇADE  —  FileEngine  (Composite / Façade Pattern)
# ─────────────────────────────────────────────────────────────────────────────
class FileEngine:
    """
    Single import point for all file operations.
    Owns all subsystem instances (C++ has-a composition).
    Delegates every call to the appropriate specialised subsystem (polymorphism).
    """

    def __init__(self):
        FileEngineBase._init_authorized_dirs()
        self._nav   = _navigator
        self._search = _searcher
        self._doc   = DocumentReader()
        self._media = MediaFileHandler()
        self._code  = _code_handler
        self._ops   = FileOperationsEngine()
        self._context = _context_tracker
        self._context_tracker = _context_tracker
        self._anaphora = _anaphora_resolver
        self._anaphora_resolver = _anaphora_resolver

    # ── Context & Anaphora Memory Management ──────────────────────────────────
    def record_files_found(self, files: list[dict], folder: str = "", query: str = "") -> None:
        self._context.record_files_found(files, folder=folder, query=query)

    def record_file_access(self, file_path: str, action: str = "open") -> None:
        self._context.record_file_access(file_path, action=action)

    def get_last_file(self, extension: Optional[str] = None) -> Optional[dict]:
        return self._context.get_last_file(extension=extension)

    def get_active_folder(self) -> Optional[str]:
        return self._context.get_active_folder()

    def get_context_summary(self) -> str:
        return self._context.get_context_summary()

    # ── FileNavigator ─────────────────────────────────────────────────────────
    def resolve_folder_path(self, folder_name: str) -> str:
        return self._nav.resolve_folder_path(folder_name)

    def list_directory(self, path: str, show_hidden: bool = False, limit: int = 50) -> dict:
        return self._nav.list_directory(path, show_hidden=show_hidden, limit=limit)

    def get_file_tree(self, path: str, depth: int = 2) -> dict:
        return self._nav.get_file_tree(path, depth=depth)

    def get_recent_files(self, n: int = 10, extensions=None) -> list[dict]:
        return self._nav.get_recent_files(n=n, extensions=extensions)

    def get_file_metadata(self, file_path: str) -> dict:
        return self._nav.get_file_metadata(file_path)

    # ── FileSearchEngine ──────────────────────────────────────────────────────
    def compute_match_confidence(self, query: str, candidate_name: str) -> float:
        return self._search._compute_match_confidence(query, candidate_name)

    def search_files(self, query: str = "", file_types=None, base_dirs=None,
                     limit: int = 30, min_confidence: float = 0.50,
                     folder_hint: Optional[str] = None) -> list[dict]:
        return self._search.search_files(query, file_types=file_types, base_dirs=base_dirs,
                                         limit=limit, min_confidence=min_confidence,
                                         folder_hint=folder_hint)

    def search_folders(self, query: str = "", base_dirs=None, limit: int = 15,
                       min_confidence: float = 0.50) -> list[dict]:
        return self._search.search_folders(query, base_dirs=base_dirs, limit=limit, min_confidence=min_confidence)

    def list_folder_files(self, folder: str = "desktop", extension: str = "") -> list[dict]:
        """
        List files directly in target directory (non-recursive; does not crawl into nested subfolders).
        Optionally filtered by extension.
        """
        target_dir = self._nav.resolve_folder_path(folder)
        res = self._nav.list_directory(target_dir, limit=100)
        files = res.get("files", [])
        ext = extension.lower().strip()
        if ext and not ext.startswith("."):
            ext = f".{ext}"
        if ext:
            files = [f for f in files if f.get("ext", "").lower() == ext]
        return [{
            "path": f["path"],
            "filename": f["name"],
            "ext": f.get("ext", ""),
            "size": f.get("size", 0),
            "mtime": f.get("mtime", 0),
            "mtime_formatted": f.get("mtime_formatted", "N/A"),
        } for f in files]

    def find_latest_file(self, query: str = "", extension=None) -> Optional[dict]:
        return self._search.find_latest_file(query=query, extension=extension)

    def find_project_directory(self, project_name: str) -> Optional[str]:
        return self._search.find_project_directory(project_name)

    def find_files_in_project(self, project_dir: str, extension: str = ".py") -> list[str]:
        return self._search.find_files_in_project(project_dir, extension=extension)

    def resolve_file_in_folder(self, filename_or_query: str, folder_path=None,
                               min_confidence: float = 0.50) -> Optional[str]:
        return self._search.resolve_file_in_folder(filename_or_query, folder_path, min_confidence=min_confidence)

    def index_files(self) -> int:
        return self._search.index_files()

    # ── DocumentReader ────────────────────────────────────────────────────────
    def read_document(self, file_path: str) -> dict:
        return self._doc.read_document(file_path)

    def summarize_document(self, file_path: str, max_sentences: int = 5) -> dict:
        return self._doc.summarize_document(file_path, max_sentences=max_sentences)

    def edit_file(self, filename_or_query: str, folder_path=None, target_block: str = "",
                  replacement_block: str = "", append_text: str = "", instruction: str = "") -> tuple[bool, str]:
        return self._doc.edit_file(filename_or_query, folder_path=folder_path, target_block=target_block,
                                   replacement_block=replacement_block, append_text=append_text, instruction=instruction)

    # ── Smart file open (polymorphic dispatch with Anaphora Resolution) ──────
    def open_file(self, filename_or_query: str, folder_path=None, force_editor: bool = False,
                  min_confidence: float = 0.50) -> tuple[bool, str]:
        """
        Intelligently opens a target file:
        1. Contextual anaphora resolution ("that file", "that pdf file", "open it", "the file")
        2. Direct resolution in target folder
        3. Context tracker fallback
        4. Safe scoped search (searches whole system if folder_path not specified)
        5. Polymorphic launch dispatch (CodeFileHandler vs MediaFileHandler)
        """
        raw_query = str(filename_or_query).strip().strip("'\"")
        target_path = None
        best_conf = 0.0

        # Direct absolute path check
        if os.path.isabs(raw_query) and os.path.isfile(raw_query):
            target_path = raw_query
            best_conf = 1.0

        # 1. Anaphoric Resolution ("that file", "that pdf file", "open it", "the file")
        if not target_path and (self._anaphora.is_anaphoric_reference(raw_query) or raw_query.lower() in ("file", "pdf", "document", "the file", "the pdf")):
            resolved = self._anaphora.resolve(raw_query, self._context, folder_hint=folder_path)
            if resolved and os.path.exists(resolved):
                target_path = resolved
                best_conf = 1.0

        # 2. Check direct path / file inside target folder (if folder_path specified)
        if not target_path and folder_path and os.path.isdir(folder_path):
            target_path = self._search.resolve_file_in_folder(raw_query, folder_path, min_confidence=min_confidence)
            if target_path:
                best_conf = self._search.compute_match_confidence(raw_query, os.path.basename(target_path))

        # 3. Context Tracker fallback with extension hint
        if not target_path or not os.path.exists(target_path):
            ext_hint = self._anaphora.extract_extension_hint(raw_query)
            ctx_cand = self._context.get_last_file(extension=ext_hint)
            if ctx_cand and ctx_cand.get("path") and os.path.exists(ctx_cand["path"]):
                c_conf = self._search.compute_match_confidence(raw_query, ctx_cand.get("filename", ""))
                if c_conf >= min_confidence:
                    target_path = ctx_cand["path"]
                    best_conf = c_conf

        # 4. Scoped Search (whole system if folder_path not specified)
        if not target_path or not os.path.exists(target_path):
            search_roots = [folder_path] if (folder_path and os.path.exists(folder_path)) else None
            matches = self._search.search_files(query=raw_query, base_dirs=search_roots, limit=1, min_confidence=min_confidence)
            if matches and matches[0]["confidence"] >= min_confidence:
                cand_path = matches[0]["path"]
                # Extension validation guard: if user asked for a pdf, do not accept .env or other types
                ext_hint = self._anaphora.extract_extension_hint(raw_query)
                if not ext_hint or cand_path.lower().endswith(ext_hint):
                    target_path = cand_path
                    best_conf = matches[0]["confidence"]

        if not target_path or not os.path.exists(target_path) or best_conf < min_confidence:
            return False, f"Could not find matching file for '{filename_or_query}' (confidence score below {int(min_confidence*100)}%), sir."

        # Record access in context tracker
        self._context.record_file_access(target_path, action="open")

        ext = os.path.splitext(target_path)[1].lower()
        if force_editor or self._code.is_code_file(ext):
            return self._code.open_in_editor(target_path)
        return self._media.open_media_file(target_path)

    def open_file_in_editor(self, filename_or_query: str, folder_path=None,
                            min_confidence: float = 0.50) -> tuple[bool, str]:
        return self.open_file(filename_or_query, folder_path=folder_path,
                              force_editor=True, min_confidence=min_confidence)

    # ── FileOperationsEngine ──────────────────────────────────────────────────
    def open_folder(self, folder_query_or_path: str, min_confidence: float = 0.50) -> tuple[bool, str]:
        return self._ops.open_folder(folder_query_or_path, min_confidence=min_confidence)

    def copy_file(self, src: str, dst_dir: str) -> tuple[bool, str]:
        return self._ops.copy_file(src, dst_dir)

    def move_file(self, src: str, dst_dir: str) -> tuple[bool, str]:
        return self._ops.move_file(src, dst_dir)

    def rename_file(self, file_path: str, new_name: str) -> tuple[bool, str]:
        return self._ops.rename_file(file_path, new_name)

    def delete_file(self, file_path: str, permanent: bool = False) -> tuple[bool, str]:
        return self._ops.delete_file(file_path, permanent=permanent)

    def create_directory(self, dir_name: str, parent_path=None) -> str:
        return self._ops.create_directory(dir_name, parent_path=parent_path)

    def create_file(self, filename: str, folder_path=None, content: str = "") -> dict:
        return self._ops.create_file(filename, folder_path=folder_path, content=content)

    def watch_folder(self, path: str, callback, interval: float = 2.0):
        return self._ops.watch_folder(path, callback, interval=interval)


# Primary singleton — the only object external modules need to import
file_engine = FileEngine()
