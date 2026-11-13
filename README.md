# J.A.R.V.I.S. — Intelligent Desktop AI Agent

An intelligent, voice-controlled personal desktop AI assistant inspired by JARVIS from Iron Man. Built specifically for Windows 11 with native system control, multi-application workflow orchestration, Chrome browser automation, file intelligence, and long-term memory.

---

## Architecture Overview

```
jarvis/
├── config/
│   ├── settings.py           # Core settings, audio thresholds, executable paths
│   └── security_policy.py    # 4-level permission hierarchy & sandbox enforcement
├── core/
│   ├── brain.py              # Cognitive loop: Understand -> Plan -> Execute -> Verify
│   ├── planner.py            # Natural language multi-step task decomposition
│   ├── verifier.py           # Ground-truth verification engine
│   ├── workflow_orchestrator.py # Multi-app compound workflow pipelines
│   └── llm_provider.py       # Pluggable LLM layer (Groq, Gemini, Local)
├── engines/
│   ├── audio_engine.py       # Windows Core Audio controller (pycaw)
│   ├── os_engine.py          # Native Win32 desktop & process controller (pywin32)
│   ├── browser_engine.py     # Chrome automation via Playwright CDP
│   ├── file_engine.py        # PDF, DOCX, Code reader & disk search
│   └── input_engine.py       # Keyboard & mouse automation (pynput, pyperclip)
├── memory/
│   ├── db.py                 # SQLite database schema (WAL mode)
│   ├── memory_manager.py     # Preferences, activity history, contextual references
│   └── audit_logger.py       # Real-time event streaming & tamper-evident audit trail
├── perception/
│   ├── voice_input.py        # Sounddevice stream with dynamic silence detection
│   └── voice_output.py       # SAPI speech engine with interruptible playback
└── ui/
    └── app.py                # Futuristic dark HUD (CustomTkinter)
```

---

## 4-Level Security Hierarchy

1. **Level 1 (Read)**: Inspect windows, search files, read documents, check audio volume.
2. **Level 2 (Normal Control)**: Launch applications, navigate websites, switch tabs, adjust volume.
3. **Level 3 (Modification)**: Create files and directories within authorized user folders.
4. **Level 4 (High Risk)**: Destructive actions, requiring explicit authorization.
- **Emergency Stop (Kill Switch)**: Dedicated UI button and voice command immediately halt all actuators.

---

## Real-World Scenarios & Acceptance Tests

| # | Instruction | Actions Executed & Verified |
|---|---|---|
| **1** | *"Open Chrome and search for the best Pomodoro timer."* | Launches Chrome via CDP, navigates to search, parses top results. |
| **2** | *"Mute my laptop and open VS Code."* | Mutes master volume via `IAudioEndpointVolume` and launches VS Code. |
| **3** | *"Close unnecessary applications but keep Chrome open."* | Identifies non-essential windows, closes them gracefully, preserves Chrome and IDEs. |
| **4** | *"Find my latest PDF and summarize it."* | Searches authorized folders, extracts PDF text with PyMuPDF, synthesizes summary. |
| **5** | *"Open my FoodZone project in VS Code."* | Traverses disk to locate `FoodZone` root and opens `code <path>`. |
| **6** | *"Switch to the second Chrome tab."* | Enumerates open tabs, brings tab #2 to front, verifies state. |
| **7** | *"Find all Python files in my project."* | Recursively discovers `.py` modules while filtering `.git` and `node_modules`. |
| **8** | *"Create a new folder named AI Research in my Documents."* | Validates path sandbox, creates directory, confirms via verifier. |
| **9** | *"Read this document and explain it to me."* | Locates target file, reads paragraphs, returns structured explanation. |
| **10** | *"Stop whatever you're doing."* | Interrupts speech, cancels background tasks, engages safe state. |

---

## Running JARVIS

### 1. Launch the Desktop HUD
```powershell
python main.py
```

### 2. Run the Full Test Suite (36 Tests)
```powershell
python -m pytest tests/ -v
```
