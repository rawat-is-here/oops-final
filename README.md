# R-CHER (Archer) - Reliable Companion Handling Everyday Requests

<p align="center">
  <b>R-CHER</b> (<i>Reliable Companion Handling Everyday Requests</i>) is an autonomous, voice-driven AI desktop companion built natively for Windows. Unlike passive browser chatbots, R-CHER directly actuates the operating system: managing multi-window workflows, deep PowerShell hardware administration, semantic file editing, audio/media streaming, WhatsApp calling, and real-time screen perception.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Platform-Windows%2011%20%7C%2010-0078D4?style=flat-square&logo=windows" alt="Platform">
  <img src="https://img.shields.io/badge/Architecture-C%2B%2B%20%2B%20Python%20Hybrid-7928CA?style=flat-square" alt="Architecture">
  <img src="https://img.shields.io/badge/PowerShell-Sandboxed%20Engine-1F425F?style=flat-square&logo=powershell" alt="PowerShell">
  <img src="https://img.shields.io/badge/Bundle-10MB%20Portable%20Zip-success?style=flat-square" alt="Bundle">
  <img src="https://img.shields.io/badge/License-MIT-orange?style=flat-square" alt="License">
</p>

---

## ⚡ 1-Click Fast Installation (Ready in 30 Seconds)

