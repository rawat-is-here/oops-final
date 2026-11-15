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

    @staticmethod
    def compute_match_confidence(query: str, candidate_name: str) -> float:
        """
        Computes a normalized confidence score [0.0 to 1.0] between a query and a candidate name.
        Accounts for speech-to-text noise, stop words, substring containment, sequence similarity, and token overlap.
        """
        import difflib
        q = query.strip().lower()
        c = candidate_name.strip().lower()
        if not q or not c:
            return 0.0

        if q == c:
            return 1.0

        # Strip common filler/conversational words
        stop = {'folder', 'directory', 'the', 'a', 'an', 'file', 'named', 'called', 'on', 'in', 'desktop', 'documents', 'downloads', 'my', 'find', 'show', 'search', 'there', 'is', 'please'}
        q_tokens = [w for w in q.replace('.', ' ').replace('-', ' ').replace('_', ' ').split() if w not in stop]
        c_tokens = [w for w in c.replace('.', ' ').replace('-', ' ').replace('_', ' ').split() if w not in stop]

        q_clean = " ".join(q_tokens) or q
        c_clean = " ".join(c_tokens) or c

        if q_clean == c_clean:
            return 0.98

        q_set = set(q_tokens)
        c_set = set(c_tokens)

        # 1. Word / Token similarity
        token_score = 0.0
        if q_set and c_set:
            common = q_set & c_set
            exact_overlap = len(common) / max(len(q_set), 1)
            # Check partial word matches (e.g. 'scratch' vs 'scratches', 'safe' vs 'se')
            similar_words = 0
            for qw in q_set:
                best_w_sim = max((difflib.SequenceMatcher(None, qw, cw).ratio() for cw in c_set), default=0.0)
                if best_w_sim >= 0.70:
                    similar_words += best_w_sim
            word_sim_ratio = similar_words / max(len(q_set), 1)
            token_score = max(exact_overlap, word_sim_ratio)

        # 2. Sequence similarity
        seq_ratio = difflib.SequenceMatcher(None, q_clean, c_clean).ratio()

        # If neither token matches nor sequence is strong, penalize scattered letter matches
        if token_score == 0.0 and seq_ratio < 0.60:
            base_score = seq_ratio * 0.5
        else:
            base_score = max(seq_ratio, token_score)

        # Substring bonus if one is a meaningful substring of the other
        for qw in q_set:
            if len(qw) >= 4 and any(qw in cw for cw in c_set):
                base_score = max(base_score, 0.75)
                break

        # Extension check
        for ext in ('.html', '.htm', '.txt', '.py', '.json', '.md', '.bat', '.pptx', '.pdf', '.docx', '.cpp', '.h', '.hpp'):
            if ext in q:
                if c.endswith(ext):
                    base_score = min(1.0, base_score + 0.15)
                else:
                    base_score = max(0.0, base_score - 0.20)
                break

        return round(min(1.0, max(0.0, base_score)), 3)

    def list_folder_files(self, folder: str = "desktop", extension: str = "") -> list[dict]:
        """List files in target directory, optionally filtered by extension."""
        target_dir = self.resolve_folder_path(folder)
        ext = extension.lower().strip()
        if ext and not ext.startswith("."):
            ext = f".{ext}"
        types = [ext] if ext else None
        return self.search_files(file_types=types, base_dirs=[target_dir], limit=25)

    def search_files(self, query: str = "", file_types: list[str] = None, base_dirs: list[str] = None, limit: int = 30, min_confidence: float = 0.40) -> list[dict]:
        """
        Fast disk search within authorized directories by filename, query string, or file extension.
        Filters candidates below min_confidence (default 40%) and sorts by nearest best match.
        """
        security_manager.check_permission("search_files", PermissionLevel.READ)
        target_dirs = base_dirs or self.authorized_dirs
        types_lower = [t.lower() if t.startswith(".") else f".{t.lower()}" for t in file_types] if file_types else []
        query_strip = query.strip()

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

                    # Compute confidence score against query
                    if query_strip:
                        conf = self.compute_match_confidence(query_strip, fname)
                        if conf < min_confidence:
                            continue
                    else:
                        conf = 1.0

                    fpath = os.path.join(root, fname)
                    try:
                        stat = os.stat(fpath)
                        matches.append({
                            "path": fpath,
                            "filename": fname,
                            "ext": ext,
                            "confidence": conf,
                            "confidence_percent": round(conf * 100, 1),
                            "size": stat.st_size,
                            "mtime": stat.st_mtime,
                            "mtime_formatted": datetime.datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                        })
                    except (OSError, PermissionError):
                        continue

        # Sort primarily by confidence score descending, secondarily by mtime descending
        matches.sort(key=lambda x: (x["confidence"], x["mtime"]), reverse=True)
        results = matches[:limit]
        audit_logger.log("search_files", PermissionLevel.READ, "SUCCESS", query, f"Found {len(results)} matches (>= {int(min_confidence*100)}% conf)")
        return results

    def search_folders(self, query: str = "", base_dirs: list[str] = None, limit: int = 15, min_confidence: float = 0.40) -> list[dict]:
        """
        Fast disk search within authorized directories specifically for folders/directories.
        Filters candidates below min_confidence (default 40%) and sorts by nearest best match.
        """
        security_manager.check_permission("search_folders", PermissionLevel.READ)
        target_dirs = base_dirs or self.authorized_dirs
        query_strip = query.strip()
        matches = []
        for bdir in target_dirs:
            if not os.path.exists(bdir):
                continue
            for root, dirs, _ in os.walk(bdir):
                dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("node_modules", "__pycache__", "venv", ".venv")]
                for dname in dirs:
                    conf = self.compute_match_confidence(query_strip, dname) if query_strip else 1.0
                    if conf >= min_confidence:
                        dpath = os.path.join(root, dname)
                        try:
                            stat = os.stat(dpath)
                            matches.append({
                                "path": dpath,
                                "name": dname,
                                "confidence": conf,
                                "confidence_percent": round(conf * 100, 1),
                                "mtime": stat.st_mtime,
                                "mtime_formatted": datetime.datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                            })
                        except (OSError, PermissionError):
                            continue

        # Sort primarily by confidence score descending, secondarily by mtime descending
        matches.sort(key=lambda x: (x["confidence"], x["mtime"]), reverse=True)
        results = matches[:limit]
        audit_logger.log("search_folders", PermissionLevel.READ, "SUCCESS", query, f"Found {len(results)} folders (>= {int(min_confidence*100)}% conf)")
        return results

    def open_folder(self, folder_query_or_path: str, min_confidence: float = 0.40) -> tuple[bool, str]:
        """
        Open a directory in native Windows File Explorer.
        Finds the nearest best match with at least min_confidence (40%).
        """
        import subprocess
        security_manager.check_permission("open_folder", PermissionLevel.NORMAL_CONTROL, target=folder_query_or_path)
        path = folder_query_or_path.strip().strip("'\"")

        if os.path.isabs(path) and os.path.isdir(path):
            target_path = path
            conf_note = ""
        else:
            alias_path = self.resolve_folder_path(path)
            if os.path.exists(alias_path) and path.lower() in ("desktop", "documents", "downloads", "workspace"):
                target_path = alias_path
                conf_note = ""
            else:
                results = self.search_folders(path, limit=1, min_confidence=min_confidence)
                if results and results[0]["confidence"] >= min_confidence:
                    target_path = results[0]["path"]
                    conf_pct = results[0]["confidence_percent"]
                    conf_note = f" (nearest match with {conf_pct}% confidence)"
                else:
                    return False, f"No matching folder found for '{path}' (confidence score below 40%)."

        try:
            os.startfile(target_path)
            audit_logger.log("open_folder", PermissionLevel.NORMAL_CONTROL, "SUCCESS", target_path, "Opened in Explorer")
            return True, f"opened folder '{os.path.basename(target_path)}'{conf_note}"
        except Exception:
            try:
                subprocess.Popen(["explorer.exe", target_path])
                audit_logger.log("open_folder", PermissionLevel.NORMAL_CONTROL, "SUCCESS", target_path, "Opened via explorer.exe")
                return True, f"opened folder '{os.path.basename(target_path)}'{conf_note}"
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

    def create_file(self, filename: str, folder_path: str = None, content: str = "") -> dict:
        """
        Create a new file within the target folder (or user's Desktop/Documents/Workspace).
        Level 3 (Modification) operation.
        """
        if folder_path is None or not os.path.exists(folder_path):
            from jarvis.config.settings import WORKSPACE_DIR
            folder_path = str(WORKSPACE_DIR)

        # Normalize filename
        clean_name = os.path.basename(filename).strip()
        if not clean_name:
            clean_name = "new_text_file.txt"
        elif not os.path.splitext(clean_name)[1]:
            clean_name += ".txt"

        target_path = os.path.normpath(os.path.join(folder_path, clean_name))
        security_manager.check_permission("create_file", PermissionLevel.MODIFICATION, target=target_path)

        try:
            with open(target_path, "w", encoding="utf-8") as f:
                f.write(content)
            verified = os.path.exists(target_path)
            audit_logger.log(
                "create_file",
                PermissionLevel.MODIFICATION,
                "SUCCESS" if verified else "FAILED",
                target_path,
                f"Created file with {len(content)} chars"
            )
            return {"success": verified, "path": target_path, "filename": clean_name}
        except Exception as e:
            audit_logger.log("create_file", PermissionLevel.MODIFICATION, "FAILED", target_path, str(e))
            return {"success": False, "error": str(e)}

    def resolve_file_in_folder(self, filename_or_query: str, folder_path: str = None, min_confidence: float = 0.40) -> str | None:
        """
        Intelligently resolves a file inside a target folder.
        Finds the nearest best match with confidence >= min_confidence (default 40%).
        """
        if folder_path is None or not os.path.exists(folder_path):
            from jarvis.config.settings import WORKSPACE_DIR
            folder_path = str(WORKSPACE_DIR)

        query = filename_or_query.strip()
        direct = os.path.join(folder_path, query)
        if os.path.exists(direct) and os.path.isfile(direct):
            return direct

        try:
            files = [f for f in os.listdir(folder_path) if os.path.isfile(os.path.join(folder_path, f))]
        except Exception:
            return None

        if not files:
            return None

        candidates = []
        for f in files:
            conf = self.compute_match_confidence(query, f)
            if conf >= min_confidence:
                candidates.append((conf, f))

        if candidates:
            candidates.sort(key=lambda x: x[0], reverse=True)
            return os.path.join(folder_path, candidates[0][1])

        return None

    def open_file(self, filename_or_query: str, folder_path: str = None, force_editor: bool = False, min_confidence: float = 0.40) -> tuple[bool, str]:
        """
        Intelligently opens a target file using its native default Windows application:
        - Music / Audio (.mp3, .wav, .flac, .m4a, .aac, .ogg) -> Default Media Player / Groove
        - Photos / Images (.png, .jpg, .jpeg, .gif, .bmp, .webp) -> Default Photos / Image Viewer
        - Videos (.mp4, .mkv, .avi, .mov, .wmv) -> Default Media Player
        - Documents & Presentations (.pdf, .docx, .pptx, .xlsx) -> Word, PowerPoint, Excel, or PDF Reader
        - Code & Scripts (.py, .js, .html, .cpp, .json) -> VS Code or default code editor
        """
        import subprocess
        target_path = self.resolve_file_in_folder(filename_or_query, folder_path, min_confidence=min_confidence)
        if not target_path or not os.path.exists(target_path):
            matches = self.search_files(query=filename_or_query, limit=1, min_confidence=min_confidence)
            if matches and matches[0]["confidence"] >= min_confidence:
                target_path = matches[0]["path"]
            else:
                return False, f"No matching file found for '{filename_or_query}' (confidence score below 40%)."

        fname = os.path.basename(target_path)
        ext = os.path.splitext(target_path)[1].lower()

        # Audio / Music
        if ext in ('.mp3', '.wav', '.flac', '.aac', '.m4a', '.ogg', '.wma'):
            try:
                os.startfile(target_path)
                return True, f"Opened music track '{fname}' in default media player, sir."
            except Exception as e:
                return False, f"Could not launch music player for '{fname}': {e}"

        # Images & Photos
        if ext in ('.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp', '.svg', '.ico'):
            try:
                os.startfile(target_path)
                return True, f"Opened image '{fname}' in photo viewer, sir."
            except Exception as e:
                return False, f"Could not open image '{fname}': {e}"

        # Videos
        if ext in ('.mp4', '.mkv', '.avi', '.mov', '.wmv', '.webm', '.flv'):
            try:
                os.startfile(target_path)
                return True, f"Opened video '{fname}' in media player, sir."
            except Exception as e:
                return False, f"Could not play video '{fname}': {e}"

        # Documents & Office
        if ext in ('.pdf', '.docx', '.doc', '.pptx', '.ppt', '.xlsx', '.xls'):
            try:
                os.startfile(target_path)
                return True, f"Opened document '{fname}' in default application, sir."
            except Exception as e:
                return False, f"Could not open document '{fname}': {e}"

        # Code & Scripts (or explicit editor request on text files)
        code_extensions = ('.py', '.js', '.ts', '.html', '.css', '.json', '.cpp', '.c', '.h', '.hpp', '.bat', '.sh', '.yml', '.yaml')
        if ext in code_extensions or force_editor:
            try:
                subprocess.Popen(["code", target_path], shell=True)
                return True, f"Opened '{fname}' in VS Code, sir."
            except Exception:
                pass
            try:
                os.startfile(target_path)
                return True, f"Opened '{fname}' in default editor, sir."
            except Exception as e:
                return False, f"Failed to open '{fname}' in editor: {e}"

        # Fallback for all other files: Windows native association
        try:
            os.startfile(target_path)
            return True, f"Opened '{fname}' in default application, sir."
        except Exception as e:
            return False, f"Failed to open '{fname}': {e}"

    def open_file_in_editor(self, filename_or_query: str, folder_path: str = None, min_confidence: float = 0.40) -> tuple[bool, str]:
        """
        Opens a target file in code editor.
        If called on audio, image, or video, intelligently routes to native media player/photo viewer instead of VS Code.
        """
        return self.open_file(filename_or_query, folder_path=folder_path, force_editor=True, min_confidence=min_confidence)

    def edit_file(self, filename_or_query: str, folder_path: str = None, target_block: str = "", replacement_block: str = "", append_text: str = "", instruction: str = "") -> tuple[bool, str]:
        """
        Programmatically modifies inside content of a file.
        Supports:
        1. Exact substring replacements: target_block -> replacement_block.
        2. Semantic natural-language modifications: uses LLM to inspect actual file content
           and locate exact block to modify (e.g. changing title, styling, buttons, or text).
        3. Appending content.
        4. Opening in editor if no modification details are given.
        """
        import json
        import re
        target_path = self.resolve_file_in_folder(filename_or_query, folder_path)
        if not target_path or not os.path.exists(target_path):
            return False, f"File matching '{filename_or_query}' was not found in folder."

        fname = os.path.basename(target_path)
        try:
            with open(target_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()

            new_content = None

            # 1. Direct exact replacement
            if target_block and target_block in content and "<" not in target_block:
                new_content = content.replace(target_block, replacement_block, 1)

            # 2. Semantic replacement via LLM file inspection
            elif instruction or target_block or replacement_block:
                try:
                    from jarvis.core.llm_provider import llm_manager
                    prompt_task = instruction or f"Replace {target_block} with {replacement_block}"
                    snippet = content[:8000]
                    prompt = (
                        f"Task: {prompt_task}\n"
                        f"Locate the exact block in the file to modify and generate the replacement.\n"
                        f"Return ONLY valid JSON with keys \"old_block\" and \"new_block\". No commentary.\n\n"
                        f"File Content (first section):\n{snippet}"
                    )
                    res = llm_manager.provider.generate(
                        prompt=prompt,
                        system_prompt="You are an expert code editor. Output valid JSON only with keys old_block and new_block.",
                        max_tokens=600,
                        temperature=0.1
                    )
                    m = re.search(r'\{.*\}', res, re.DOTALL)
                    if m:
                        data = json.loads(m.group(0))
                        old_blk = data.get("old_block", "")
                        new_blk = data.get("new_block", "")
                        if old_blk and old_blk in content:
                            new_content = content.replace(old_blk, new_blk, 1)
                except Exception as llm_err:
                    print(f"[FileEngine Semantic Edit Error] {llm_err}")

            # 3. Append text
            if new_content is None and append_text:
                if not content.endswith("\n"):
                    content += "\n"
                new_content = content + append_text + "\n"

            # 4. If no content modification was successfully made, open in editor for user
            if new_content is None:
                return self.open_file_in_editor(filename_or_query, folder_path)

            with open(target_path, "w", encoding="utf-8") as f:
                f.write(new_content)

            audit_logger.log("edit_file", PermissionLevel.MODIFICATION, "SUCCESS", target_path, "Modified file inside content")
            return True, f"Successfully updated inside content of '{fname}', sir."
        except Exception as e:
            return False, f"Failed to edit '{fname}': {e}"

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
