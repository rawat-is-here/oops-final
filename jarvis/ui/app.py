"""
JARVIS Futuristic Desktop HUD (CustomTkinter)
Iron-Man Inspired Arc-Reactor Aesthetics, Responsive & Real-Time Telemetry.
"""
import threading
import queue
import customtkinter as ctk
import tkinter as tk
from jarvis.config.security_policy import security_manager, PermissionLevel
from jarvis.memory.audit_logger import audit_logger
from jarvis.perception.voice_output import voice_output
from jarvis.perception.voice_input import voice_input
from jarvis.core.brain import brain
from jarvis.engines.audio_engine import audio_engine
from jarvis.engines.os_engine import os_engine

# Set UI styling
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class JarvisHUD(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("J.A.R.V.I.S. — Autonomous Desktop AI")
        self.geometry("1100x720")
        self.minsize(950, 600)
        self.configure(fg_color="#0B0E14")

        self.ui_queue = queue.Queue()

        self._build_header()
        self._build_main_layout()
        self._build_telemetry_dock()

        # Wire callbacks
        voice_output.add_state_listener(self._on_speaking_state)
        voice_input.add_state_listener(self._on_listening_state)
        brain.add_status_listener(self._on_brain_status)
        audit_logger.add_listener(self._on_audit_log)

        # Start continuous background wake-word listener ("Jarvis" / "Hey Jarvis")
        voice_input.start_wake_word_daemon(self._on_wake_word_detected)

        # Start periodic queue flusher
        self.after(100, self._process_ui_queue)

    def _build_header(self):
        self.header_frame = ctk.CTkFrame(self, fg_color="#121721", corner_radius=10, height=70)
        self.header_frame.pack(fill="x", padx=15, pady=(15, 10))

        # Title & Identity
        self.logo_label = ctk.CTkLabel(
            self.header_frame,
            text="◈ J.A.R.V.I.S.",
            font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold"),
            text_color="#00E5FF"
        )
        self.logo_label.pack(side="left", padx=20)

        self.subtitle_label = ctk.CTkLabel(
            self.header_frame,
            text="DESKTOP INTELLIGENCE SYSTEM",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color="#5C6B73"
        )
        self.subtitle_label.place(x=175, y=26)

        # Status indicators container
        self.status_container = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        self.status_container.pack(side="right", padx=15)

        self.badge_mic = self._create_badge("WAKE-WORD: ACTIVE", "#00E5FF")
        self.badge_listening = self._create_badge("LISTENING: OFF", "#3A4556")
        self.badge_processing = self._create_badge("BRAIN: IDLE", "#3A4556")
        self.badge_speaking = self._create_badge("VOICE: IDLE", "#3A4556")

        # Emergency Stop Button
        self.btn_stop = ctk.CTkButton(
            self.status_container,
            text="⏹ EMERGENCY STOP",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            fg_color="#D90429",
            hover_color="#EF233C",
            width=140,
            command=self._emergency_stop
        )
        self.btn_stop.pack(side="right", padx=10)

    def _create_badge(self, text: str, color: str):
        badge = ctk.CTkLabel(
            self.status_container,
            text=text,
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color=color,
            fg_color="#1A2130",
            corner_radius=6,
            padx=10,
            pady=4
        )
        badge.pack(side="left", padx=4)
        return badge

    def _build_main_layout(self):
        self.main_split = ctk.CTkFrame(self, fg_color="transparent")
        self.main_split.pack(fill="both", expand=True, padx=15, pady=5)
        self.main_split.grid_columnconfigure(0, weight=6)
        self.main_split.grid_columnconfigure(1, weight=5)
        self.main_split.grid_rowconfigure(0, weight=1)

        # Left Column: Conversation & Current Task
        self.left_col = ctk.CTkFrame(self.main_split, fg_color="#121721", corner_radius=10)
        self.left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=0)

        # Left Column Header
        self.task_banner = ctk.CTkLabel(
            self.left_col,
            text="STATUS: Standby — Ready for natural command",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color="#00E5FF",
            anchor="w"
        )
        self.task_banner.pack(fill="x", padx=15, pady=(12, 6))

        # Chat timeline box
        self.chat_box = ctk.CTkTextbox(
            self.left_col,
            font=ctk.CTkFont(family="Consolas", size=12),
            fg_color="#0B0E14",
            text_color="#E0E6ED",
            wrap="word",
            corner_radius=8
        )
        self.chat_box.pack(fill="both", expand=True, padx=15, pady=(0, 10))
        self.chat_box.insert("end", "[JARVIS ONLINE] Good day, sir. All desktop automation subsystems active.\n\n")
        self.chat_box.configure(state="disabled")

        # Bottom Command Input Area
        self.input_frame = ctk.CTkFrame(self.left_col, fg_color="transparent")
        self.input_frame.pack(fill="x", padx=15, pady=(0, 15))

        self.cmd_entry = ctk.CTkEntry(
            self.input_frame,
            placeholder_text="Speak or type command (e.g. 'Mute laptop and open VS Code')...",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            fg_color="#1A2130",
            border_color="#00B4D8",
            height=40
        )
        self.cmd_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.cmd_entry.bind("<Return>", lambda e: self._send_command())

        self.btn_mic = ctk.CTkButton(
            self.input_frame,
            text="🎤 Listen",
            width=85,
            height=40,
            fg_color="#0077B6",
            hover_color="#0096C7",
            command=self._trigger_listen
        )
        self.btn_mic.pack(side="left", padx=(0, 8))

        self.btn_send = ctk.CTkButton(
            self.input_frame,
            text="Send",
            width=70,
            height=40,
            fg_color="#00B4D8",
            hover_color="#90E0EF",
            text_color="#0B0E14",
            font=ctk.CTkFont(weight="bold"),
            command=self._send_command
        )
        self.btn_send.pack(side="left")

        # Right Column: Tool Execution Logs & System Telemetry
        self.right_col = ctk.CTkFrame(self.main_split, fg_color="#121721", corner_radius=10)
        self.right_col.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=0)

        self.log_header = ctk.CTkLabel(
            self.right_col,
            text="AUDIT & EXECUTION LOG",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color="#8D99AE",
            anchor="w"
        )
        self.log_header.pack(fill="x", padx=15, pady=(12, 6))

        self.log_box = ctk.CTkTextbox(
            self.right_col,
            font=ctk.CTkFont(family="Consolas", size=11),
            fg_color="#0B0E14",
            text_color="#70E000",
            wrap="none",
            corner_radius=8
        )
        self.log_box.pack(fill="both", expand=True, padx=15, pady=(0, 10))
        self.log_box.configure(state="disabled")

    def _build_telemetry_dock(self):
        self.dock = ctk.CTkFrame(self, fg_color="#121721", corner_radius=10, height=45)
        self.dock.pack(fill="x", padx=15, pady=(5, 15))

        self.dock_label = ctk.CTkLabel(
            self.dock,
            text="SECURITY: LEVEL 2 (NORMAL CONTROL) | PATH BOUNDARY: SANDBOXED | OS: WINDOWS 11",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color="#8D99AE"
        )
        self.dock_label.pack(side="left", padx=15)

        self.btn_refresh = ctk.CTkButton(
            self.dock,
            text="Refresh State",
            width=90,
            height=25,
            fg_color="#1F2937",
            hover_color="#374151",
            command=self._refresh_telemetry
        )
        self.btn_refresh.pack(side="right", padx=15)

    def _send_command(self):
        text = self.cmd_entry.get().strip()
        if not text:
            return
        self.cmd_entry.delete(0, "end")
        self._append_chat(f"You: {text}\n")
        threading.Thread(target=self._execute_brain_task, args=(text,), daemon=True).start()

    def _trigger_listen(self):
        self.btn_mic.configure(state="disabled", text="Listening...")
        threading.Thread(target=self._listen_worker, daemon=True).start()

    _on_mic_click = _trigger_listen

    def _listen_worker(self):
        try:
            phrase = voice_input.listen_once()
            if phrase:
                self.ui_queue.put(("chat", f"You (Voice): {phrase}\n"))
                self._execute_brain_task(phrase)
            else:
                self.ui_queue.put(("task_banner", "STATUS: No speech detected."))
        finally:
            self.ui_queue.put(("reset_mic_button", None))

    def _execute_brain_task(self, instruction: str):
        reply = brain.process_instruction(instruction)
        self.ui_queue.put(("chat", f"JARVIS: {reply}\n\n"))

    def _emergency_stop(self):
        security_manager.trigger_emergency_stop()
        voice_output.stop()
        voice_input.stop_listening()
        self.badge_processing.configure(text="BRAIN: STOPPED", text_color="#D90429")
        self.task_banner.configure(text="STATUS: EMERGENCY STOP ACTIVE — All tasks aborted", text_color="#D90429")
        self._append_chat("\n[EMERGENCY STOP TRIGGERED] All actuators halted.\n")

    def _on_wake_word_detected(self, trailing_command: str):
        self.ui_queue.put(("wake_word_trigger", trailing_command))

    def _on_speaking_state(self, is_speaking: bool):
        self.ui_queue.put(("badge_speaking", is_speaking))

    def _on_listening_state(self, is_listening: bool):
        self.ui_queue.put(("badge_listening", is_listening))

    def _on_brain_status(self, is_processing: bool, status_text: str):
        self.ui_queue.put(("brain_status", (is_processing, status_text)))

    def _on_audit_log(self, log_line: str):
        self.ui_queue.put(("audit_log", log_line))

    def _append_chat(self, text: str):
        self.chat_box.configure(state="normal")
        self.chat_box.insert("end", text)
        self.chat_box.see("end")
        self.chat_box.configure(state="disabled")

    def _append_log(self, text: str):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", text + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _refresh_telemetry(self):
        try:
            vol = audio_engine.get_master_volume()
            muted = audio_engine.is_muted()
            wins = len(os_engine.list_windows())
            self.task_banner.configure(
                text=f"STATUS: Systems Normal | Vol: {vol}% ({'Muted' if muted else 'Active'}) | Windows: {wins}",
                text_color="#00E5FF"
            )
        except Exception as e:
            self.task_banner.configure(text=f"Telemetry error: {e}", text_color="#EF233C")

    def _process_ui_queue(self):
        while not self.ui_queue.empty():
            try:
                event_type, data = self.ui_queue.get_nowait()
                if event_type == "chat":
                    self._append_chat(data)
                elif event_type == "wake_word_trigger":
                    trailing = data
                    self._append_chat("\n[◈ Wake Word Detected: 'Jarvis']\n")
                    if trailing:
                        self._append_chat(f"You (Voice): {trailing}\n")
                        threading.Thread(target=self._execute_brain_task, args=(trailing,), daemon=True).start()
                    else:
                        def speak_and_activate():
                            voice_output.speak("Yes, sir?")
                            self.after(100, self._trigger_listen)
                        threading.Thread(target=speak_and_activate, daemon=True).start()
                elif event_type == "audit_log":
                    self._append_log(data)
                elif event_type == "task_banner":
                    self.task_banner.configure(text=data)
                elif event_type == "reset_mic_button":
                    self.btn_mic.configure(state="normal", text="🎤 Listen")
                elif event_type == "badge_speaking":
                    if data:
                        self.badge_speaking.configure(text="VOICE: SPEAKING", text_color="#00E5FF")
                    else:
                        self.badge_speaking.configure(text="VOICE: IDLE", text_color="#3A4556")
                elif event_type == "badge_listening":
                    if data:
                        self.badge_listening.configure(text="LISTENING: ACTIVE", text_color="#70E000")
                    else:
                        self.badge_listening.configure(text="LISTENING: OFF", text_color="#3A4556")
                elif event_type == "brain_status":
                    is_proc, status_txt = data
                    if is_proc:
                        self.badge_processing.configure(text="BRAIN: ACTIVE", text_color="#FFB703")
                        self.task_banner.configure(text=f"STATUS: {status_txt}", text_color="#FFB703")
                    else:
                        self.badge_processing.configure(text="BRAIN: IDLE", text_color="#3A4556")
                        self.task_banner.configure(text="STATUS: Standby — Ready for natural command", text_color="#00E5FF")
            except queue.Empty:
                break
        self.after(100, self._process_ui_queue)

def run_app():
    app = JarvisHUD()
    app.mainloop()

if __name__ == "__main__":
    run_app()