R-CHER includes a pre-packaged, clean **10 MB distribution archive** (`R-CHER.zip`) inside the repository for instant deployment on any Windows machine:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  1. Clone Repo  ──>  2. Extract Zip  ──>  3. Run Installer  ──>  4. Launch  │
└─────────────────────────────────────────────────────────────────────────────┘
```

1. **Clone the Repository**:
   ```bash
   git clone https://github.com/<your-username>/R-CHER.git
   cd R-CHER
   ```
2. **Extract `R-CHER.zip`**:
   Extract the `R-CHER.zip` (10.7 MB) located right in the repository root to any folder of your choice.
3. **Run the Automated Installer**:
   Double-click **`Install_R-CHER.bat`** (or `setup.bat`).
   * *Automatically verifies Python 3.10+ installation.*
   * *Installs/verifies required dependencies.*
   * *Generates a `.env` configuration file.*
   * *Creates a dedicated purple **R-CHER** shortcut on your Desktop.*
4. **Launch R-CHER**:
   Go to your Desktop and double-click the **R-CHER** icon to launch your companion!

---

## 🌟 Comprehensive Feature Suite

### 1. 🗣️ Conversational Persona & Dynamic Greeting
* **System-Aware User Greeting**: On startup, R-CHER dynamically queries the Windows Security API (`secur32.GetUserNameExW`) to greet the computer's actual registered user by name.
* **Ambient Noise Calibration**: Automatically measures microphone RMS noise floor on startup to prevent audio feedback or premature cutoffs.

### 2. 💻 Deep Windows & Hardware Administration (PowerShell Sandbox)
* **Instant System Stats & Health**: Sub-millisecond (<0.1ms) queries for internal IP address, default gateway / router IP, active DNS servers, and system uptime.
* **Network & Port Inspection**: Real-time listing of active listening TCP ports, established network connections, and nearby Wi-Fi network scanning (`netsh`).
* **Hardware Device Trees**: Enumerate connected USB devices, audio/media endpoints, and GPU/video controllers.
* **Dynamic PowerShell Synthesizer**: Unhandled administrative tasks are dynamically converted into safe 1–2 line PowerShell commands and executed inside a threat-isolated sandbox (`PowerShellSandbox`).
* **Storage & Cache Maintenance**: One-command recycle bin emptying (`SHEmptyRecycleBinW`) and temporary file cleanup.

### 3. ⚙️ System Settings & Display Actuation
* **Display Projection Modes**: Switch multi-monitor display between *Duplicate*, *Extend*, *PC screen only*, and *Second screen only* via native Windows display projection.
* **Personalization Controls**: Instant Dark Mode / Light Mode toggle, Acrylic transparency toggle, and display brightness adjustment (0–100%).
* **Power Session Management**: Lock workstation, put PC to sleep, schedule shutdown/restart, or cancel scheduled power events.

### 4. 👁️ Semantic Screen Perception ("Vision")
* **Active Window Inspection**: Reads and summarizes the live text and controls of the currently active window using Windows UI Automation (`screen_control.py`).
* **Non-Invasive**: No heavy screen recording or cloud image uploads; extracts the semantic tree directly from the running OS window.

### 5. 📁 Intelligent File Navigation & Spatial Memory
* **Contextual Anaphora**: Remembers active working folders across turns (e.g. *"Open Downloads"* $\rightarrow$ *"In that folder create a file named notes.txt"*).
* **Phonetic Error Recovery**: Speech-to-text fuzzy matching automatically recovers spoken phonetic anomalies (e.g., resolving spoken *"hod html"* to `hud.html`).
* **In-Place File Operations**: Search, read, summarize, copy, move, rename, and delete files or folders.

### 6. 📞 Desktop Communication Automation
* **WhatsApp Desktop**: Send text messages, or initiate real voice and video calls through WhatsApp desktop.
* **Telegram Desktop**: Send instant automated messages to contacts.
* **Email Composer**: Draft complete emails with recipient, subject, and body pre-populated.

### 7. 🎵 Multi-Platform Media & Volume Engine
* **Playback Control**: Background playback on Spotify or YouTube with automated query cleansing.
* **Core Audio COM Actuation**: Direct hardware-level master volume manipulation and audio muting via Windows Core Audio endpoint interfaces.
* **Media Key Injection**: Virtual hardware media key actuation (`Play/Pause`, `Next Track`, `Previous Track`).

### 8. 🛡️ Agentic Boundary & Spatial Protection
* **Targeted App Closing**: *"Close Notepad"*, *"Close Chrome"*, etc.
* **Self-Preserving Desktop Cleanup**: *"Close all windows except yours"* closes background clutter while safeguarding R-CHER's HUD interface.
* **Emergency Kill Switch**: Pressing `<Ctrl> + <Alt> + S` or saying *"Archer, emergency stop"* immediately halts all background actuators and speech.

---

## 🎯 19 Tested Voice Prompts for Live Demos

Try these commands sequentially to showcase R-CHER's full range of capabilities:

1. *"Hello R-CHER"*
2. *"Play Believer on Spotify"* *(or "Play Starboy on YouTube")*
3. *"Volume 40 percent"*
4. *"Pause the music"*
5. *"Turn on dark mode"*
6. *"Set brightness to 80 percent"*
7. *"What is my IP address?"*
8. *"List all connected USB devices"*
9. *"Show listening ports"*
10. *"How long has this PC been on?"*
11. *"Empty the recycle bin"*
12. *"Open Downloads folder"*
13. *"List files on desktop"*
14. *"Open Notepad"*
15. *"What's on my screen?"*
16. *"Send a WhatsApp message to [Name] saying Demo is going great"*
17. *"Call [Name] on WhatsApp"*
18. *"Send a Telegram message to [Name] saying Hello from R-CHER"*
19. *"Close all windows except yours"*

---

## 📂 Repository Structure

```
R-CHER/
├── R-CHER.zip                  # Pre-packaged 10.7 MB distribution bundle
├── Install_R-CHER.bat          # 1-Click automated setup & dependency installer
├── Run_R-CHER.bat              # Console launcher with error logging
├── run_rcher.vbs               # Silent windowless background launcher
├── setup.bat                   # 1-line forwarding helper to installer
├── main.py                     # Main application entrypoint
├── hud.html                    # Dark Violet Nebula HUD visual interface
├── requirements.txt            # Python dependencies
├── create_shortcut.ps1         # Desktop shortcut creator script
├── package_zip.ps1             # Clean packager script for distribution
├── .env.example                # Configuration template for API keys
│
├── jarvis/                     # Python Cognitive Architecture
│   ├── config/                 # Settings, audio calibration, security policies
│   ├── core/                   # Brain, Fast Intent Matcher, Planner, LLM Manager
│   ├── engines/                # OS, File, Audio, Media, Communication, Admin, UI Tree
│   ├── memory/                 # SQLite persistence, activity audit logger
│   ├── perception/             # Microphone listening, Whisper STT, voice output
│   └── ui/                     # Floating circular CustomTkinter HUD interface
│
├── src_cpp/                    # High-Performance Native C++ Subsystem
│   ├── bin/                    # Compiled jarvis_core.dll & jarvis_core.exe
│   ├── include/                # Native C++ headers (Brain, OsEngine, AudioEngine)
│   └── src/                    # C++ implementations & build scripts
│
└── extensions/                 # Agentic runtime self-evolution scripts
```

---

## 🚀 The Future: Footprints of J.A.R.V.I.S.

To evolve R-CHER from a responsive command-driven assistant into a truly autonomous, living companion (within the bounds of current AI technology), the following architectural milestones are planned:

| Milestone / Capability | Current R-CHER Behavior | The "J.A.R.V.I.S." Footprint Implementation | Status |
|---|---|---|:---:|
| **Proactive Watcher Daemon** | Strictly reactive: acts only when spoken to. | Background event loop monitoring battery, thermal throttling, process spikes, and morning unlocks, speaking unprompted suggestions (e.g. *"Battery at 12%, switching to Power Saver"*). | 🟡 *Planned* |
| **Persistent Entity Knowledge Graph** | Remembers last opened folder and raw chat lines in SQLite. | Long-term semantic graph linking contacts, projects, directories, and habits across weeks (e.g. naturally resolving *"Send the draft to the professor"*). | 🟡 *Planned* |
| **Multimodal VLM Visual Grounding** | Reads text UI automation trees; blind to custom canvas/DirectX elements. | Screen visual grounding using lightweight vision models (e.g. Qwen2-VL / Gemini Flash) to visually inspect and click custom UI coordinates on canvas apps. | 🟡 *Planned* |
| **Full-Duplex Speech & Live Barge-In** | Half-duplex: audio playback blocks or cannot be interrupted mid-sentence. | Continuous streaming voice pipeline with instant acoustic barge-in / hotword cutoff when the user interrupts mid-speech. | 🟡 *Planned* |
| **Edge-Native Zero-Cloud Privacy** | Cloud LLM (Groq / Gemini) used for dynamic reasoning. | Full on-device reasoning using quantized local GGUF models (`qwen2.5-3b` / `llama-3.2`) for 100% offline, zero-latency desktop intelligence. | 🟢 *In Progress* |
| **Multi-Agent Swarm Collaboration** | Single cognitive brain executes sequentially. | Multi-agent task fan-out: a researcher agent browses while an actuation agent formats documents concurrently. | 🟡 *Planned* |

---

<p align="center">
  Built with ❤️ for Windows users seeking an AI companion that actually acts.
</p>
