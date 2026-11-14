# R-CHER (Archer) — Autonomous Desktop AI Companion

<p align="center">
  <img src="hud.html" alt="R-CHER HUD Banner" width="100%" style="border-radius: 12px; display: none;" />
</p>

<p align="center">
  <b>R-CHER</b> (<i>Reliable Companion Handling Everyday Requests</i>) is an intelligent, voice-driven desktop AI companion built natively for Windows. It moves beyond passive web chatbots to direct operating system actuation: navigating local folders, writing and modifying files, controlling system hardware, streaming media, and autonomously evolving new capabilities through dynamic code synthesis.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Platform-Windows%2011%20%7C%2010-blue?style=flat-square" alt="Platform">
  <img src="https://img.shields.io/badge/Architecture-C%2B%2B%20%2B%20Python%20Hybrid-purple?style=flat-square" alt="Architecture">
  <img src="https://img.shields.io/badge/LLM-Groq%20%7C%20Gemini%20%7C%20Local%20GGUF-green?style=flat-square" alt="LLMs">
  <img src="https://img.shields.io/badge/UI-CustomTkinter%20Circular%20HUD-violet?style=flat-square" alt="UI">
  <img src="https://img.shields.io/badge/License-MIT-orange?style=flat-square" alt="License">
</p>

---

## Key Features & Capabilities

* 🗣️ **Continuous Neural Voice Perception**: Real-time ambient microphone listening with dynamic RMS noise calibration, powered by OpenAI Whisper and Windows SAPI5 speech synthesis.
* 🧠 **LLM-First Cognitive Planning**: Pure dynamic task decomposition using cloud LLMs (Groq `qwen3.8-27b`, Gemini) or local on-device GGUF weights (`qwen2.5-0.5b`). Zero brittle regex tollbooths.
* 📁 **Intelligent File Actuation & Semantic Editing**: Multi-turn contextual folder navigation, file creation, phonetic error recovery (e.g. resolving spoken *"HOD"* to `hud.html`), and semantic inside-content editing.
* 🎵 **Multi-Platform Media Engine**: Background music playback on YouTube and Spotify with automated query cleaning and virtual Windows hardware media keys (`play`, `pause`, `next`, `previous`).
* 💻 **Low-Level Win32 & COM Actuation**: Direct system volume manipulation via Windows Core Audio endpoint COM interfaces, window enumeration, foreground switching, and graceful application closing.
* 🧬 **Autonomous Agentic Self-Evolution**: When an unhandled or complex task is requested, R-CHER inspects the working directory, synthesizes a standalone Python solution in `extensions/`, validates AST syntax, executes it, and reports the verified result.
* 🔮 **Futuristic Dark Violet HUD**: Sleek floating circular HUD desktop interface with ambient glow, draggable window geometry, and real-time state visualization (`Understanding` $\rightarrow$ `Planning` $\rightarrow$ `Executing` $\rightarrow$ `Verifying`).

---

## System Architecture

```
Scratch se/
├── main.py                     # Entry point (Launches HUD and background perception threads)
├── start_rcher.bat             # Clean one-click desktop launcher
├── hud.html                    # Visual dashboard overlay (Dark Violet Nebula HUD theme)
├── R-CHER_Product_Pitch_Presentation.pptx # 7-slide native PowerPoint pitch deck
├── presentation.html           # Standalone interactive browser slide presentation
│
├── jarvis/                     # High-level Python Cognitive & Engine Layer
│   ├── config/
│   │   ├── settings.py         # Paths, audio calibration, protected system processes
│   │   └── security_policy.py  # 4-level permission sandbox & emergency kill-switch
│   ├── core/
│   │   ├── brain.py            # Master cognitive loop: Understand -> Plan -> Execute -> Verify
│   │   ├── planner.py          # Dynamic LLM task decomposition & offline fallback
│   │   ├── verifier.py         # Ground-truth verification engine
│   │   ├── self_evolution.py   # Agentic code synthesis & AST execution engine
│   │   └── llm_provider.py     # Pluggable LLM interface (Groq, Gemini, Local GGUF)
│   ├── engines/
│   │   ├── audio_engine.py     # Windows Core Audio endpoint COM controller (pycaw)
│   │   ├── os_engine.py        # Win32 window management & process controller
│   │   ├── file_engine.py      # Fuzzy file discovery, creation, and semantic content editing
│   │   ├── media_engine.py     # Multi-platform YouTube/Spotify playback & media keys
│   │   ├── comm_engine.py      # WhatsApp, Telegram, and Email automation
│   │   ├── browser_engine.py   # Web search and automated browser extraction
│   │   └── input_engine.py     # Virtual keyboard & mouse actuation
│   ├── memory/
│   │   ├── db.py               # SQLite WAL-mode persistence schema
│   │   ├── memory_manager.py   # Multi-turn context, active folder tracking, user preferences
│   │   └── audit_logger.py     # Tamper-evident execution audit logging
│   ├── perception/
│   │   ├── voice_input.py      # PyAudio streaming with dynamic silence detection & Whisper STT
│   │   └── voice_output.py     # Non-blocking SAPI5 speech synthesis
│   └── ui/
│       └── app.py              # Floating circular CustomTkinter HUD interface
│
├── src_cpp/                    # High-Performance Native C++ Subsystem
│   ├── bin/
│   │   ├── jarvis_core.exe     # Standalone native C++ binary
│   │   └── jarvis_core.dll     # C-ABI export library for ultra-low latency routines
│   ├── include/                # Header interfaces (Brain.hpp, OsEngine.hpp, AudioEngine.hpp)
│   ├── src/                    # C++ implementations compiled via MinGW GCC
│   └── build.bat               # Native C++ compilation script
│
└── extensions/                 # Self-Evolved Runtime Capabilities
    └── auto_*.py               # Autonomously synthesized custom scripts
```

