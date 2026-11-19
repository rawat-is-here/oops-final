"""
JARVIS Core Cognitive Brain (Phase 2):
Orchestrates UNDERSTAND -> PLAN -> CHECK PERMISSIONS -> EXECUTE -> OBSERVE -> VERIFY -> RESPOND.
Coordinates OS, Audio, Browser, and Input engines with verified outcomes.
"""
import win32con
import win32service
# Ensure COM / desktop access is bound to the interactive desktop before any engine initializes COM
try:
    _d = win32service.OpenDesktop("Default", 0, False, win32con.MAXIMUM_ALLOWED)
    _d.SetThreadDesktop()
except Exception:
    pass

import os
import time
import json
import datetime
from pathlib import Path
from jarvis.config.security_policy import security_manager, PermissionLevel
from jarvis.memory.audit_logger import audit_logger
from jarvis.memory.db import get_db_connection
from jarvis.engines.audio_engine import audio_engine
from jarvis.engines.os_engine import os_engine
from jarvis.engines.browser_engine import browser_engine
from jarvis.engines.input_engine import input_engine
from jarvis.engines.file_engine import file_engine
from jarvis.engines.media_engine import media_engine
from jarvis.engines.comm_engine import comm_engine
from jarvis.engines.ui_tree_engine import ui_tree_engine
from jarvis.engines.system_admin_engine import system_admin_engine
from jarvis.memory.memory_manager import memory_manager
from jarvis.core.workflow_orchestrator import workflow_orchestrator
from jarvis.core.llm_provider import llm_manager
from jarvis.perception.voice_output import voice_output
from jarvis.core.planner import planner
from jarvis.core.verifier import verifier

