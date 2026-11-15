"""
JARVIS / R-CHER Cognitive Task Planner.
Powered entirely by LLM dynamic reasoning and agentic decomposition.
Zero hardcoded regex tollbooths.
"""
import re
from jarvis.core.llm_provider import llm_manager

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
        # FAST & SAFE ALARM / TIMER / CLOCK DECOMPOSITION
        # =============================================================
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

        # =============================================================
        # PRIMARY COGNITIVE REASONING LAYER: LLM ALWAYS DECIDES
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
                return llm_plan
        except Exception as e:
            print(f"[Planner Cognitive Engine Offline: {e}]")

        # =============================================================
        # MINIMAL OFFLINE EMERGENCY FALLBACK (Only if LLM is unreachable)
        # =============================================================
        return self._minimal_offline_fallback(text)

    def _minimal_offline_fallback(self, instruction: str) -> list[dict]:
        """
        Barebones emergency offline fallback when no internet/model is reachable.
        Only covers basic system actions (volume, mute, emergency app launch).
        """
        text = instruction.lower().strip()
        plan = []

        if "mute" in text and "unmute" not in text:
            return [{"action": "audio_mute", "label": "Mute audio (offline)"}]
        if "unmute" in text:
            return [{"action": "audio_unmute", "label": "Unmute audio (offline)"}]
        if "volume up" in text:
            return [{"action": "audio_set_volume", "target": 70, "label": "Set volume to 70% (offline)"}]
        if "volume down" in text:
            return [{"action": "audio_set_volume", "target": 30, "label": "Set volume to 30% (offline)"}]
        if text.startswith("play ") or text.startswith("listen to "):
            target = text.replace("play ", "").replace("listen to ", "").strip()
            return [{"action": "play_media", "target": target, "platform": "auto", "label": f"Play '{target}' (offline)"}]
        if any(w in text for w in ("pause music", "pause song")):
            return [{"action": "media_control", "command": "pause", "label": "Pause media (offline)"}]
        if any(w in text for w in ("resume music", "resume song")):
            return [{"action": "media_control", "command": "resume", "label": "Resume media (offline)"}]

        # If offline and unable to plan, hand over to self-solve / local execution
        return plan

planner = Planner()