---

## 4-Level Security Hierarchy & Sandboxing

To guarantee safety during autonomous execution, R-CHER enforces strict execution boundaries:

| Level | Classification | Permitted Actions |
| :---: | :--- | :--- |
| **Level 1** | **Read / Inspect** | Window enumeration, disk file search, reading documents, querying volume. |
| **Level 2** | **Normal Control** | Launching apps, switching windows, adjusting audio volume, streaming media. |
| **Level 3** | **Workspace Modification** | Creating and editing files/folders strictly within authorized project paths. |
| **Level 4** | **Restricted / Critical** | Destructive commands, system-level file deletion, emergency halts. |

> **Emergency Kill Switch**: Pressing `<Ctrl> + <Alt> + S` or speaking *"Archer, emergency stop"* immediately halts all actuators, speech, and running scripts.

---

## Multi-Turn Interaction Flow & Test Cases

R-CHER natively tracks active entity references (folders, files, apps) across conversational turns:

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Mic as Voice Perception
    participant Brain as Cognitive Brain
    participant LLM as LLM Planner
    participant Actuator as OS / File Engine
    participant Disk as Local Filesystem

    User->>Mic: "Archer, open the Scratch se folder"
    Mic->>Brain: Transcribed Text
    Brain->>LLM: Decompose Instruction
    LLM-->>Brain: [{"action": "open_folder", "target": "Scratch se"}]
    Brain->>Actuator: open_folder("Scratch se")
    Actuator->>Disk: Launch Windows Explorer
    Brain-->>User: "Opened folder 'Scratch se', sir."

    User->>Mic: "In that folder create a text file"
    Mic->>Brain: Transcribed Text
    Brain->>LLM: Decompose with Context (Active Folder: Scratch se)
    LLM-->>Brain: [{"action": "create_file", "filename": "notes.txt", "folder": "Scratch se"}]
    Brain->>Actuator: create_file("notes.txt")
    Actuator->>Disk: Write new file on disk
    Brain-->>User: "Created file 'notes.txt', sir."

    User->>Mic: "In that folder there is an HTML file, change title to Archer HUD"
    Mic->>Brain: Transcribed Text
    Brain->>Actuator: resolve_file("hod html") -> hud.html
    Actuator->>Disk: Read hud.html, locate <title>, apply replacement
    Brain-->>User: "Successfully updated inside content of 'hud.html', sir."

    User->>Mic: "Play aaj se teri"
    Mic->>Brain: Transcribed Text
    Brain->>Actuator: play_media("aaj se teri", platform="youtube")
    Actuator->>Disk: Launch YouTube stream
    Brain-->>User: "Streaming 'aaj se teri' on YouTube, sir."
```

---

## Quickstart & Launching R-CHER

### Prerequisites
* Windows 10 or 11
* Python 3.10+
* *(Optional)* MinGW GCC 6.3.0+ (for recompiling `src_cpp/` native binaries)

### 1. Configuration
Create a `.env` file in the root directory (or use `.env.example`):
```ini
# Primary High-Speed Cloud Reasoning (Groq)
GROQ_API_KEY=your_groq_api_key_here

# Optional: Google Gemini API Key
GEMINI_API_KEY=your_gemini_api_key_here
```
*(If no API keys are provided, R-CHER automatically defaults to the on-device local GGUF model `qwen2.5-0.5b-instruct-q4_k_m.gguf`)*.

### 2. Launch R-CHER
Double-click `start_rcher.bat` or run:
```powershell
python main.py
```

### 3. Build Native C++ Subsystem (Optional)
```powershell
cd src_cpp
.\build.bat
```

---

## Presentations & Academic Documentation

* 📊 **[R-CHER_Product_Pitch_Presentation.pptx](file:///c:/Users/akash/OneDrive/Desktop/Scratch%20se/R-CHER_Product_Pitch_Presentation.pptx)** — 7-slide native PowerPoint widescreen pitch deck (Dark Violet HUD theme).
* 🌐 **[presentation.html](file:///c:/Users/akash/OneDrive/Desktop/Scratch%20se/presentation.html)** — Standalone interactive browser slide deck with keyboard navigation and fullscreen mode.
* 🎙️ **[rcher_product_pitch_script.md](file:///C:/Users/akash/.gemini/antigravity/brain/d5eb795c-ccab-4e6e-9f9c-6b2736382a06/rcher_product_pitch_script.md)** — Word-for-word human speaking script and founder Q&A cheat sheet.
