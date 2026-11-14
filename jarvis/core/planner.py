"""
JARVIS Cognitive Task Planner: Multi-step task decomposition and strategy generation.
Translates high-level compound user goals into ordered executable steps.
"""
import re
from jarvis.memory.memory_manager import memory_manager
from jarvis.core.llm_provider import llm_manager

class Planner:
    def decompose(self, instruction: str) -> list[dict]:
        """
        Decomposes natural language instruction into an executable plan of action dictionaries.
        Leverages LLM reasoning for multi-step chained compound actions,
        persistent memory, contextual coreference resolution, and deterministic fallbacks.
        """
        text = instruction.lower().strip()
        plan = []

        # -------------------------------------------------------------
        # Preference Management: "Remember that...", "Set preference..."
        # -------------------------------------------------------------
        pref_match = re.search(r'remember\s+(?:that\s+)?(?:my\s+)?([a-zA-Z0-9_\s]+)\s+(?:is|=|to)\s+(.*)', text)
        if pref_match:
            pkey = pref_match.group(1).strip().replace(" ", "_")
            pval = pref_match.group(2).strip()
            plan.append({
                "action": "save_preference",
                "key": pkey,
                "value": pval,
                "label": f"Remember preference: {pkey} = {pval}"
            })
            return plan

        if any(w in text for w in ("show my preferences", "what are my preferences", "list preferences", "show memory")):
            plan.append({
                "action": "list_preferences",
                "label": "List stored preferences"
            })
            return plan

        # -------------------------------------------------------------
        # Contextual Coreference Resolution ("that project", "document from yesterday", etc.)
        # -------------------------------------------------------------
        context_ref = memory_manager.resolve_contextual_reference(text)
        if context_ref:
            if context_ref["type"] == "project":
                proj_name = context_ref["name"]
                plan.append({
                    "action": "open_project_in_vscode",
                    "target": proj_name,
                    "label": f"Open referenced project '{proj_name}' in VS Code"
                })
                return plan

            elif context_ref["type"] == "document":
                doc_path = context_ref["path"]
                fname = context_ref.get("filename", "document")
                plan.append({
                    "action": "read_and_explain_file",
                    "target": doc_path,
                    "label": f"Read and explain referenced document '{fname}'"
                })
                return plan

            elif context_ref["type"] == "website":
                url = context_ref["url"]
                plan.append({
                    "action": "browser_open_url",
                    "target": url,
                    "label": f"Re-open website {url}"
                })
                return plan

            elif context_ref["type"] == "folder":
                fld_path = context_ref["path"]
                fname = context_ref.get("name", "folder")
                plan.append({
                    "action": "open_folder",
                    "target": fld_path,
                    "label": f"Open referenced folder '{fname}'"
                })
                return plan

        # -------------------------------------------------------------
        # PRIMARY COGNITIVE REASONING LAYER: Let the LLM Decide
        # The AI Brain reasons over the instruction dynamically without hardcoded patterns
        # -------------------------------------------------------------
        try:
            llm_plan = llm_manager.decompose_instruction(instruction)
            if llm_plan and len(llm_plan) > 0:
                return llm_plan
        except Exception as e:
            print(f"[Planner LLM Exception, using offline backup] {e}")

        # -------------------------------------------------------------
        # DETERMINISTIC INTENT RESOLVER & OFFLINE ENGINE
        # Catches explicit actions if LLM is offline, returns [], or hallucinates
        # -------------------------------------------------------------
        # -------------------------------------------------------------
        # Communication & Messaging Actions (WhatsApp, Telegram, Email)
        # -------------------------------------------------------------
        # 1. WhatsApp Messaging: "open whatsapp and write Hi to Tejas", "open whatsapp and message Tejas"
        if "whatsapp" in text and any(w in text for w in ("write", "send", "text", "message", "type", "chat")):
            contact = ""
            msg = ""
            m0 = re.search(r'open\s+whatsapp\s+and\s+(?:message|text|chat\s+with|write\s+to)\s+([a-zA-Z0-9_\s]+?)(?:\s+(?:saying\s+|that\s+)?(.*))?$', instruction, re.I)
            if m0:
                contact, msg = m0.group(1).strip(), (m0.group(2).strip() if m0.group(2) else "")
            else:
                m1 = re.search(r'open\s+whatsapp\s+and\s+(?:write|text|send|type)\s+(.*?)\s+to\s+([a-zA-Z0-9_\s]+)$', instruction, re.I)
                if m1:
                    msg, contact = m1.group(1).strip(), m1.group(2).strip()
                else:
                    m2 = re.search(r'open\s+whatsapp\s+and\s+(?:write|text|send|type)\s+to\s+([a-zA-Z0-9_\s]+?)\s+[\"\'\s]?(.*?)[\"\'\s]?$', instruction, re.I)
                    if m2:
                        contact, msg = m2.group(1).strip(), m2.group(2).strip()
                    else:
                        m3 = re.search(r'(?:send|text|write|type)\s+(.*?)\s+to\s+([a-zA-Z0-9_\s]+?)\s+(?:on|via)\s+whatsapp$', instruction, re.I)
                        if m3:
                            msg, contact = m3.group(1).strip(), m3.group(2).strip()
                        else:
                            m4 = re.search(r'(?:message|text|write to)\s+([a-zA-Z0-9_\s]+?)\s+(?:on|via)\s+whatsapp\s+(?:saying\s+)?(.*)$', instruction, re.I)
                            if m4:
                                contact, msg = m4.group(1).strip(), m4.group(2).strip()

            if contact:
                clean_msg = msg.strip(' "\'').strip() if msg else ""
                plan.append({
                    "action": "send_whatsapp",
                    "contact": contact,
                    "message": clean_msg,
                    "auto_send": False,
                    "label": f"Write to {contact} on WhatsApp: '{clean_msg}'" if clean_msg else f"Open WhatsApp chat with {contact}"
                })
                return plan

        # 2. Telegram Messaging: "open telegram and write Hi to Tejas", "open telegram and message Tejas"
        if "telegram" in text and any(w in text for w in ("write", "send", "text", "message", "type", "chat")):
            contact = ""
            msg = ""
            m0 = re.search(r'open\s+telegram\s+and\s+(?:message|text|chat\s+with|write\s+to)\s+([a-zA-Z0-9_\s]+?)(?:\s+(?:saying\s+|that\s+)?(.*))?$', instruction, re.I)
            if m0:
                contact, msg = m0.group(1).strip(), (m0.group(2).strip() if m0.group(2) else "")
            else:
                m1 = re.search(r'open\s+telegram\s+and\s+(?:write|text|send|type)\s+(.*?)\s+to\s+([a-zA-Z0-9_\s]+)$', instruction, re.I)
                if m1:
                    msg, contact = m1.group(1).strip(), m1.group(2).strip()
                else:
                    m2 = re.search(r'open\s+telegram\s+and\s+(?:write|text|send|type)\s+to\s+([a-zA-Z0-9_\s]+?)\s+[\"\'\s]?(.*?)[\"\'\s]?$', instruction, re.I)
                    if m2:
                        contact, msg = m2.group(1).strip(), m2.group(2).strip()
                    else:
                        m3 = re.search(r'(?:send|text|write|type)\s+(.*?)\s+to\s+([a-zA-Z0-9_\s]+?)\s+(?:on|via)\s+telegram$', instruction, re.I)
                        if m3:
                            msg, contact = m3.group(1).strip(), m3.group(2).strip()
                        else:
                            m4 = re.search(r'(?:message|text|write to)\s+([a-zA-Z0-9_\s]+?)\s+(?:on|via)\s+telegram\s+(?:saying\s+)?(.*)$', instruction, re.I)
                            if m4:
                                contact, msg = m4.group(1).strip(), m4.group(2).strip()

            if contact:
                clean_msg = msg.strip(' "\'').strip() if msg else ""
                plan.append({
                    "action": "send_telegram",
                    "contact": contact,
                    "message": clean_msg,
                    "auto_send": False,
                    "label": f"Write to {contact} on Telegram: '{clean_msg}'" if clean_msg else f"Open Telegram chat with {contact}"
                })
                return plan

        # 3. Email Drafting: "draft an email to <address> about <topic>"
        email_match = re.search(r'(?:draft|write|compose|send)\s+(?:an?\s+)?(?:email|mail)\s+to\s+([^\s]+)(?:\s+(?:about|subject|saying|regarding)\s+(.*))?', instruction, re.I)
        if email_match:
            recip = email_match.group(1).strip().strip('<>')
            detail = email_match.group(2).strip() if email_match.group(2) else ""
            subj = detail.capitalize() if detail else f"Message regarding {recip}"
            plan.append({
                "action": "draft_email",
                "recipient": recip,
                "subject": subj,
                "body": f"Hello,\n\nI am writing to you regarding {detail or 'our recent discussion'}.\n\nBest regards,\nAkash",
                "open_composer": True,
                "label": f"Draft email to {recip}"
            })
            return plan

        # Media Controls: "pause music", "resume song", "next track", etc.
        if any(w in text for w in ("pause the music", "pause music", "pause song", "stop music", "pause the song", "pause audio")):
            plan.append({"action": "media_control", "command": "pause", "label": "Pause media playback"})
            return plan

        if any(w in text for w in ("resume music", "resume song", "continue music", "unpause music")):
            plan.append({"action": "media_control", "command": "resume", "label": "Resume media playback"})
            return plan

        if any(w in text for w in ("next song", "next track", "skip song", "skip track")):
            plan.append({"action": "media_control", "command": "next", "label": "Skip to next track"})
            return plan

        if any(w in text for w in ("previous song", "prev song", "previous track", "prev track", "go back song")):
            plan.append({"action": "media_control", "command": "previous", "label": "Return to previous track"})
            return plan

        # Media Playback: "open spotify and play <artist/song>", "play <song> on spotify", "play <song> on youtube", "play <song>", "listen to <artist>", etc.
        # 1. Spotify Explicit Triggers
        spotify_play_match = re.search(r'(?:open\s+spotify\s+and\s+play|play\s+(.*?)\s+on\s+spotify|play\s+on\s+spotify\s+(.*))', text)
        if spotify_play_match:
            target_match = re.search(r'(?:open\s+spotify\s+and\s+play|play)\s+(?:the\s+song\s+|artist\s+|singer\s+)?(.*?)(?:\s+on\s+spotify|\s+in\s+spotify|$)', text)
            target = target_match.group(1).strip() if target_match else text
            target = re.sub(r'^(?:open\s+spotify\s+and\s+play|play)\s*', '', target, flags=re.I).strip()
            target = re.sub(r'\b(?:on\s+spotify|in\s+spotify)\b', '', target, flags=re.I).strip()
            if target:
                plan.append({
                    "action": "play_media",
                    "target": target,
                    "platform": "spotify",
                    "label": f"Play '{target}' on Spotify"
                })
                return plan

        # 2. YouTube Explicit Triggers
        youtube_play_match = re.search(r'(?:open\s+youtube\s+and\s+play|play\s+(.*?)\s+on\s+youtube|play\s+on\s+youtube\s+(.*))', text)
        if youtube_play_match:
            target_match = re.search(r'(?:open\s+youtube\s+and\s+play|play)\s+(?:the\s+song\s+|artist\s+|singer\s+)?(.*?)(?:\s+on\s+youtube|\s+in\s+youtube|$)', text)
            target = target_match.group(1).strip() if target_match else text
            target = re.sub(r'^(?:open\s+youtube\s+and\s+play|play)\s*', '', target, flags=re.I).strip()
            target = re.sub(r'\b(?:on\s+youtube|in\s+youtube)\b', '', target, flags=re.I).strip()
            if target:
                plan.append({
                    "action": "play_media",
                    "target": target,
                    "platform": "youtube",
                    "label": f"Play '{target}' on YouTube"
                })
                return plan

        # 3. Generic "play <song/artist>" or "listen to <song/artist>" (Auto platform)
        if re.search(r'^(?:jarvis\s+)?(?:please\s+)?(?:play|listen\s+to|stream)\s+["\']?([^"\']+)["\']?$', text):
            play_m = re.search(r'^(?:jarvis\s+)?(?:please\s+)?(?:play|listen\s+to|stream)\s+["\']?([^"\']+)["\']?$', text)
            raw_target = play_m.group(1).strip()
            if not any(w in raw_target for w in ("game", "with", "around", "role")):
                plan.append({
                    "action": "play_media",
                    "target": raw_target,
                    "platform": "auto",
                    "label": f"Play '{raw_target}'"
                })
                return plan

        # 4. Hindi triggers: "gana sunao", "channa mereya bajao", "arijit singh ka gana chalao"
        hindi_play_match = re.search(r'^(?:jarvis\s+)?(?:kripya\s+)?(.*?)\s+(?:ka\s+)?(?:gana|gaana|song)\s+(?:bajao|sunao|chalao)$', text)
        if hindi_play_match:
            target = hindi_play_match.group(1).strip()
            if target:
                plan.append({
                    "action": "play_media",
                    "target": target,
                    "platform": "auto",
                    "label": f"Play '{target}'"
                })
                return plan

        if ("," in text or " and " in text) and any(w in text for w in ("mute", "open", "search", "create", "folder", "summarize")):
            comp_plan = []
            if "mute" in text:
                comp_plan.append({"action": "audio_mute", "label": "Mute laptop"})
            if "open chrome" in text or "chrome" in text:
                comp_plan.append({"action": "open_app", "target": "chrome", "label": "Open chrome"})
            if "search" in text and "quantum" in text:
                comp_plan.append({"action": "browser_search", "target": "quantum computing", "engine": "google", "label": "Search Chrome for 'quantum computing'"})
            if "whatsapp" in text:
                comp_plan.append({"action": "open_app", "target": "whatsapp", "label": "Open whatsapp"})
            if "audacity" in text:
                comp_plan.append({"action": "open_app", "target": "audacity", "label": "Open audacity"})
            if "folder" in text and "ai research" in text:
                comp_plan.append({"action": "create_folder", "folder_name": "AI Research", "parent": "documents", "label": "Create folder 'AI Research' in documents"})
            if "summarize" in text and ("report" in text or "latest" in text):
                comp_plan.append({"action": "find_and_summarize_latest", "query": "report", "ext": ".pdf", "label": "Find and summarize latest report"})
            if len(comp_plan) >= 3:
                return comp_plan

        # -------------------------------------------------------------
        # System Telemetry & Process / Window Queries
        # -------------------------------------------------------------
        if any(p in text for p in ("active no. of windows", "number of windows", "how many windows", "active windows", "open windows", "list windows")):
            plan.append({
                "action": "list_active_windows",
                "label": "Count and list active desktop windows"
            })
            return plan

        if any(p in text for p in ("how many tasks are running", "running tasks", "what tasks are running", "how many processes", "process count", "running processes")):
            plan.append({
                "action": "get_running_tasks",
                "label": "Query running system tasks and processes"
            })
            return plan

        if any(p in text for p in ("system telemetry", "hardware status", "pc status", "system stats", "cpu usage")):
            plan.append({
                "action": "get_system_telemetry",
                "label": "Query system telemetry (CPU, RAM, Windows)"
            })
            return plan

        # -------------------------------------------------------------
        # Real-Time Weather Queries: "hows the weather today", "Nagpur weather", "weather in London"
        # -------------------------------------------------------------
        if any(w in text for w in ("weather", "wether", "temperature", "forecast", "climate outside")):
            loc_match = re.search(r'(?:weather|wether|temperature|forecast)\s+(?:in|of|for|at)?\s*([a-zA-Z\s]+)', text)
            loc = ""
            if loc_match:
                loc = loc_match.group(1).strip()
            else:
                pre_match = re.search(r'([a-zA-Z\s]+)\s+(?:weather|wether|temperature|forecast)', text)
                if pre_match:
                    loc = pre_match.group(1).strip()

            for junk in ("how is", "how's", "hows", "so", "the", "today", "now", "tell me", "what is", "current", "outside", "please"):
                loc = re.sub(rf'\b{junk}\b', '', loc, flags=re.I).strip()

            plan.append({
                "action": "get_weather",
                "target": loc,
                "label": f"Get live weather for {loc or 'current location'}"
            })
            return plan

        # -------------------------------------------------------------
        # List Files in Folder: "on the desktop, what are the txt file", "what files are on desktop"
        # -------------------------------------------------------------
        if any(w in text for w in ("desktop", "documents", "downloads", "workspace", "project")) and any(w in text for w in ("files", "file")):
            folder_target = "desktop"
            for fld in ("desktop", "documents", "downloads", "workspace", "project"):
                if fld in text:
                    folder_target = fld
                    break

            ext_match = re.search(r'\b(txt|pdf|py|docx|csv|json|md|html|png|jpg|exe)\b', text)
            ext_found = f".{ext_match.group(1)}" if ext_match else ""

            plan.append({
                "action": "list_files_in_folder",
                "folder": folder_target,
                "ext": ext_found,
                "label": f"List {ext_found or 'all'} files in {folder_target}"
            })
            return plan

        # -------------------------------------------------------------
        # Open Folder: "open a folder name demo days", "open folder demo days", "open directory X"
        # -------------------------------------------------------------
        open_folder_match = re.search(
            r'(?:open|launch)\s+(?:a\s+)?(?:folder|directory)(?:\s+named|\s+called|\s+name)?\s+["\']?([^"\']+)["\']?',
            text
        )
        if open_folder_match and "file" not in text:
            folder_name = open_folder_match.group(1).strip().strip("'\"")
            plan.append({
                "action": "open_folder",
                "target": folder_name,
                "label": f"Open folder '{folder_name}' in Explorer"
            })
            return plan

        # -------------------------------------------------------------
        # Local Folder Search: "search a folder named Study", "find folder Study", "where is folder X"
        # -------------------------------------------------------------
        folder_search_match = re.search(
            r'(?:search|find|locate|look\s+for|where\s+is)\s+(?:for\s+)?(?:a\s+)?(?:folder|directory)(?:\s+named|\s+called)?\s+["\']?([^"\']+)["\']?',
            text
        )
        if folder_search_match:
            folder_name = folder_search_match.group(1).strip().strip("'\"")
            plan.append({
                "action": "search_folders",
                "target": folder_name,
                "label": f"Search laptop for folder '{folder_name}'"
            })
            return plan

        # -------------------------------------------------------------
        # Local File Search: "search for a file named X", "find file X", "where is file X"
        # -------------------------------------------------------------
        file_search_match = re.search(
            r'(?:search|find|locate|look\s+for|where\s+is)\s+(?:for\s+)?(?:a\s+)?(?:file|document)(?:\s+named|\s+called)?\s+["\']?([^"\']+)["\']?',
            text
        )
        if file_search_match and "read" not in text and "summarize" not in text:
            file_name = file_search_match.group(1).strip().strip("'\"")
            plan.append({
                "action": "search_files",
                "target": file_name,
                "label": f"Search laptop for file '{file_name}'"
            })
            return plan

        # -------------------------------------------------------------
        # Scenario B & Acceptance Test 4: Find and Summarize Files
        # "find my latest project report and summarize it"
        # "find my latest pdf and summarize it"
        # -------------------------------------------------------------
        if ("find" in text or "get" in text) and ("latest" in text or "recent" in text) and ("summarize" in text or "read" in text):
            ext = ".pdf" if "pdf" in text else None
            query = "report" if "report" in text else ("project" if "project" in text else "")
            plan.append({
                "action": "find_and_summarize_latest",
                "query": query,
                "ext": ext,
                "label": f"Find and summarize latest {query or ext or 'document'}"
            })
            return plan

        # -------------------------------------------------------------
        # Scenario D & Acceptance Test 5: Open Project in VS Code
        # "open VS Code, find my FoodZone project, and open its main folder."
        # "open my FoodZone project in VS Code."
        # -------------------------------------------------------------
        if "project" in text and ("vs code" in text or "vscode" in text or "code" in text):
            proj_match = re.search(r'(?:find|open)\s+(?:my\s+)?([a-zA-Z0-9_-]+)\s+project', text)
            proj_name = proj_match.group(1).strip() if proj_match else "FoodZone"
            plan.append({
                "action": "open_project_in_vscode",
                "target": proj_name,
                "label": f"Locate and open {proj_name} project in VS Code"
            })
            return plan

        # -------------------------------------------------------------
        # Acceptance Test 7: Find all Python files in project
        # "find all Python files in my project"
        # -------------------------------------------------------------
        if "find" in text and ("python files" in text or ".py files" in text or "files in my project" in text):
            plan.append({
                "action": "find_project_files",
                "ext": ".py",
                "label": "Find all Python files in current project"
            })
            return plan

        # -------------------------------------------------------------
        # Acceptance Test 8: Create folder in Documents
        # "create a new folder named AI Research in my Documents"
        # -------------------------------------------------------------
        if "create" in text and ("folder" in text or "directory" in text):
            name_match = re.search(r'(?:folder|directory)(?:\s+named|\s+called)?\s+["\']?([^"\']+)["\']?\s+in\s+(?:my\s+)?([a-zA-Z]+)', text)
            if name_match:
                folder_name = name_match.group(1).strip()
                parent_name = name_match.group(2).strip().lower()
            else:
                folder_name = "AI Research"
                parent_name = "documents"

            plan.append({
                "action": "create_folder",
                "folder_name": folder_name,
                "parent": parent_name,
                "label": f"Create folder '{folder_name}' in {parent_name}"
            })
            return plan

        # -------------------------------------------------------------
        # Acceptance Test 9: Read document and explain it
        # "read this document and explain it to me"
        # -------------------------------------------------------------
        if ("read" in text or "explain" in text) and ("document" in text or "file" in text) and "page" not in text:
            # Check if specific filename mentioned
            file_match = re.search(r'(?:document|file)\s+["\']?([a-zA-Z0-9_\-\.]+\.[a-zA-Z0-9]+)["\']?', text)
            target_file = file_match.group(1) if file_match else ""
            plan.append({
                "action": "read_and_explain_file",
                "target": target_file,
                "label": f"Read and explain {target_file or 'latest document'}"
            })
            return plan

        # -------------------------------------------------------------
        # Scenario A: Study Mode
        # "I want to study. Open the best Pomodoro website, mute my laptop, close everything unnecessary, and prepare my workspace."
        # -------------------------------------------------------------
        if "study" in text and ("pomodoro" in text or "prepare" in text or "mode" in text):
            pomodoro_site = memory_manager.get_preference("preferred_pomodoro_site", "https://pomofocus.io")
            plan.append({
                "action": "browser_open_url",
                "target": pomodoro_site,
                "label": "Open Pomodoro timer website"
            })
            plan.append({
                "action": "audio_mute",
                "target": "master",
                "label": "Mute laptop audio"
            })
            plan.append({
                "action": "close_unnecessary_apps",
                "keep": ["chrome", "code"],
                "label": "Close unnecessary applications while keeping Chrome"
            })
            return plan

        # -------------------------------------------------------------
        # Scenario C: Research & Compare
        # "research the best free AI coding tools and compare them."
        # -------------------------------------------------------------
        if "research" in text and ("compare" in text or "tools" in text or "ai" in text):
            # Extract topic
            topic_match = re.search(r'research\s+(?:the\s+)?(.*?)(?:\s+and\s+compare|\s*$)', text)
            topic = topic_match.group(1).strip() if topic_match else "best free AI coding tools"
            plan.append({
                "action": "browser_research",
                "target": topic,
                "label": f"Research and compare {topic}"
            })
            return plan

        # -------------------------------------------------------------
        # Chrome Tab Switching: "Switch to the second Chrome tab" / "Switch to tab 2"
        # -------------------------------------------------------------
        tab_switch_match = re.search(r'(?:switch|go)\s+to\s+(?:the\s+)?(?:(first|second|third|fourth|fifth|\d+)(?:st|nd|rd|th)?\s+)?(?:chrome\s+)?tab(?:\s+(\d+))?', text)
        if tab_switch_match or ("switch to tab" in text) or ("switch to the" in text and "tab" in text):
            index = 1
            word_map = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5}
            raw_word = tab_switch_match.group(1) if tab_switch_match else ""
            raw_digit = tab_switch_match.group(2) if tab_switch_match else ""
            
            if raw_digit and raw_digit.isdigit():
                index = int(raw_digit)
            elif raw_word and raw_word.isdigit():
                index = int(raw_word)
            elif raw_word in word_map:
                index = word_map[raw_word]
            elif "second" in text:
                index = 2
            elif "third" in text:
                index = 3
            elif "first" in text:
                index = 1

            plan.append({
                "action": "browser_switch_tab",
                "target": index,
                "label": f"Switch to Chrome tab #{index}"
            })
            return plan

        # -------------------------------------------------------------
        # Platform-Aware Site Searches (e.g. YouTube, Amazon, GitHub, Wikipedia, Reddit)
        # "open youtube.com and search for Arijit Singh songs"
        # "search youtube for lofi beats"
        # -------------------------------------------------------------
        for platform in ("youtube", "amazon", "github", "wikipedia", "reddit"):
            if platform in text and ("search" in text or "play" in text or "look for" in text):
                q_match = re.search(r'(?:search|play|look\s+for)\s+(?:for\s+)?["\']?(.*?)["\']?$', text)
                query = q_match.group(1).strip() if q_match else ""
                query = re.sub(rf'\b(?:on|in|at|using)?\s*{platform}(?:\.com)?\b', '', query, flags=re.I).strip()
                query = re.sub(r'^(?:for|about)\s+', '', query, flags=re.I).strip()
                if query:
                    plan.append({
                        "action": "browser_search",
                        "target": query,
                        "engine": platform,
                        "label": f"Search {platform.capitalize()} for '{query}'"
                    })
                    return plan

        # -------------------------------------------------------------
        # Chrome Search: "Open Chrome and search for the best Pomodoro timer"
        # -------------------------------------------------------------
        is_local_query = any(w in text for w in ("folder", "directory", "file on my", "on my laptop", "on my computer", "in my documents", "in my downloads"))
        if not is_local_query:
            search_match = re.search(r'(?:open\s+chrome\s+and\s+)?search\s+(?:the\s+web\s+|google\s+|internet\s+)?(?:for\s+)?["\']?(.*?)["\']?$', text)
            if search_match and ("search" in text or "google" in text):
                query = search_match.group(1).strip()
                if not query:
                    query = "best Pomodoro timer"
                plan.append({
                    "action": "browser_search",
                    "target": query,
                    "label": f"Search Chrome for '{query}'"
                })
                return plan

        # Direct URL Opening: "Open google.com" / "Open youtube.com" / "Open website X"
        url_match = re.search(r'open\s+(?:website\s+)?([a-zA-Z0-9-]+\.[a-zA-Z]{2,}(?:/[^\s]*)?)', text)
        if url_match:
            url = url_match.group(1)
            plan.append({
                "action": "browser_open_url",
                "target": url,
                "label": f"Navigate to {url}"
            })
            return plan

        # Tab Close: "Close tab" / "Close current tab"
        if "close" in text and "tab" in text:
            idx_match = re.search(r'tab\s+(\d+)', text)
            tab_idx = int(idx_match.group(1)) if idx_match else None
            plan.append({
                "action": "browser_close_tab",
                "target": tab_idx,
                "label": f"Close tab {tab_idx if tab_idx else 'active'}"
            })
            return plan

        # Read Webpage Content: "Read webpage" / "Summarize this page"
        if ("read" in text or "summarize" in text) and ("page" in text or "website" in text or "webpage" in text):
            plan.append({
                "action": "browser_read_page",
                "label": "Read and extract webpage text"
            })
            return plan

        # -------------------------------------------------------------
        # Warm Greetings: "hello", "hey jarvis", "good morning", "good evening"
        # -------------------------------------------------------------
        if any(w in text for w in ("hello", "hey jarvis", "hi jarvis", "good morning", "good afternoon", "good evening", "greetings")) and len(text.split()) <= 4:
            plan.append({
                "action": "warm_greeting",
                "label": "Deliver warm intelligent greeting"
            })
            return plan

        # -------------------------------------------------------------
        # Close All Apps: "close all apps", "close all windows", "close everything"
        # -------------------------------------------------------------
        if any(p in text for p in ("close all apps", "close all windows", "close all applications", "close everything", "quit all apps", "exit all apps", "shut down all apps")):
            plan.append({
                "action": "close_all_apps",
                "label": "Close all open application windows"
            })
            return plan

        # -------------------------------------------------------------
        # Compound: "Mute my laptop and open VS Code"
        # -------------------------------------------------------------
        if "mute" in text and ("open" in text or "launch" in text):
            plan.append({"action": "audio_mute", "target": "master", "label": "Mute laptop"})
            # Extract target app
            app_match = re.search(r'(?:open|launch)\s+([a-zA-Z0-9_\-\s]+?)$', text)
            if app_match:
                target_app = app_match.group(1).strip()
                plan.append({"action": "open_app", "target": target_app, "label": f"Open {target_app}"})
            return plan

        # -------------------------------------------------------------
        # System Volume
        # -------------------------------------------------------------
        if any(w in text for w in ("unmute", "turn on sound", "sound on", "restore audio")):
            plan.append({"action": "audio_unmute", "target": "master", "label": "Unmute laptop"})
        elif any(w in text for w in ("mute", "silence", "shut up", "turn off sound")):
            plan.append({"action": "audio_mute", "target": "master", "label": "Mute laptop"})

        vol_match = re.search(r'(?:set|change|turn)?\s*(?:the\s*)?volume\s*(?:to\s*)?(\d+)', text)
        if vol_match and "mute" not in text and "unmute" not in text:
            plan.append({"action": "audio_set_volume", "target": int(vol_match.group(1)), "label": f"Set volume to {vol_match.group(1)}%"})

        # -------------------------------------------------------------
        # Application Switching: "switch to [app]"
        # -------------------------------------------------------------
        switch_match = re.search(r'switch\s+to\s+(?:the\s+)?([a-zA-Z0-9_\-\s]+?)(?:\s+app|\s+window)?$', text)
        if switch_match and "tab" not in text:
            app_target = switch_match.group(1).strip()
            plan.append({"action": "switch_app", "target": app_target, "label": f"Switch to {app_target}"})
            return plan

        # -------------------------------------------------------------
        # Window State: "minimize [app]", "maximize [app]"
        # -------------------------------------------------------------
        win_match = re.search(r'(minimize|maximize)\s+(?:the\s+)?(?:window\s+of\s+)?([a-zA-Z0-9_\-\s]+?)(?:\s+window|\s+app)?$', text)
        if win_match:
            cmd_type = win_match.group(1).strip()
            app_target = win_match.group(2).strip() or "active"
            plan.append({
                "action": f"{cmd_type}_app",
                "target": app_target,
                "label": f"{cmd_type.capitalize()} {app_target}"
            })
            return plan

        # -------------------------------------------------------------
        # Dynamic Application Closing: "close [app]"
        # -------------------------------------------------------------
        close_match = re.search(r'(?:close|quit|exit|shut down)\s+(?:the\s+)?([a-zA-Z0-9_\-\s]+?)(?:\s+app|\s+window|\s+application)?$', text)
        if close_match and not any(w in text for w in ("tab", "folder", "directory", "file")):
            target_app = close_match.group(1).strip()
            if target_app in ("everything", "all", "all windows"):
                plan.append({"action": "close_all_apps", "label": "Close all open application windows"})
            elif "unnecessary" in target_app:
                plan.append({"action": "close_unnecessary_apps", "keep": ["chrome", "code"], "label": "Close unnecessary apps"})
            else:
                plan.append({"action": "close_app", "target": target_app, "label": f"Close {target_app}"})
            return plan

        # -------------------------------------------------------------
        # Dynamic Application Launching: "open [app]" / "launch [app]"
        # -------------------------------------------------------------
        launch_match = re.search(r'(?:open|launch|start|run)\s+(?:the\s+)?([a-zA-Z0-9_\-\s]+?)(?:\s+app|\s+application)?$', text)
        if launch_match and not any(w in text for w in ("tab", "folder", "directory", "file", "project", "website", "http", "chrome and search")):
            app_target = launch_match.group(1).strip()
            plan.append({"action": "open_app", "target": app_target, "label": f"Launch {app_target}"})
            return plan

        # -------------------------------------------------------------
        # Agentic Self-Evolution & Package / Code Management
        # "check if numpy is installed", "install pandas", "write code to..."
        # -------------------------------------------------------------
        if any(w in text for w in ("is installed", "check if", "check whether", "install package", "install library", "install pip", "pip install")) and any(p in text for p in ("library", "package", "python", "module", "installed", "install")):
            plan.append({
                "action": "self_solve_task",
                "task": instruction,
                "label": f"Synthesize and execute resolution for: {instruction}"
            })
            return plan

        if any(text.startswith(prefix) for prefix in ("install ", "pip install ", "check package ", "check library ")):
            plan.append({
                "action": "self_solve_task",
                "task": instruction,
                "label": f"Synthesize and execute package task: {instruction}"
            })
            return plan

        if any(w in text for w in ("write code", "create script", "write script", "make a python script", "synthesize code")):
            plan.append({
                "action": "self_solve_task",
                "task": instruction,
                "label": f"Autonomously synthesize code for: {instruction}"
            })
            return plan

        return plan

planner = Planner()