class Brain:
    def __init__(self):
        self._is_processing = False
        self._status_listeners = []

    def add_status_listener(self, callback):
        """Register listener for brain processing status (callback(is_processing: bool, status_text: str))."""
        self._status_listeners.append(callback)

    def _notify(self, processing: bool, status: str):
        self._is_processing = processing
        for l in self._status_listeners:
            try:
                l(processing, status)
            except Exception:
                pass

    def get_computer_user_name(self) -> str:
        """Reads the computer user's display or full name from Windows."""
        try:
            import os
            import ctypes
            try:
                GetUserNameEx = ctypes.windll.secur32.GetUserNameExW
                NameDisplay = 3
                size = ctypes.pointer(ctypes.c_ulong(0))
                GetUserNameEx(NameDisplay, None, size)
                name_buffer = ctypes.create_unicode_buffer(size.contents.value)
                if GetUserNameEx(NameDisplay, name_buffer, size):
                    val = name_buffer.value.strip()
                    if val:
                        return val
            except Exception:
                pass
            return (os.getenv("USERNAME") or os.getenv("USER") or "").strip()
        except Exception:
            return ""

    def generate_wake_status_greeting(self) -> str:
        """
        Synthesizes a wake-up greeting addressing the user by their Windows account name:
        'Welcome back <user> sir.'
        """
        user_name = self.get_computer_user_name()
        if not user_name or user_name.lower() in ("sir", "user", "admin", "owner"):
            return "Welcome back, sir."
        return f"Welcome back, {user_name}, sir."

    def _generate_warm_greeting(self) -> str:
        """Generate a warm, intelligent, time-of-day contextual greeting like JARVIS."""
        now = datetime.datetime.now()
        hour = now.hour
        if 5 <= hour < 12:
            time_greeting = "Good morning, sir."
        elif 12 <= hour < 17:
            time_greeting = "Good afternoon, sir."
        elif 17 <= hour < 22:
            time_greeting = "Good evening, sir."
        else:
            time_greeting = "Burning the midnight oil, sir?"

        details = []
        try:
            vol = audio_engine.get_master_volume()
            if audio_engine.is_muted():
                details.append("audio is muted")
            else:
                details.append(f"volume at {vol}%")
            open_wins = len(os_engine.list_windows())
            if open_wins > 0:
                details.append(f"{open_wins} active window{'s' if open_wins != 1 else ''}")
        except Exception:
            pass

        status_str = f" ({', '.join(details)})" if details else ""
        return f"{time_greeting} Always a pleasure to assist you. All desktop systems are online and responsive{status_str}. How may I help you?"

    def record_interaction(self, role: str, message: str):
        """Store interaction in SQLite conversations table and Conversations/ session directory."""
        try:
            from jarvis.memory.conversation_manager import conversation_manager
            conversation_manager.record_turn(role, message)
        except Exception as e:
            print(f"[Brain ConversationManager Error] {e}")

        try:
            conn = get_db_connection()
            with conn:
                conn.execute("INSERT INTO conversations (role, message) VALUES (?, ?)", (role, message))
        except Exception as e:
            print(f"[Brain DB Error] {e}")

    def process_instruction(self, instruction: str) -> str:
        """
        Executes the cognitive cycle for an instruction.
        UNDERSTAND -> PLAN -> CHECK PERMISSIONS -> EXECUTE -> OBSERVE -> VERIFY -> RESPOND
        """
        if not instruction or not instruction.strip():
            return ""

        instruction = instruction.strip()
        self.record_interaction("user", instruction)
        self._notify(True, f"Understanding: '{instruction}'")
        text_lower = instruction.lower()

        # Check for immediate STOP / Emergency command
        if any(w in text_lower for w in ["emergency stop", "kill switch"]):
            security_manager.trigger_emergency_stop()
            voice_output.stop()
            reply = "Emergency stop activated. All actuators halted."
            self._respond(reply)
            return reply

        if any(w in text_lower for w in ["stop whatever you're doing", "stop what you are doing", "abort task", "cancel action", "halt"]):
            voice_output.stop()
            reply = "Stopped immediately, sir."
            self._respond(reply)
            return reply

        if "reset emergency" in text_lower or "resume operations" in text_lower:
            security_manager.reset_emergency_stop()
            reply = "Emergency stop has been cleared. Systems normal."
            self._respond(reply)
            return reply

        start_time = time.time()
        try:
            # 1. UNDERSTAND & PLAN (Cognitive LLM Decomposition)
            plan = planner.decompose(instruction)
            if not plan:
                reply = self._handle_conversation(instruction)
                self._respond(reply)
                return reply

            # 2. EXECUTE & OBSERVE & VERIFY EACH STEP
            results = []
            for step in plan:
                action = step["action"]
                label = step.get("label", action)
                target = step.get("target", "")

                if action == "self_solve_task":
                    from jarvis.core.self_evolution import get_natural_acknowledgment
                    ack_phrase = get_natural_acknowledgment()
                    self._notify(True, ack_phrase)
                    voice_output.speak(ack_phrase)
                else:
                    self._notify(True, f"Executing: {label}")
                success, note = self._execute_and_verify_step(step)
                results.append((step, success, note))

                if not success:
                    # Attempt automated recovery
                    recovered, recovery_note = self._attempt_recovery(step)
                    if recovered:
                        results[-1] = (step, True, recovery_note)
                    else:
                        # AGENTIC SELF-EVOLUTION: If built-in action failed, solve it
                        from jarvis.core.self_evolution import self_evolution_engine, get_natural_acknowledgment
                        ack_phrase = get_natural_acknowledgment()
                        self._notify(True, ack_phrase)
                        voice_output.speak(ack_phrase)
                        evo_ok, evo_note = self_evolution_engine.autonomously_solve_unhandled_task(
                            task_description=instruction,
                            failure_context=note
                        )
                        if evo_ok:
                            results[-1] = ({"action": "self_solve_task", "target": instruction}, True, evo_note)
                        else:
                            break

            # Record task in SQLite
            duration_ms = int((time.time() - start_time) * 1000)
            self._record_task_history(instruction, plan, results, duration_ms)

            # 3. SYNTHESIZE RESPONSE
            reply = self._synthesize_response(results, instruction)
            self._respond(reply)
            return reply

        except Exception as e:
            err_msg = f"An error occurred while executing your request: {e}"
            audit_logger.log("brain_execution", PermissionLevel.NORMAL_CONTROL, "ERROR", details=str(e))
            self._respond(err_msg)
            return err_msg
        finally:
            self._notify(False, "Ready")

    def _execute_and_verify_step(self, step: dict) -> tuple[bool, str]:
        """Execute a single step and verify outcome against ground truth."""
        action = step["action"]
        target = step.get("target")

        # Audio Actions
        if action == "audio_mute":
            ok = audio_engine.mute()
            verified = verifier.verify_audio_state(expected_muted=True)
            return verified, "laptop muted" if verified else "failed to mute audio"

        elif action == "audio_unmute":
            ok = audio_engine.unmute()
            verified = verifier.verify_audio_state(expected_muted=False)
            return verified, "laptop unmuted" if verified else "failed to unmute audio"

        elif action == "audio_set_volume":
            ok = audio_engine.set_master_volume(int(target))
            verified = verifier.verify_audio_state(expected_volume=int(target))
            return verified, f"volume set to {target}%" if verified else f"failed to set volume to {target}%"

        # Media Playback & Controls
        elif action == "play_media":
            platform = step.get("platform", "auto")
            song_target = step.get("target") or step.get("query") or target or ""
            ok, note = media_engine.play(str(song_target), platform=platform)
            return ok, note

        elif action == "media_control":
            cmd = step.get("command", "play_pause")
            ok, note = media_engine.control(str(cmd))
            return ok, note

        # Communication & Messaging Actions
        elif action == "draft_email":
            recip = step.get("recipient") or step.get("target") or ""
            subj = step.get("subject", "")
            body = step.get("body", "")
            open_comp = step.get("open_composer", True)
            ok, note = comm_engine.draft_email(recipient=recip, subject=subj, body=body, open_composer=open_comp)
            return ok, note

        elif action == "send_whatsapp":
            contact = step.get("contact") or step.get("target") or ""
            msg = step.get("message") or step.get("text") or ""
            auto_send = step.get("auto_send", False)
            ok, note = comm_engine.send_whatsapp(contact=contact, message=msg, auto_send=auto_send)
            return ok, note

        elif action in ("call_whatsapp", "whatsapp_call"):
            contact = step.get("contact") or step.get("target") or ""
            video = bool(step.get("video", False))
            ok, note = comm_engine.call_whatsapp(contact=str(contact), video=video)
            return ok, note

        elif action == "send_telegram":
            contact = step.get("contact") or step.get("target") or ""
            msg = step.get("message") or step.get("text") or ""
            auto_send = step.get("auto_send", False)
            ok, note = comm_engine.send_telegram(contact=contact, message=msg, auto_send=auto_send)
            return ok, note

        # Application Actions
        elif action == "open_app":
            ok = os_engine.launch_app(str(target))
            resolved_name = getattr(os_engine, "last_launched_name", target)
            verified = ok or verifier.verify_app_running(resolved_name)
            return verified, f"opened {resolved_name.lower()}" if verified else f"failed to launch {target}"

        elif action == "switch_app":
            win = os_engine.find_window(str(target))
            if win:
                ok = os_engine.bring_to_foreground(win["hwnd"])
                return ok, f"switched to {target}"
            return False, f"{target} window not found"

        elif action == "minimize_app":
            win = os_engine.find_window(str(target))
            if win:
                ok = os_engine.minimize_window(win["hwnd"])
                return ok, f"minimized {target}"
            return False, f"{target} window not found"

        elif action == "maximize_app":
            win = os_engine.find_window(str(target))
            if win:
                ok = os_engine.maximize_window(win["hwnd"])
                return ok, f"maximized {target}"
            return False, f"{target} window not found"

        elif action == "warm_greeting":
            person = step.get("target") or step.get("person") or target
            if person and str(person).strip() and str(person).lower() not in ("sir", "user", "me", "none", ""):
                p_clean = str(person).strip().capitalize()
                owner = self.get_computer_user_name()
                owner_display = owner.split()[0] if owner else "my user"
                greeting = f"Hello {p_clean}! {owner_display} has told me wonderful things about you, sir. It is an absolute pleasure to meet you. Welcome!"
            else:
                greeting = self._generate_warm_greeting()
            return True, greeting

        elif action == "close_all_apps":
            raw_keep = step.get("keep") or step.get("target") or []
            if isinstance(raw_keep, str):
                raw_keep = [raw_keep]
            clean_keep = [k for k in raw_keep if k and not any(s in str(k).lower() for s in ("yours", "your", "this", "archer", "r-cher", "jarvis"))]
            closed = os_engine.close_all_apps(keep_apps=clean_keep)
            count = len(closed)
            if clean_keep:
                return True, f"closed all {count} open application window{'s' if count != 1 else ''} except {', '.join(clean_keep)}, while keeping my interface active, sir."
            return True, f"closed all {count} open application window{'s' if count != 1 else ''}, keeping my interface active, sir."

        elif action == "close_app":
            target_str = str(target).strip()
            # Guard against "close all windows" slipping in as a specific app target
            if any(s in target_str.lower() for s in ("all the windows", "all windows", "everything")):
                return self._execute_and_verify_step({"action": "close_all_apps", "keep": step.get("keep", [])})

            # Guard against self-termination
            if any(s in target_str.lower() for s in ("yours", "your window", "yourself", "r-cher", "archer")):
                return False, "I cannot close my own core interface during active conversation, sir."

            win = os_engine.find_window(target_str)
            if win:
                ok = os_engine.close_window(win["hwnd"])
                return ok, f"closed {target}" if ok else f"failed to close {target}"
            return False, f"{target} window not found"

        elif action in ("scroll_down", "scroll"):
            amt = int(step.get("amount", 5))
            ok, note = input_engine.scroll(direction="down", amount=amt)
            return ok, note

        elif action == "scroll_up":
            amt = int(step.get("amount", 5))
            ok, note = input_engine.scroll(direction="up", amount=amt)
            return ok, note

        elif action == "list_active_windows":
            wins = os_engine.list_windows()
            count = len(wins)
            titles = [w['title'] for w in wins if w.get('title')]
            titles_str = f" ({', '.join(titles[:4])}{'...' if len(titles) > 4 else ''})" if titles else ""
            return True, f"there are currently {count} active window{'s' if count != 1 else ''}{titles_str}"

        # ── Semantic Screen Perception & UI View Tree Actions ─────────────
        elif action in ("get_window_ui_tree", "get_ui_tree", "inspect_window_tree"):
            win_q = str(target or "active")
            res = ui_tree_engine.get_window_tree(win_q)
            if res.get("success"):
                return True, f"UI View Tree for '{res['window']}':\n{res['tree_view']}"
            return False, res.get("error", f"Could not inspect window tree for '{win_q}'.")

        elif action in ("read_window_content", "read_screen", "read_screen_content"):
            win_q = str(target or "active")
            text = ui_tree_engine.read_window_content(win_q)
            return True, text

        elif action in ("click_ui_element", "click_element"):
            elem = str(step.get("element") or target or "")
            ctype = step.get("control_type")
            win_q = str(step.get("window") or "active")
            ok, note = ui_tree_engine.click_element(elem, control_type=ctype, window_query=win_q)
            return ok, note

        elif action in ("type_into_ui_element", "type_into_element"):
            elem = str(step.get("element") or target or "")
            txt = str(step.get("text") or step.get("content") or "")
            clear = bool(step.get("clear_first", True))
            win_q = str(step.get("window") or "active")
            ok, note = ui_tree_engine.type_into_element(elem, txt, clear_first=clear, window_query=win_q)
            return ok, note

        elif action == "get_running_tasks":
            import psutil
            tasks = [p.name() for p in psutil.process_iter(['name']) if p.name()]
            unique_tasks = sorted(list(set(tasks)))
            count = len(tasks)
            return True, f"there are currently {count} processes running ({len(unique_tasks)} unique tasks)"

        elif action == "get_system_telemetry":
            from jarvis.engines.telemetry_engine import telemetry_engine
            query_ctx = step.get("target") or step.get("focus") or step.get("label") or ""
            res = telemetry_engine.get_telemetry(query=str(query_ctx))
            return res["success"], res["summary"]

        elif action == "get_battery_status":
            from jarvis.engines.telemetry_engine import telemetry_engine
            res = telemetry_engine.get_telemetry(query="battery")
            return res["success"], res["summary"]

        elif action == "get_weather":
            from jarvis.engines.weather_engine import weather_engine
            loc = step.get("target", "")
            data = weather_engine.get_weather(loc)
            return data["success"], data["summary"]

        elif action == "list_files_in_folder":
            fld = step.get("folder", "desktop")
            ext = step.get("ext", "")
            resolved_path = file_engine.resolve_folder_path(str(fld))
            matches = file_engine.list_folder_files(folder=resolved_path, extension=ext)
            folder_title = os.path.basename(resolved_path) or str(fld)
            if matches:
                # Update file context tracker & memory manager for anaphoric continuity
                file_engine.record_files_found(matches, folder=resolved_path, query=f"{fld} {ext}")
                for m in matches:
                    memory_manager.record_activity("file_found", m["filename"], m["path"])
                names = [m["filename"] for m in matches]
                item_label = "movie(s)" if "movie" in folder_title.lower() else f"{ext or ''} file(s)"
                fnames_str = ", ".join(names[:8])
                more = f" and {len(matches) - 8} more" if len(matches) > 8 else ""
                note = f"There are {len(matches)} {item_label} in '{folder_title}': {fnames_str}{more}, sir."
                memory_manager.record_activity("folder_access", folder_title, resolved_path)
                return True, note
            return True, f"No {ext or ''} files found in '{folder_title}', sir."

        elif action == "close_unnecessary_apps":
            keep = step.get("keep", ["chrome", "code"])
            closed = os_engine.close_unnecessary_apps(keep)
            return True, f"closed {len(closed)} unnecessary applications"

        # Browser Actions
        elif action == "browser_open_url":
            meta = browser_engine.open_url(str(target), new_tab=False)
            verified = meta.get("verified", False)
            title = meta.get("title", "target site")
            if verified:
                memory_manager.record_activity("website_visit", title, str(target))
            return verified, f"opened {title}"

        elif action == "browser_search":
            eng = step.get("engine", "google")
            # Open search results directly in user's browser so they see it
            import urllib.parse
            import subprocess
            encoded = urllib.parse.quote_plus(str(target))
            if str(eng).lower() == "youtube":
                search_url = f"https://www.youtube.com/results?search_query={encoded}"
            else:
                search_url = f"https://www.google.com/search?q={encoded}"
            try:
                subprocess.Popen(["cmd", "/c", "start", "", search_url], shell=True)
            except Exception:
                pass

            results = browser_engine.search_web(str(target), engine=eng)
            if results:
                top_title = results[0]["title"]
                return True, f"searched {eng.capitalize()} for '{target}', top result: {top_title}"
            return True, f"searched {eng.capitalize()} for '{target}'"

        elif action == "browser_switch_tab":
            idx = int(target)
            ok = browser_engine.switch_tab(idx)
            return ok, f"switched to Chrome tab #{idx}" if ok else f"could not switch to tab #{idx}"

        elif action == "browser_close_tab":
            ok = browser_engine.close_tab(target)
            return ok, "closed Chrome tab" if ok else "failed to close tab"

        elif action == "browser_read_page":
            content = browser_engine.read_page_content(max_chars=2000)
            if content:
                try:
                    summary = llm_manager.synthesize(
                        f"Summarize the active webpage content concisely for spoken voice response (2-3 sentences max): {content[:1500]}",
                        "Active Webpage Reader"
                    )
                except Exception:
                    summary = content[:200] + "..." if len(content) > 200 else content
                return True, summary
            return False, "could not extract page contents"

        elif action == "browser_research":
            # Compound research flow: Search -> Extract top 3 -> Structured synthesis
            topic = str(target)
            results = browser_engine.search_web(topic)
            if results:
                # Navigate to the first result and extract details
                first_url = results[0].get("url")
                if first_url and first_url.startswith("http"):
                    browser_engine.open_url(first_url)
                    content = browser_engine.read_page_content(max_chars=1200)
                else:
                    content = ""
                titles = [r['title'] for r in results[:3]]
                note = f"researched {topic}. Identified leading options: {', '.join(titles)}"
                return True, note
            return False, f"unable to find search results for {topic}"

        elif action == "browser_follow_link":
            tgt = step.get("target") or target or ""
            res = browser_engine.follow_link(str(tgt))
            if res.get("verified") or res.get("success"):
                title = res.get("title") or res.get("matched_text") or tgt
                return True, f"followed link to {title}"
            return False, res.get("error", f"could not follow link '{tgt}'")

        elif action == "browser_get_links":
            kw = step.get("filter") or ""
            links = browser_engine.get_page_links(filter_keyword=kw, limit=8)
            if links:
                titles = [f"[{l['index']}] {l['text'][:35]}" for l in links[:5]]
                return True, f"found {len(links)} links on page: {', '.join(titles)}"
            return True, "no links found on the active page"

        elif action == "browser_navigate":
            cmd = step.get("command", "back")
            ok = browser_engine.navigate(cmd)
            return ok, f"browser navigated {cmd}" if ok else f"failed to navigate {cmd}"

        elif action == "browser_roam":
            start_tgt = step.get("target") or target or ""
            goal = step.get("query") or start_tgt
            hops_limit = int(step.get("max_hops", 3))
            res = browser_engine.roam_web(str(start_tgt), topic_goal=str(goal), max_hops=hops_limit)
            if res.get("success"):
                total = res.get("total_hops", 1)
                sources = [h.get("title", "") for h in res.get("hops", []) if h.get("title")]
                sources_str = f" across {', '.join(sources[:3])}" if sources else ""
                combined_text = "\n\n".join([f"Hop {h['hop']} ({h['title']}):\n{h['summary']}" for h in res.get("hops", [])])
                try:
                    summary_reply = llm_manager.synthesize(f"Synthesize this web research into 2 concise sentences: {combined_text}", "Web Roaming Synthesis")
                except Exception:
                    summary_reply = "Synthesized information from leading sources."
                return True, f"roamed {total} web pages{sources_str}. {summary_reply}"
            return False, res.get("error", f"could not roam internet for '{start_tgt}'")

        elif action == "download_file":
            dl_url = step.get("url") or step.get("target") or target or ""
            dest = step.get("folder")
            custom_name = step.get("filename")
            res = browser_engine.download_file(str(dl_url), destination_folder=dest, custom_filename=custom_name)
            if res.get("success"):
                fname = res.get("filename")
                fpath = res.get("path")
                size = res.get("size_str", "")
                if fpath:
                    file_engine.record_file_access(fpath, action="download")
                    memory_manager.record_activity("file_download", fname, fpath)
                return True, f"downloaded {fname} ({size}) successfully to your Downloads folder"
            return False, f"failed to download file: {res.get('error', 'unknown error')}"

        elif action == "download_page_media":
            m_type = step.get("media_type", "all")
            limit = int(step.get("limit", 10))
            dest = step.get("folder")
            res = browser_engine.download_page_media(media_type=m_type, limit=limit, destination_folder=dest)
            if res.get("success"):
                count = res.get("count", 0)
                return True, f"downloaded {count} {m_type} from the active page to your Downloads folder"
            return False, res.get("error", f"no {m_type} found to download on this page")

        elif action == "browser_save_page":
            fmt = step.get("format", "markdown")
            custom_name = step.get("filename")
            dest = step.get("folder")
            res = browser_engine.save_page_content(destination_folder=dest, filename=custom_name, format=fmt)
            if res.get("success"):
                return True, f"saved current webpage as {res['filename']} in your Downloads folder"
            return False, res.get("error", "could not save webpage content")

        # Preference & Memory Actions
        elif action == "save_preference":
            pkey = step["key"]
            pval = step["value"]
            memory_manager.set_preference(pkey, pval)
            return True, f"I have noted your preference that {pkey.replace('_', ' ')} is {pval}"

        elif action == "list_preferences":
            prefs = memory_manager.list_preferences()
            formatted = "; ".join([f"{k}: {v}" for k, v in prefs.items()])
            return True, f"Your stored preferences are: {formatted}"

        # File & Folder Intelligence Actions
        elif action == "open_folder":
            target = step.get("target") or step.get("folder") or ""
            ok, note = file_engine.open_folder(str(target), min_confidence=0.50)
            if ok:
                memory_manager.record_activity("folder_access", os.path.basename(str(target)), str(target))
            return ok, note

        elif action == "search_folders":
            query = str(target)
            matches = file_engine.search_folders(query, min_confidence=0.50)
            if matches:
                top_match = matches[0]
                memory_manager.record_activity("folder_access", top_match['name'], top_match['path'])
                count = len(matches)
                conf_str = f" ({top_match['confidence_percent']}% match)" if top_match.get('confidence_percent') else ""
                note = f"Found folder '{top_match['name']}' at {top_match['path']}{conf_str}"
                if count > 1:
                    note += f" (along with {count - 1} other candidate(s))"
                return True, note
            else:
                return False, f"No matching folder found for '{query}' (confidence score below 50%)."

        elif action == "search_files":
            query = str(target)
            matches = file_engine.search_files(query=query, min_confidence=0.50)
            if matches:
                top_match = matches[0]
                count = len(matches)
                conf_str = f" ({top_match['confidence_percent']}% match)" if top_match.get('confidence_percent') else ""
                note = f"Found file '{top_match['filename']}' at {top_match['path']}{conf_str}"
                if count > 1:
                    note += f" (along with {count - 1} other candidate(s))"
                return True, note
            else:
                return False, f"No matching file found for '{query}' (confidence score below 50%)."

        # File Intelligence Actions
        elif action == "find_and_summarize_latest":
            query = step.get("query", "")
            ext = step.get("ext", None)
            latest = file_engine.find_latest_file(query=query, extension=ext)
            if latest:
                summary_data = file_engine.summarize_document(latest["path"])
                summary = summary_data["summary"]
                fname = latest["filename"]
                fpath = latest["path"]
                memory_manager.record_activity("file_read", fname, fpath)
                note = f"found latest file '{fname}' at {fpath}. Summary: {summary}"
                return True, note
            return False, f"no relevant {ext or query or 'files'} found"

        elif action == "open_project_in_vscode":
            proj_name = step.get("target", "FoodZone")
            proj_dir = file_engine.find_project_directory(proj_name)
            if not proj_dir:
                from jarvis.config.settings import WORKSPACE_DIR
                proj_dir = str(WORKSPACE_DIR / proj_name)
                os.makedirs(proj_dir, exist_ok=True)

            launched = os_engine.launch_app("code", args=[proj_dir])
            verified = verifier.verify_app_running("code")
            if verified or launched:
                memory_manager.record_activity("project_open", proj_name, proj_dir)
                return True, f"located {proj_name} at {proj_dir} and opened it in VS Code"
            return False, f"failed to launch VS Code with {proj_name}"

        elif action == "find_project_files":
            from jarvis.config.settings import WORKSPACE_DIR
            ext = step.get("ext", ".py")
            files = file_engine.find_files_in_project(str(WORKSPACE_DIR), extension=ext)
            note = f"found {len(files)} {ext} files in project: {', '.join([os.path.basename(f) for f in files[:5]])}"
            return True, note

        elif action == "create_folder":
            folder_name = step.get("folder_name", "New Folder")
            parent_key = step.get("parent", "documents")
            parent_dir = file_engine.resolve_folder_path(str(parent_key))

            target_path = file_engine.create_directory(folder_name, parent_dir)
            verified = verifier.verify_directory_created(target_path)
            if verified:
                return True, f"created directory '{folder_name}' in {parent_key} at {target_path}"
            return False, f"failed to create directory '{folder_name}'"

        elif action == "create_file":
            filename = step.get("filename") or step.get("target") or "new_text_file.txt"
            folder_path = step.get("folder") or step.get("parent")
            if not folder_path or "<" in str(folder_path):
                last_fld = memory_manager.get_last_opened_folder()
                if last_fld:
                    folder_path = last_fld["entity_path"]
                else:
                    from jarvis.config.settings import WORKSPACE_DIR
                    folder_path = str(WORKSPACE_DIR)
            content = step.get("content", "")
            res = file_engine.create_file(filename=filename, folder_path=folder_path, content=content)
            if res.get("success"):
                fname = res.get("filename", filename)
                fpath = res.get("path", "")
                memory_manager.record_activity("file_write", fname, fpath)
                return True, f"created file '{fname}' at {fpath}"
            return False, f"failed to create file '{filename}': {res.get('error', 'Unknown error')}"

        elif action == "read_and_explain_file":
            target = step.get("target")
            if target and os.path.isabs(target) and os.path.exists(target):
                file_info = {
                    "path": target,
                    "filename": os.path.basename(target)
                }
            elif target:
                files = file_engine.search_files(query=target, limit=1)
                file_info = files[0] if files else None
            else:
                file_info = file_engine.find_latest_file()

            if file_info:
                summary_data = file_engine.summarize_document(file_info["path"])
                memory_manager.record_activity("file_read", file_info["filename"], file_info["path"])
                return True, f"Document '{file_info['filename']}': {summary_data['summary']}"
            return False, "document not found"

        elif action == "open_file":
            filename = step.get("filename") or step.get("target") or ""
            folder_path = step.get("folder")
            if not folder_path or "<" in str(folder_path):
                folder_path = None
            ok, note = file_engine.open_file(filename, folder_path=folder_path, min_confidence=0.50)
            if ok:
                memory_manager.record_activity("file_open", str(filename), str(folder_path or ""))
            return ok, note

        elif action == "open_file_in_editor":
            filename = step.get("filename") or step.get("target") or ""
            folder_path = step.get("folder")
            if not folder_path or "<" in str(folder_path):
                folder_path = None
            ok, note = file_engine.open_file_in_editor(filename, folder_path=folder_path, min_confidence=0.50)
            return ok, note

        elif action == "edit_file":
            filename = step.get("filename") or step.get("target") or ""
            folder_path = step.get("folder")
            if not folder_path or "<" in str(folder_path):
                last_fld = memory_manager.get_last_opened_folder()
                if last_fld:
                    folder_path = last_fld["entity_path"]
                else:
                    from jarvis.config.settings import WORKSPACE_DIR
                    folder_path = str(WORKSPACE_DIR)
            target_blk = step.get("target_block", "")
            repl_blk = step.get("replacement_block", "")
            append_txt = step.get("append_text", "")
            instr = step.get("instruction") or step.get("task") or step.get("label", "")
            ok, note = file_engine.edit_file(
                filename_or_query=filename,
                folder_path=folder_path,
                target_block=target_blk,
                replacement_block=repl_blk,
                append_text=append_txt,
                instruction=instr
            )
            return ok, note

        # ── NEW: OOP File Navigation Actions (C++ hierarchy) ─────────────────
        elif action == "list_directory":
            folder = step.get("folder") or step.get("target") or "desktop"
            result = file_engine.list_directory(str(folder))
            if result.get("error"):
                return False, result["error"]
            files = result.get("files", [])
            folders = result.get("folders", [])
            total = result.get("total", 0)
            path = result.get("path", folder)
            folder_title = os.path.basename(path) or str(folder)
            if files:
                file_engine.record_files_found(files, folder=path, query=str(folder))
                for f in files:
                    memory_manager.record_activity("file_found", f.get("name") or f.get("filename", ""), f.get("path", ""))
            if total == 0:
                return True, f"The folder '{folder_title}' appears to be empty, sir."
            parts = []
            if files:
                fnames = [f['name'] for f in files]
                item_label = "movie(s)" if "movie" in folder_title.lower() else "file(s)"
                parts.append(f"{len(files)} {item_label}: {', '.join(fnames[:8])}")
            if folders:
                parts.append(f"{len(folders)} sub-folder(s): {', '.join(f['name'] for f in folders[:5])}")
            note = f"In '{folder_title}' — " + "; ".join(parts)
            if total > 13:
                note += f" (and more, {total} total)"
            memory_manager.record_activity("folder_access", folder_title, path)
            return True, note

        elif action == "get_recent_files":
            n = int(step.get("n", 10))
            exts = step.get("extensions") or step.get("ext")
            if exts and isinstance(exts, str):
                exts = [exts]
            results = file_engine.get_recent_files(n=n, extensions=exts)
            if not results:
                return False, "No recent files found across authorized directories."
            names = ", ".join(r["filename"] for r in results[:8])
            return True, f"Your {len(results)} most recent files: {names}, sir."

        elif action == "get_file_tree":
            folder = step.get("folder") or step.get("target") or "workspace"
            depth = int(step.get("depth", 2))
            tree = file_engine.get_file_tree(str(folder), depth=depth)
            def _fmt(node, indent=0):
                s = "  " * indent + ("📁 " if node.get("children") else "📄 ") + node["name"] + "\n"
                for child in node.get("children", []):
                    s += _fmt(child, indent + 1)
                return s
            tree_str = _fmt(tree).strip()
            return True, f"Folder structure for '{tree['name']}':\n{tree_str}"

        elif action == "get_file_metadata":
            tgt = step.get("target") or step.get("filename") or ""
            # Try to find the file first
            if not os.path.exists(str(tgt)):
                matches = file_engine.search_files(query=str(tgt), limit=1)
                tgt = matches[0]["path"] if matches else tgt
            meta = file_engine.get_file_metadata(str(tgt))
            if meta.get("error"):
                return False, meta["error"]
            fname = meta.get("filename", os.path.basename(str(tgt)))
            size_kb = meta.get("size_kb", 0)
            mtime = meta.get("mtime_formatted", "unknown")
            ctime = meta.get("ctime_formatted", "unknown")
            ext = meta.get("ext", "unknown")
            return True, (f"'{fname}': type={ext}, size={size_kb} KB, "
                          f"created={ctime}, last modified={mtime}, sir.")

        elif action == "copy_file":
            tgt = step.get("target") or step.get("filename") or ""
            dst = step.get("destination") or step.get("dst") or ""
            if not tgt:
                return False, "No source file specified for copy."
            if not os.path.isfile(str(tgt)):
                matches = file_engine.search_files(query=str(tgt), limit=1)
                if matches:
                    tgt = matches[0]["path"]
                else:
                    return False, f"Could not find file '{tgt}' to copy."
            if not dst:
                dst = str(Path.home() / "Downloads")
            if not os.path.isabs(str(dst)):
                dst = file_engine.resolve_folder_path(str(dst))
            ok, note = file_engine.copy_file(str(tgt), str(dst))
            return ok, note

        elif action == "move_file":
            tgt = step.get("target") or step.get("filename") or ""
            dst = step.get("destination") or step.get("dst") or ""
            if not tgt:
                return False, "No source file specified for move."
            if not os.path.isfile(str(tgt)):
                matches = file_engine.search_files(query=str(tgt), limit=1)
                if matches:
                    tgt = matches[0]["path"]
                else:
                    return False, f"Could not find file '{tgt}' to move."
            if not dst:
                return False, "Please specify a destination folder to move the file to."
            if not os.path.isabs(str(dst)):
                dst = file_engine.resolve_folder_path(str(dst))
            ok, note = file_engine.move_file(str(tgt), str(dst))
            return ok, note

        elif action == "rename_file":
            tgt = step.get("target") or step.get("filename") or ""
            new_name = step.get("new_name") or step.get("name") or ""
            if not tgt or not new_name:
                return False, "Please specify both the file to rename and the new name."
            if not os.path.isfile(str(tgt)):
                matches = file_engine.search_files(query=str(tgt), limit=1)
                if matches:
                    tgt = matches[0]["path"]
                else:
                    return False, f"Could not find file '{tgt}' to rename."
            ok, note = file_engine.rename_file(str(tgt), str(new_name))
            return ok, note

        elif action == "delete_file":
            tgt = step.get("target") or step.get("filename") or ""
            permanent = bool(step.get("permanent", False))
            if not tgt:
                return False, "No file specified for deletion."
            if not os.path.isfile(str(tgt)):
                matches = file_engine.search_files(query=str(tgt), limit=1)
                if matches:
                    tgt = matches[0]["path"]
                else:
                    return False, f"Could not find file '{tgt}' to delete."
            ok, note = file_engine.delete_file(str(tgt), permanent=permanent)
            return ok, note

        # Alarm, Timer & Clock Actions
        elif action == "set_alarm":
            from jarvis.engines.alarm_engine import alarm_engine
            target_str = str(target or step.get("time") or "")
            ok, note = alarm_engine.set_alarm(target_str, label=step.get("label", "Alarm"))
            return ok, note

        elif action == "set_timer":
            from jarvis.engines.alarm_engine import alarm_engine
            dur = step.get("duration") or target or ""
            ok, note = alarm_engine.set_timer(dur, label=step.get("label", "Timer"))
            return ok, note

        elif action == "cancel_alarm":
            from jarvis.engines.alarm_engine import alarm_engine
            ok, note = alarm_engine.cancel_alarm(str(target or ""))
            return ok, note

        elif action == "list_alarms":
            from jarvis.engines.alarm_engine import alarm_engine
            ok, note = alarm_engine.get_active_summary()
            return ok, note

        elif action == "open_clock_app":
            from jarvis.engines.alarm_engine import alarm_engine
            ok, note = alarm_engine.open_clock_app()
            return ok, note

        # Self-Evolution & Code Synthesis Actions (Restricted to 'Scratch se')
        elif action == "self_write_code":
            from jarvis.core.self_evolution import self_evolution_engine
            rel_path = step.get("path") or step.get("target") or "extensions/custom_task.py"
            code = step.get("code", "")
            res = self_evolution_engine.write_code_file(rel_path, code)
            return res["success"], res.get("message") or res.get("error", "Write failed")

        elif action == "self_edit_code":
            from jarvis.core.self_evolution import self_evolution_engine
            rel_path = step.get("path") or step.get("target")
            target_blk = step.get("target_block", "")
            repl_blk = step.get("replacement_block", "")
            res = self_evolution_engine.edit_code_file(rel_path, target_blk, repl_blk)
            return res["success"], res.get("message") or res.get("error", "Edit failed")

        elif action == "self_run_script":
            from jarvis.core.self_evolution import self_evolution_engine
            target = step.get("path") or step.get("target")
            args = step.get("args", [])
            ok, out = self_evolution_engine.execute_custom_script(target, args)
            return ok, out

        elif action == "self_solve_task":
            from jarvis.core.self_evolution import self_evolution_engine
            task_desc = step.get("task") or step.get("target") or str(step)
            ok, out = self_evolution_engine.autonomously_solve_unhandled_task(task_desc)
            return ok, out

        # ── System Administration & Sandboxed PowerShell Actions ─────────────
        elif action == "system_setting_toggle":
            setting = step.get("setting") or step.get("target") or ""
            state = step.get("state")
            if isinstance(state, str):
                if state.lower() in ("true", "on", "enable", "enabled", "1"):
                    state = True
                elif state.lower() in ("false", "off", "disable", "disabled", "0"):
                    state = False
                else:
                    state = None
            ok, note = system_admin_engine.toggle_setting(str(setting), state)
            return ok, note

        elif action == "system_admin_command":
            cmd = step.get("command") or step.get("target") or ""
            timeout = int(step.get("timeout", 15))
            ok, output = system_admin_engine.run_powershell(str(cmd), timeout_sec=timeout)
            return ok, output

        elif action in ("powershell_dynamic", "powershell_synthesize"):
            task_desc = step.get("task") or step.get("target") or step.get("command") or ""
            ok, output = system_admin_engine.synthesize_and_run_powershell(str(task_desc))
            return ok, output

        elif action in ("lock_workstation", "lock_pc"):
            ok, note = system_admin_engine.lock_pc()
            return ok, note

        elif action in ("sleep_system", "sleep_pc"):
            ok, note = system_admin_engine.sleep_pc()
            return ok, note

        elif action == "manage_service":
            svc = step.get("service") or step.get("target") or ""
            op = step.get("operation") or step.get("op") or "status"
            ok, note = system_admin_engine.manage_service(str(svc), str(op))
            return ok, note

        elif action in ("get_battery_status", "check_battery", "battery_status"):
            st = system_admin_engine.get_battery_status()
            return True, st.get("state_summary", "Battery telemetry unavailable.")

        elif action in ("get_storage_analysis", "check_storage", "storage_status", "disk_space"):
            st = system_admin_engine.get_storage_analysis()
            return True, st.get("summary", "Storage status retrieved.")

        elif action in ("empty_recycle_bin", "clean_recycle_bin", "clear_trash"):
            ok, note = system_admin_engine.empty_recycle_bin()
            return ok, note

        elif action in ("clean_temp_files", "clean_temp", "clear_temp"):
            ok, note = system_admin_engine.clean_temp_files()
            return ok, note

        elif action in ("get_system_overview", "get_system_specs", "system_specs", "system_uptime"):
            st = system_admin_engine.get_system_overview()
            return True, st.get("summary", "System telemetry retrieved.")

        elif action in ("switch_projection", "display_mode", "projection_mode"):
            mode = step.get("mode") or step.get("target") or "extend"
            ok, note = system_admin_engine.switch_projection(str(mode))
            return ok, note

        elif action in ("set_brightness", "change_brightness"):
            lvl = step.get("level") or step.get("target") or 70
            try:
                import re as _re
                lvl_int = int(_re.sub(r"[^\d]", "", str(lvl)))
            except Exception:
                lvl_int = 70
            ok, note = system_admin_engine.set_brightness(lvl_int)
            return ok, note

        elif action in ("open_settings_page", "open_settings", "windows_settings"):
            pg = step.get("page") or step.get("target") or "settings"
            ok, note = system_admin_engine.open_settings_page(str(pg))
            return ok, note

        elif action in ("set_wallpaper", "change_wallpaper"):
            wp = step.get("path") or step.get("target") or ""
            ok, note = system_admin_engine.set_wallpaper(str(wp))
            return ok, note

        elif action == "set_power_plan":
            plan = step.get("plan") or step.get("target") or "balanced"
            ok, note = system_admin_engine.set_power_plan(str(plan))
            return ok, note

        elif action == "flush_dns":
            ok, note = system_admin_engine.toggle_setting("dns")
            return ok, note

        elif action == "check_wifi_status":
            info = system_admin_engine.get_wifi_status()
            if info.get("connected"):
                return True, f"Wi-Fi is connected to '{info.get('ssid')}' with {info.get('signal') or 'good'} signal."
            return True, f"Wi-Fi is currently {info.get('status', 'disconnected')}."

        elif action == "test_internet":
            ok, note = system_admin_engine.test_internet()
            return ok, note

        return False, f"unsupported action: {action}"

    def _attempt_recovery(self, step: dict) -> tuple[bool, str]:
        """Attempt automated fallback strategy when a step fails."""
        action = step["action"]
        target = step.get("target")

        if action == "browser_switch_tab":
            # If tab doesn't exist, open a new blank tab and switch to it
            try:
                browser_engine.open_url("about:blank", new_tab=True)
                return True, "opened a new tab since target tab was not found"
            except Exception:
                pass

        elif action == "open_app":
            # Try launching via standard shell start command
            try:
                import subprocess
                subprocess.Popen(f"start {target}", shell=True)
                time.sleep(1.0)
                if verifier.verify_app_running(str(target)):
                    return True, f"launched {target} via system shell fallback"
            except Exception:
                pass

        return False, "recovery failed"

    def _record_task_history(self, instruction: str, plan: list, results: list, duration_ms: int):
        try:
            conn = get_db_connection()
            status = "SUCCESS" if all(r[1] for r in results) else "PARTIAL"
            notes = "; ".join([r[2] for r in results])
            with conn:
                conn.execute(
                    "INSERT INTO task_history (instruction, plan_json, status, duration_ms, verification_note) VALUES (?, ?, ?, ?, ?)",
                    (instruction, json.dumps(plan), status, duration_ms, notes)
                )
        except Exception as e:
            print(f"[Brain TaskHistory Error] {e}")

    def _handle_conversation(self, text: str) -> str:
        t_low = text.lower().strip()
        if any(w in t_low for w in ("what is on my screen", "what's on my screen", "what is on the screen", "read my screen", "read the screen", "see on my screen")):
            res = ui_tree_engine.read_window_content("active")
            return self._synthesize_response([({"action": "read_window_content"}, True, res)], text)
        try:
            return llm_manager.synthesize(text, "User conversational query")
        except Exception:
            return self._generate_warm_greeting()

    def _synthesize_response(self, results: list[tuple[dict, bool, str]], original_instruction: str) -> str:
        """Create a clear, natural spoken response summarizing the outcome based on executed steps."""
        if not results:
            return "Task completed, sir."

        # For single-action tasks, provide specialized concise responses
        if len(results) == 1:
            step, ok, note = results[0]
            action = step.get("action")
            if action == "warm_greeting" and ok:
                return f"{note}"
            if action == "close_all_apps" and ok:
                return f"All application windows have been closed, sir."
            if action == "search_folders" and ok:
                return f"{note}"
            if action == "search_files" and ok:
                return f"{note}"
            if action == "browser_research" and ok:
                return f"I have analyzed {step['target']}. {note}."
            if action == "find_and_summarize_latest" and ok:
                return f"Here is the report, sir. {note}."
            if action == "open_project_in_vscode" and ok:
                return f"{note.capitalize()}."
            if action in ("set_alarm", "set_timer", "cancel_alarm", "list_alarms", "open_clock_app") and ok:
                return note.strip()
            if action in ("open_file", "open_file_in_editor") and ok:
                return note.strip()
            if action == "create_folder" and ok:
                return f"{note.capitalize()}."
            if action == "create_file" and ok:
                return f"{note.capitalize()}, sir."
            if action == "find_project_files" and ok:
                return f"{note.capitalize()}."
            if action in ("get_system_telemetry", "get_battery_status") and ok:
                clean_n = note.strip()
                if not any(clean_n.lower().endswith(p) for p in (", sir.", ". sir.", " sir")):
                    return f"{clean_n}, sir."
                return clean_n
            if action in ("list_active_windows", "get_running_tasks", "minimize_app", "maximize_app", "switch_app", "scroll_down", "scroll_up", "scroll") and ok:
                return f"{note.capitalize()}, sir."
            if action in ("read_window_content", "read_screen", "read_screen_content") and ok:
                clean_n = note.strip()
                if len(clean_n) > 400:
                    lines = [l.strip(" •-") for l in clean_n.splitlines() if l.strip() and not l.startswith("Visible content on")]
                    summary = "; ".join(lines[:5])
                    return f"On screen: {summary}, sir."
                return f"{clean_n}, sir."
            if action in ("get_window_ui_tree", "get_ui_tree", "inspect_window_tree") and ok:
                return f"I have mapped the window interface tree, sir. Found {len(note.splitlines())} controls."
            if action in ("click_ui_element", "click_element") and ok:
                return f"{note.capitalize()}, sir."
            if action in ("type_into_ui_element", "type_into_element") and ok:
                return f"{note.capitalize()}, sir."
            if action == "system_setting_toggle":
                return f"{note.strip()}"
            if action in ("get_battery_status", "check_battery", "battery_status") and ok:
                return f"{note.strip()}, sir."
            if action in ("get_storage_analysis", "check_storage", "storage_status", "disk_space") and ok:
                return f"{note.strip()}, sir."
            if action in ("empty_recycle_bin", "clean_recycle_bin", "clean_temp_files", "set_brightness", "switch_projection", "set_wallpaper") and ok:
                return f"{note.strip()}"
            if action in ("get_system_overview", "get_system_specs", "system_specs", "system_uptime") and ok:
                return f"{note.strip()}, sir."
            if action in ("open_settings_page", "open_settings", "windows_settings") and ok:
                return f"{note.strip()}"
            if action in ("system_admin_command", "powershell_dynamic", "powershell_synthesize"):
                clean_n = note.strip()
                if not ok:
                    return f"Command note: {clean_n}"
                if len(clean_n) > 300:
                    lines = [l.strip() for l in clean_n.splitlines() if l.strip()]
                    summary = "; ".join(lines[:4])
                    return f"{summary}, sir."
                if not any(clean_n.lower().endswith(p) for p in (", sir.", ". sir.", " sir")):
                    return f"{clean_n}, sir." if clean_n else "Command executed successfully, sir."
                return f"{clean_n}" if clean_n else "Command executed successfully, sir."
            if action in ("browser_read_page", "browser_follow_link", "browser_get_links", "browser_navigate", "browser_roam", "download_file", "download_page_media", "browser_save_page") and ok:
                clean_n = note.strip()
                if not any(clean_n.lower().endswith(p) for p in (", sir.", ". sir.", " sir")):
                    return f"{clean_n}, sir."
                return clean_n
            if action == "get_weather" and ok:
                return f"{note}"
            if action in ("list_files_in_folder", "open_folder") and ok:
                clean_n = note.strip()
                if not any(clean_n.lower().endswith(p) for p in (", sir.", ". sir.", " sir")):
                    return f"{clean_n}, sir."
                return clean_n
            # ── OOP File Navigation Responses ─────────────────────────────────
            if action == "list_directory" and ok:
                return note.strip()
            if action == "get_recent_files" and ok:
                return note.strip()
            if action == "get_file_tree" and ok:
                return note.strip()
            if action == "get_file_metadata" and ok:
                return note.strip()
            if action in ("copy_file", "move_file", "rename_file", "delete_file") and ok:
                return note.strip()
            if action in ("copy_file", "move_file", "rename_file", "delete_file") and not ok:
                return f"I could not complete that file operation, sir. {note}"
            if action == "self_solve_task":
                if ok:
                    clean_note = note.strip()
                    if "Result:\n" in clean_note:
                        clean_note = clean_note.split("Result:\n")[-1].strip()
                    # If script didn't print content for a screen-reading task, read it live
                    if not clean_note or clean_note.startswith("Script '"):
                        if any(w in original_instruction.lower() for w in ("screen", "scree", "window", "read", "display")):
                            try:
                                from jarvis.engines.ui_tree_engine import ui_tree_engine
                                live_content = ui_tree_engine.read_window_content("active")
                                if live_content and not live_content.startswith("No active window"):
                                    return self._synthesize_response([({"action": "read_window_content"}, True, live_content)], original_instruction)
                            except Exception:
                                pass
                    if not clean_note:
                        clean_note = "Task completed successfully"
                    if not any(clean_note.lower().endswith(p) for p in (", sir.", ". sir.", " sir")):
                        return f"{clean_note}, sir."
                    return clean_note
                else:
                    return "I encountered an issue executing that task, sir."

        all_ok = all(r[1] for r in results)
        descriptions = [r[2] for r in results if r[1]]
        failed = [r[2] for r in results if not r[1]]

        if all_ok:
            if len(descriptions) == 1:
                return f"{descriptions[0].capitalize()}, sir."
            return f"Completed requested actions, sir: {', and '.join(descriptions)}."
        else:
            return f"Partially completed: {', '.join(descriptions)}. Note: {', '.join(failed)}."

    def _respond(self, reply: str):
        self.record_interaction("jarvis", reply)
        voice_output.speak(reply)

brain = Brain()
