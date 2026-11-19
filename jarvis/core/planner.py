"""
JARVIS / R-CHER Cognitive Task Planner.
Powered entirely by LLM dynamic reasoning and agentic decomposition.
Zero hardcoded regex tollbooths.
"""
import re
from jarvis.core.llm_provider import llm_manager
from jarvis.core.fast_intent_matcher import fast_intent_matcher

class Planner:
    def decompose(self, instruction: str) -> list[dict]:
        """
        Decomposes natural language instruction into an executable plan of action dictionaries.
        The LLM is the SOLE COGNITIVE LAYER: It reasons over instructions dynamically,
        understands multi-turn conversation context, and maps intents to tool actions or self-evolution.
        """
        text = instruction.strip()
        if not text:
            return []

        # =============================================================
        # 1. TIER 0: SUB-MILLISECOND FAST-PATH INTENT MATCHER (<0.1ms)
        # Matches 800+ deterministic single-intent and setting commands offline.
        # Eliminates 1.5-3.5s cloud LLM roundtrip latency for standard commands!
        # =============================================================
        fast_plan = fast_intent_matcher.match(text)
        if fast_plan is not None:
            return fast_plan

        # =============================================================
        # 2. TIER 1: ONLINE COGNITIVE LLM (Compound, Reasoning, Complex)
        # =============================================================
        try:
            llm_plan = llm_manager.decompose_instruction(text)
            if isinstance(llm_plan, list):
                # Guard: ensure no alarm task slips into blocking self-solve
                for step in llm_plan:
                    if step.get("action") == "self_solve_task":
                        task_text = str(step.get("task", "")).lower()
                        if "alarm" in task_text or "reminder" in task_text:
                            from jarvis.engines.alarm_engine import alarm_engine
                            parsed = alarm_engine.parse_time_string(text)
                            if parsed:
                                hr, mn = parsed
                                period = "AM" if hr < 12 else "PM"
                                disp_hr = hr if hr <= 12 else hr - 12
                                if disp_hr == 0:
                                    disp_hr = 12
                                t_str = f"{disp_hr}:{mn:02d} {period}"
                                step.update({"action": "set_alarm", "target": t_str, "label": f"Set alarm for {t_str}"})
                        elif any(k in task_text or k in text.lower() for k in (
                            "powershell", "system", "hardware", "network", "port", "usb", "device", "driver",
                            "service", "firewall", "adapter", "mac address", "ip address", "gateway", "dns",
                            "registry", "uptime", "boot", "process", "specs", "thread", "connection", "wifi",
                            "bluetooth", "version", "build", "whoami", "user", "ping"
                        )):
                            # Divert unhandled system/hardware tasks to dynamic PowerShell synthesizer
                            step.update({"action": "powershell_dynamic", "task": text, "label": f"PowerShell: {text}"})
                return llm_plan
        except Exception as e:
            print(f"[Planner Cognitive Engine Offline: {e}]")

        # =============================================================
        # 2. EMERGENCY OFFLINE FALLBACK (Only if LLM is offline/unreachable)
        # =============================================================
        return self._offline_fallback_planner(text)

    def _offline_fallback_planner(self, text: str) -> list[dict]:
        """
        Comprehensive rule-based fallback when no internet/model is reachable.
        Guarantees basic hardware, file, media, and alarm functions remain usable offline.
        """
        t_low = text.lower().strip()
        if "alarm" in t_low or "wake me up" in t_low:
            if any(w in t_low for w in ("cancel", "stop", "remove", "delete")):
                return [{"action": "cancel_alarm", "target": "all", "label": "Cancel alarms"}]
            if any(w in t_low for w in ("list", "show", "what are", "my alarms")):
                return [{"action": "list_alarms", "label": "List active alarms"}]
            if "clock" in t_low and any(w in t_low for w in ("open", "launch", "start")):
                return [{"action": "open_clock_app", "label": "Open Windows Clock"}]
            from jarvis.engines.alarm_engine import alarm_engine
            parsed = alarm_engine.parse_time_string(text)
            if parsed:
                hr, mn = parsed
                period = "AM" if hr < 12 else "PM"
                disp_hr = hr if hr <= 12 else hr - 12
                if disp_hr == 0:
                    disp_hr = 12
                t_str = f"{disp_hr}:{mn:02d} {period}"
                return [{"action": "set_alarm", "target": t_str, "label": f"Set alarm for {t_str}"}]

        if "timer" in t_low:
            if any(w in t_low for w in ("cancel", "stop", "reset")):
                return [{"action": "cancel_alarm", "target": "timer", "label": "Cancel timers"}]
            from jarvis.engines.alarm_engine import alarm_engine
            sec = alarm_engine.parse_duration_string(text)
            if sec:
                return [{"action": "set_timer", "duration": sec, "label": f"Set timer for {sec}s"}]

        # Telemetry & Hardware status fast paths (GPU, CPU, RAM, Storage, Battery, System Telemetry)
        # Uses word boundaries (\b) to avoid false collisions (e.g. "ram" in "telegram" or "whats" in "whatsapp")
        _telem_targets = r'\b(?:gpu|graphics card|video controller|vram|display adapter|cpu|processor|compute load|ram|memory usage|virtual memory|disk space|storage space|storage status|free space|system telemetry|system status|telemetry status|system health|diagnostics|overall system|hardware status)\b'
        _telem_triggers = r'\b(?:status|whats|what is|how is|how are|check|usage|load|telemetry|health|doing|holding|overloaded|running|diagnostic|diagnostics)\b'
        if re.search(_telem_targets, t_low, re.I) and re.search(_telem_triggers, t_low, re.I):
            return [{"action": "get_system_telemetry", "target": t_low, "label": f"Check {t_low}"}]

        if "battery" in t_low or "charging" in t_low:
            return [{"action": "get_battery_status", "label": "Check battery percentage"}]

        if "scroll" in t_low:
            amount = 5
            for w in t_low.split():
                if w.isdigit():
                    try:
                        amount = int(w)
                    except ValueError:
                        pass
            if any(w in t_low for w in ("up", "top", "previous")):
                return [{"action": "scroll_up", "amount": amount, "label": f"Scroll up {amount} notches"}]
            return [{"action": "scroll_down", "amount": amount, "label": f"Scroll down {amount} notches"}]

        if any(w in t_low for w in ("minimize", "minimise")):
            target_app = t_low
            for kw in ("minimise", "minimize", "window", "app", "the", "please"):
                target_app = target_app.replace(kw, "").strip()
            return [{"action": "minimize_app", "target": target_app or "current", "label": f"Minimize {target_app or 'window'}"}]

        if any(w in t_low for w in ("maximize", "maximise")):
            target_app = t_low
            for kw in ("maximise", "maximize", "window", "app", "the", "please"):
                target_app = target_app.replace(kw, "").strip()
            return [{"action": "maximize_app", "target": target_app or "current", "label": f"Maximize {target_app or 'window'}"}]

        # Fast path for web browsing, internet roaming, and downloads
        if any(w in t_low for w in ("roam internet", "roam web", "browse internet", "roam the web", "explore the web", "roam the internet")):
            tgt = t_low
            for kw in ("roam internet about", "roam internet", "roam web about", "roam web", "browse internet about", "browse internet", "roam the web about", "roam the web", "explore the web for", "explore the web", "roam the internet about", "roam the internet", "please"):
                tgt = tgt.replace(kw, "").strip()
            return [{"action": "browser_roam", "target": tgt or "current topic", "label": f"Roam internet about {tgt or 'topic'}"}]

        if any(w in t_low for w in ("download file", "download from", "download url", "download content")):
            # Check for direct URL
            url_match = re.search(r'https?://[^\s<>"]+', text)
            if url_match:
                return [{"action": "download_file", "url": url_match.group(0), "label": f"Download file from {url_match.group(0)}"}]
            tgt = t_low
            for kw in ("download file", "download from", "download url", "download content", "download", "the", "please"):
                tgt = tgt.replace(kw, "").strip()
            if tgt.startswith("http"):
                return [{"action": "download_file", "url": tgt, "label": f"Download file from {tgt}"}]

        if any(w in t_low for w in ("download images", "download photos", "download pictures")):
            return [{"action": "download_page_media", "media_type": "images", "label": "Download images from page"}]

        if any(w in t_low for w in ("download pdfs", "download documents", "download pdf")):
            return [{"action": "download_page_media", "media_type": "pdfs", "label": "Download PDFs from page"}]

        if any(w in t_low for w in ("save page", "download page", "save this page", "download this page")):
            fmt = "html" if "html" in t_low else "markdown"
            return [{"action": "browser_save_page", "format": fmt, "label": f"Save webpage as {fmt}"}]

        if any(w in t_low for w in ("read page", "read the page", "read screen", "read the screen", "read the browser", "what does the page say", "what's on the screen", "summarize page", "summarize the page", "explain the page", "what is on the screen")):
            return [{"action": "browser_read_page", "max_chars": 1500, "label": "Read active webpage"}]

        if any(w in t_low for w in ("click on", "click link", "follow link", "open link")) and not any(w in t_low for w in ("clock", "alarm")):
            tgt = t_low
            for kw in ("click on link", "click on", "follow link to", "follow link", "open link to", "open link", "the", "please"):
                tgt = tgt.replace(kw, "").strip()
            if tgt:
                return [{"action": "browser_follow_link", "target": tgt, "label": f"Click on '{tgt}'"}]

        if any(w in t_low for w in ("list links", "show links", "get links", "what are the links")):
            return [{"action": "browser_get_links", "label": "List links on active page"}]

        if t_low in ("go back", "browser back", "navigate back", "previous page"):
            return [{"action": "browser_navigate", "command": "back", "label": "Navigate back"}]

        if t_low in ("go forward", "browser forward", "navigate forward", "next page"):
            return [{"action": "browser_navigate", "command": "forward", "label": "Navigate forward"}]

        if t_low in ("reload page", "refresh page", "refresh browser", "reload browser"):
            return [{"action": "browser_navigate", "command": "refresh", "label": "Refresh page"}]

        # Fast path for anaphoric file references ("open that file", "open that pdf file then", "open that pdf", "open it", "open that document")
        if any(w in t_low for w in (
            "open that file", "open that pdf", "open that document", "open that image", "open that video",
            "open that movie", "open that song", "open that one", "open it", "open that",
            "open the file", "open the pdf", "open the document", "open the movie",
            "read that file", "read that pdf", "read that document", "read it",
            "show that file", "show that image", "show that photo"
        )) or (t_low.startswith("open ") and any(w in t_low for w in ("that", "this", "it")) and not any(w in t_low for w in ("app", "window", "folder", "directory", "browser", "chrome", "edge", "clock"))):
            return [{"action": "open_file", "target": t_low, "label": "Open referenced file"}]

        # Fast path for opening media, images, photos, videos, and documents
        if any(w in t_low for w in ("open file", "open image", "open photo", "open picture", "open music", "open song", "open audio", "open video", "open track", "show image", "show photo", "view image")):
            tgt = t_low
            for kw in ("open file", "open image", "open photo", "open picture", "open music", "open song", "open audio", "open video", "open track", "show image", "show photo", "view image", "open", "show", "view", "the", "please"):
                tgt = tgt.replace(kw, "").strip()
            if tgt:
                return [{"action": "open_file", "target": tgt, "label": f"Open {tgt}"}]

        for ext in ('.mp3', '.wav', '.flac', '.png', '.jpg', '.jpeg', '.gif', '.mp4', '.mkv', '.pdf', '.docx', '.pptx', '.xlsx'):
            if ext in t_low and any(w in t_low for w in ("open", "play", "show", "view", "launch")):
                for w in t_low.split():
                    if ext in w:
                        clean_w = w.strip("'\"")
                        return [{"action": "open_file", "target": clean_w, "label": f"Open {clean_w}"}]

        # Fast path for opening folders & drives
        if any(w in t_low for w in (
            "open folder", "open directory", "launch folder", "explore folder",
            "open the folder", "open the directory", "open d drive", "open e drive",
            "open c drive", "open drive d", "open drive e", "open drive c"
        )) or (
            t_low.startswith("open ") and any(w in t_low for w in (
                "desktop", "documents", "downloads", "movies", "workspace", "scratch se", "scratch",
                "demo days", "study", "d drive", "e drive", "c drive", "d:", "e:", "c:"
            )) and not any(w in t_low for w in (
                "file", "image", "photo", "music", "song", "video", "code", "app", "browser", "chrome", "edge", "clock", "pdf", "word", "excel"
            ))
        ):
            fld = t_low
            for kw in ("open the folder", "open the directory", "open folder", "open directory", "launch folder", "explore folder", "open the", "open", "the", "please"):
                if fld.startswith(kw + " "):
                    fld = fld[len(kw) + 1:].strip()
                elif fld == kw:
                    fld = ""
            return [{"action": "open_folder", "target": fld or "desktop", "label": f"Open folder {fld or 'desktop'}"}]

        # ── NEW: File Navigation Fast Paths (OOP C++ hierarchy) ──────────────
        # Check if there are files of specific type in a folder (e.g. "is there any pdf file in downloads folder", "recheck again if there is a pdf file in the download folder")
        is_file_inquiry = (
            not any(w in t_low for w in ("how many", "count ", "how many files", "how many items", "how many movies")) and
            any(w in t_low for w in (
                "is there", "are there", "do we have", "do i have", "check if", "check whether",
                "recheck", "any pdf", "any file", "any video", "any document", "any movie",
                "tell if", "see if", "find any", "look for", "search for"
            )) and
            any(ext in t_low for ext in (
                "pdf", "docx", "word", "excel", "xlsx", "pptx", "video", "movie", "song", "audio",
                "image", "photo", "document", "file", "files", "txt", "code", ".py"
            )) and
            any(loc in t_low for loc in ("download", "desktop", "document", "folder", "directory", "in ", "on "))
        )
        if is_file_inquiry:
            ext = ""
            for e in (".pdf", ".docx", ".xlsx", ".pptx", ".mp3", ".mp4", ".mkv", ".png", ".jpg", ".txt", ".py"):
                if e in t_low or e.replace(".", "") in t_low.split():
                    ext = e
                    break
            folder = "downloads" if "download" in t_low else ("desktop" if "desktop" in t_low else ("documents" if "document" in t_low else "desktop"))
            return [{"action": "list_files_in_folder", "folder": folder, "ext": ext, "label": f"Check {ext or 'files'} in {folder}"}]

        # list_directory & folder queries (e.g. "on one drive desktop there is a movies folder tell how many movies are there")
        if any(w in t_low for w in (
            "list files in", "list directory", "show files in", "what files are in",
            "show directory", "files in my", "files on my", "what's in", "what is in",
            "how many movies", "how many files", "how many items", "how many videos", "how many songs",
            "tell how many", "tell me how many", "count files", "count movies",
            "what movies", "movies are there", "files are there", "movies folder",
            "files on d", "files on e", "files on c", "what is on d", "what is on e", "what is on c",
            "what's on d", "what's on e", "what's on c", "on d drive", "on e drive", "on c drive",
            "list d drive", "list e drive", "list c drive", "show d drive", "show e drive"
        )):
            if "movie" in t_low:
                folder = "desktop/movies" if ("desktop" in t_low or "onedrive" in t_low or "one drive" in t_low) else "movies"
                return [{"action": "list_directory", "folder": folder, "label": "List movies in movies folder"}]

            if any(w in t_low for w in ("d drive", "drive d", "on d", "in d", "d:")):
                folder = "D:\\"
            elif any(w in t_low for w in ("e drive", "drive e", "on e", "in e", "e:")):
                folder = "E:\\"
            elif any(w in t_low for w in ("c drive", "drive c", "on c", "in c", "c:")):
                folder = "C:\\"
            else:
                folder = t_low
                for kw in ("list files in", "list directory", "show files in", "what files are in",
                           "show directory", "files in my", "files on my", "what's in", "what is in",
                           "how many files in", "how many items in", "how many",
                           "tell how many", "tell me how many", "count files in",
                           "the", "please", "folder", "directory", "are there in", "are in"):
                    folder = folder.replace(kw, "").strip()
            return [{"action": "list_directory", "folder": folder or "desktop", "label": f"List files in {folder or 'desktop'}"}]

        # get_recent_files
        if any(w in t_low for w in ("recent files", "latest files", "recently modified", "recently created",
                                     "last modified files", "newest files")):
            return [{"action": "get_recent_files", "n": 10, "label": "Get 10 most recent files"}]

        # get_file_tree
        if any(w in t_low for w in ("folder tree", "file tree", "folder structure", "directory tree",
                                     "show structure", "show tree")):
            folder = t_low
            for kw in ("folder tree", "file tree", "folder structure", "directory tree",
                        "show structure", "show tree", "show", "the", "please", "of", "for"):
                folder = folder.replace(kw, "").strip()
            return [{"action": "get_file_tree", "folder": folder or "workspace", "depth": 2, "label": f"Show folder tree of {folder or 'workspace'}"}]

        # get_file_metadata / file info
        if any(w in t_low for w in ("file info", "file details", "file metadata", "metadata of", "details of",
                                     "info about file", "properties of")):
            tgt = t_low
            for kw in ("file info", "file details", "file metadata", "metadata of", "details of",
                        "info about file", "properties of", "the", "please"):
                tgt = tgt.replace(kw, "").strip()
            return [{"action": "get_file_metadata", "target": tgt, "label": f"File metadata for {tgt}"}]

        # copy_file
        if any(w in t_low for w in ("copy file", "copy the file", "duplicate file")):
            tgt = t_low
            for kw in ("copy file", "copy the file", "duplicate file", "please"):
                tgt = tgt.replace(kw, "").strip()
            return [{"action": "copy_file", "target": tgt, "label": f"Copy file {tgt}"}]

        # move_file / rename_file
        if any(w in t_low for w in ("move file", "move the file")):
            tgt = t_low
            for kw in ("move file", "move the file", "please"):
                tgt = tgt.replace(kw, "").strip()
            return [{"action": "move_file", "target": tgt, "label": f"Move file {tgt}"}]

        if any(w in t_low for w in ("rename file", "rename the file")):
            tgt = t_low
            for kw in ("rename file", "rename the file", "please", "to"):
                tgt = tgt.replace(kw, "").strip()
            return [{"action": "rename_file", "target": tgt, "label": f"Rename file {tgt}"}]

        # delete_file
        if any(w in t_low for w in ("delete file", "remove file", "delete the file", "trash the file")):
            tgt = t_low
            for kw in ("delete file", "remove file", "delete the file", "trash the file", "please"):
                tgt = tgt.replace(kw, "").strip()
            return [{"action": "delete_file", "target": tgt, "label": f"Delete file {tgt}"}]

        return self._minimal_offline_fallback(text)

    def _minimal_offline_fallback(self, instruction: str) -> list[dict]:
        """
        Barebones emergency offline fallback when no internet/model is reachable.
        Only covers basic system actions (volume, mute, emergency app launch).
        """
        text = instruction.lower().strip()
        plan = []

        if ("mute" in text and "unmute" not in text) or any(k in text for k in ("mute karo", "awaz band", "sound band")):
            return [{"action": "audio_mute", "label": "Mute audio (offline)"}]
        if "unmute" in text or any(k in text for k in ("unmute karo", "awaz chalu", "sound chalu", "awaz on")):
            return [{"action": "audio_unmute", "label": "Unmute audio (offline)"}]
        if "volume up" in text or any(k in text for k in ("volume badhao", "awaz badhao", "awaz tezi")):
            return [{"action": "audio_set_volume", "target": 70, "label": "Set volume to 70% (offline)"}]
        if "volume down" in text or any(k in text for k in ("volume kam", "awaz kam", "thoda kam karo")):
            return [{"action": "audio_set_volume", "target": 30, "label": "Set volume to 30% (offline)"}]
        if text.startswith("play ") or text.startswith("listen to ") or any(k in text for k in ("gaana chalao", "song chalao", "gaana sunao", "play karo")):
            target = text
            for kw in ("play ", "listen to ", "gaana chalao", "song chalao", "gaana sunao", "play karo", "karo", "chalao", "sunao", "spotify pe ", "youtube pe "):
                target = target.replace(kw, "").strip()
            return [{"action": "play_media", "target": target or text, "platform": "auto", "label": f"Play '{target or text}' (offline)"}]
        if any(w in text for w in ("pause music", "pause song", "gaana roko", "pause karo", "rok do")):
            return [{"action": "media_control", "command": "pause", "label": "Pause media (offline)"}]
        if any(w in text for w in ("resume music", "resume song", "chalu karo", "resume karo")):
            return [{"action": "media_control", "command": "resume", "label": "Resume media (offline)"}]
        if any(w in text for w in ("close window", "app band karo", "window band karo", "band karo")):
            return [{"action": "close_app", "target": "current", "label": "Close window (offline)"}]

        # Check for system/network/powershell/hardware queries in offline fallback
        if any(w in text for w in (
            "port", "connection", "usb", "ip", "gateway", "dns", "uptime", "boot",
            "process", "service", "hardware", "powershell", "version", "wifi", "network"
        )):
            return [{"action": "powershell_dynamic", "task": instruction, "label": f"PowerShell: {instruction}"}]

        # If offline and unable to plan, hand over to self-solve / local execution
        return plan

planner = Planner()
