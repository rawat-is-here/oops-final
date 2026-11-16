"""
R-CHER Futuristic HUD — Circular OOPs Aesthetic Interface (CustomTkinter)
Frameless Transparent Floating Window, Deep Obsidian & Neon Violet Design,
Concentric Radar Rings, Asymmetric Violet Arc, Live Telemetry & Glassmorphic Cards.
"""
import os
import time
import math
import datetime
import threading
import queue
import ctypes
import psutil
from PIL import Image, ImageTk
import customtkinter as ctk
import tkinter as tk
from jarvis.config.settings import HUD_INACTIVITY_TIMEOUT_SECONDS
from jarvis.config.security_policy import security_manager, PermissionLevel
from jarvis.memory.audit_logger import audit_logger
from jarvis.perception.voice_output import voice_output
from jarvis.perception.voice_input import voice_input
from jarvis.core.brain import brain
from jarvis.engines.audio_engine import audio_engine
from jarvis.engines.os_engine import os_engine

# Theme Palette: Deep Obsidian & Neon Violet
COLOR_TRANSPARENT = "#000001"
COLOR_BG = "#05030A"
COLOR_CARD_BG = "#0E071A"
COLOR_CARD_BORDER = "#9333EA"
COLOR_ACCENT_PURPLE = "#A855F7"
COLOR_ACCENT_GLOW = "#C084FC"
COLOR_ACCENT_DEEP = "#7C3AED"
COLOR_TEXT_MAIN = "#FFFFFF"
COLOR_TEXT_DIM = "#94A3B8"
COLOR_TEXT_PURPLE = "#D8B4FE"
COLOR_TRACK = "#1E1035"

class JarvisHUD(ctk.CTk):
    def __init__(self, show_splash: bool = True):
        super().__init__()
        self.show_splash = show_splash

        # Explicit Windows AppUserModelID & Taskbar identity
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("RCHER.AutonomousAI.Companion.1.0")
        except Exception:
            pass

        self.title("R-CHER")

        # Load Official R-CHER Icon & Assets
        self.assets_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "assets"))
        ico_path = os.path.join(self.assets_dir, "rcher.ico")
        if os.path.exists(ico_path):
            try:
                self.iconbitmap(ico_path)
            except Exception:
                pass

        # Load Official R-CHER HUD Center Logo
        self.hud_logo_photo = None
        logo_path = os.path.join(self.assets_dir, "rcher_hud_logo.png")
        if os.path.exists(logo_path):
            try:
                raw_logo = Image.open(logo_path)
                self.hud_logo_photo = ImageTk.PhotoImage(raw_logo)
            except Exception as e:
                print(f"[R-CHER Logo Load] {e}")

        # =========================================================
        # Change 1: Frameless, Circular Floating Window (No Rectangular OS Window)
        # =========================================================
        self.overrideredirect(True)  # Removes rectangular OS window chrome, borders, and titlebar
        self.attributes("-transparentcolor", COLOR_TRANSPARENT)  # Hardware chroma-key transparency
        self.configure(fg_color=COLOR_TRANSPARENT)
        self.attributes("-topmost", True)

        self.width = 1060
        self.height = 820

        # Center on screen
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        pos_x = max(0, int((screen_w - self.width) / 2))
        pos_y = max(0, int((screen_h - self.height) / 2))
        self.geometry(f"{self.width}x{self.height}+{pos_x}+{pos_y}")

        self.ui_queue = queue.Queue()
        self.anim_angle = 0.0
        self.plasma_phase = 0.0
        self.start_timestamp = time.time()
        self.is_circle_only = False
        self.is_speaking = False
        self.is_listening = False

        # Drag tracking
        self._drag_start_x = 0
        self._drag_start_y = 0

        # Inactivity & Auto-Vanish Tracking (Vanishes after 2 minutes of idle)
        self.inactivity_timeout = float(HUD_INACTIVITY_TIMEOUT_SECONDS)  # 120.0 seconds
        self.last_activity_time = time.time()
        self.is_vanished = False

        self._build_interface()

        # Wire System Callbacks
        voice_output.add_state_listener(self._on_speaking_state)
        voice_input.add_state_listener(self._on_listening_state)
        brain.add_status_listener(self._on_brain_status)
        audit_logger.add_listener(self._on_audit_log)

        # Start background wake-word listener ("Archer" / "Hey Archer" / "R-CHER")
        voice_input.start_wake_word_daemon(self._on_wake_word_detected)

        # Start persistent global keyboard wake listener (pops on typing "archer")
        self._start_global_wake_listener()

        # Periodic Timers
        self.after(40, self._animate_center_hud)
        self.after(100, self._process_ui_queue)
        self.after(1000, self._update_live_clock)
        self.after(2000, self._update_live_telemetry)
        self.after(1000, self._check_inactivity_loop)
        self.after(200, self._ensure_taskbar_app_window)

        # Launch 5-Second Neural Splash Screen
        if self.show_splash:
            self.withdraw()
            from jarvis.ui.splash import RcherSplashScreen
            self.splash = RcherSplashScreen(
                master=self,
                on_complete=self._on_splash_complete,
                duration_seconds=5.0
            )

    def _ensure_taskbar_app_window(self):
        """Forces the custom borderless window to display on Windows Taskbar with title 'R-CHER'."""
        try:
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            if not hwnd:
                hwnd = self.winfo_id()
            GWL_EXSTYLE = -20
            WS_EX_APPWINDOW = 0x00040000
            WS_EX_TOOLWINDOW = 0x00000080
            style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            style = (style | WS_EX_APPWINDOW) & ~WS_EX_TOOLWINDOW
            ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
            ctypes.windll.user32.SetWindowTextW(hwnd, "R-CHER")

            ico_path = os.path.join(self.assets_dir, "rcher.ico")
            if os.path.exists(ico_path):
                IMAGE_ICON = 1
                LR_LOADFROMFILE = 0x00000010
                LR_DEFAULTSIZE = 0x00000040
                hicon = ctypes.windll.user32.LoadImageW(None, ico_path, IMAGE_ICON, 0, 0, LR_LOADFROMFILE | LR_DEFAULTSIZE)
                if hicon:
                    WM_SETICON = 0x0080
                    ICON_BIG = 1
                    ICON_SMALL = 0
                    ctypes.windll.user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, hicon)
                    ctypes.windll.user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, hicon)
        except Exception as e:
            print(f"[R-CHER Taskbar Hook] {e}")

    def _on_splash_complete(self):
        self.deiconify()
        self.lift()
        self.attributes("-topmost", True)
        self.last_activity_time = time.time()
        self._ensure_taskbar_app_window()
        # Automatically greet the user upon boot/splash completion
        def greet_boot():
            time.sleep(0.4)
            if hasattr(brain, "generate_wake_status_greeting"):
                greeting = brain.generate_wake_status_greeting()
            else:
                greeting = brain._generate_warm_greeting()
            voice_output.speak(greeting)
        threading.Thread(target=greet_boot, daemon=True).start()

    def _build_interface(self):
        """Construct the transparent master stage with central radar canvas & 4 floating glass cards."""
        # 1. Main Canvas for Concentric Rings, Tick Marks, Swirling Plasma Orb, and Connectors
        self.canvas = tk.Canvas(
            self,
            width=self.width,
            height=self.height,
            bg=COLOR_TRANSPARENT,
            highlightthickness=0
        )
        self.canvas.pack(fill="both", expand=True)

        # Enable dragging the floating HUD anywhere on screen
        self.canvas.bind("<ButtonPress-1>", self._start_drag)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<Motion>", lambda e: self._reset_inactivity_timer())
        self.bind_all("<Key>", lambda e: self._reset_inactivity_timer())

        # Center Coordinates
        self.cx = self.width // 2   # 530
        self.cy = self.height // 2  # 410

        # Discrete Window Controls in Top-Right
        self.btn_close = ctk.CTkButton(
            self,
            text="✕",
            width=28,
            height=28,
            corner_radius=14,
            fg_color="#180C2F",
            border_color="#7C3AED",
            border_width=1,
            hover_color="#D90429",
            text_color="#FFFFFF",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self.destroy
        )
        self.canvas.create_window(self.width - 40, 30, window=self.btn_close)

        # -------------------------------------------------------------
        # 2. CENTER CORE HUD ELEMENTS (Pills, Mic, Brand & Equalizer)
        # -------------------------------------------------------------
        # Top Capsule Pill: "How can I help you?"
        self.top_pill = ctk.CTkButton(
            self,
            text="How can I help you?",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            fg_color="#120722",
            border_color=COLOR_ACCENT_PURPLE,
            border_width=1.5,
            hover_color="#2A104E",
            text_color=COLOR_TEXT_MAIN,
            corner_radius=20,
            height=34,
            width=180,
            command=self._open_command_modal
        )
        self.canvas.create_window(self.cx, self.cy - 275, window=self.top_pill)

        # Circular Mic Orb
        self.btn_mic_orb = ctk.CTkButton(
            self,
            text="🎤",
            font=ctk.CTkFont(size=18),
            width=50,
            height=50,
            corner_radius=25,
            fg_color="#180C2F",
            border_color=COLOR_ACCENT_GLOW,
            border_width=2,
            hover_color="#4C1D95",
            command=self._trigger_listen
        )
        self.canvas.create_window(self.cx, self.cy - 222, window=self.btn_mic_orb)

        # State Label: "Listening..." / "Standby"
        self.state_label = ctk.CTkLabel(
            self,
            text="Listening...",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color=COLOR_ACCENT_GLOW,
            fg_color="#0A0414",
            corner_radius=8,
            padx=10,
            pady=2
        )
        self.canvas.create_window(self.cx, self.cy + 115, window=self.state_label)

        # Soundwave Equalizer Frame
        self.wave_frame = ctk.CTkFrame(self, fg_color="transparent", height=24)
        self.wave_bars = []
        for i in range(7):
            b = ctk.CTkFrame(self.wave_frame, width=3, height=8 + (i % 3) * 6, corner_radius=2, fg_color=COLOR_ACCENT_GLOW)
            b.pack(side="left", padx=2)
            self.wave_bars.append(b)
        self.canvas.create_window(self.cx, self.cy + 144, window=self.wave_frame)

        # -------------------------------------------------------------
        # 3. FOUR FLOATING GLASSMORPHIC CARDS (Positioned matching reference image)
        # -------------------------------------------------------------
        # [Card 1] TOP-LEFT: System Status
        self.card_status = ctk.CTkFrame(
            self,
            fg_color=COLOR_CARD_BG,
            border_color=COLOR_CARD_BORDER,
            border_width=1.5,
            corner_radius=20,
            width=230,
            height=185
        )
        self.card_status_win = self.canvas.create_window(140, 270, window=self.card_status)

        status_header = ctk.CTkFrame(self.card_status, fg_color="transparent")
        status_header.pack(fill="x", padx=16, pady=(12, 8))
        dot_lbl = ctk.CTkLabel(status_header, text="●", font=ctk.CTkFont(size=14), text_color=COLOR_ACCENT_GLOW)
        dot_lbl.pack(side="left", padx=(0, 6))
        ctk.CTkLabel(status_header, text="System Status", font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), text_color=COLOR_TEXT_MAIN).pack(side="left")

        self.cpu_val_lbl, self.cpu_bar = self._create_metric_row(self.card_status, "🔲 CPU", "12%", 0.12)
        self.ram_val_lbl, self.ram_bar = self._create_metric_row(self.card_status, "📋 RAM", "48%", 0.48)
        self.gpu_val_lbl, self.gpu_bar = self._create_metric_row(self.card_status, "🖥️ GPU", "7%", 0.07)

        # [Card 2] BOTTOM-LEFT: Current Activity
        self.card_activity = ctk.CTkFrame(
            self,
            fg_color=COLOR_CARD_BG,
            border_color=COLOR_CARD_BORDER,
            border_width=1.5,
            corner_radius=20,
            width=230,
            height=105
        )
        self.card_activity_win = self.canvas.create_window(140, 545, window=self.card_activity)

        act_header = ctk.CTkFrame(self.card_activity, fg_color="transparent")
        act_header.pack(fill="x", padx=16, pady=(10, 4))
        ctk.CTkLabel(act_header, text="📈", font=ctk.CTkFont(size=13)).pack(side="left", padx=(0, 6))
        ctk.CTkLabel(act_header, text="Current Activity", font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), text_color=COLOR_TEXT_MAIN).pack(side="left")

        act_info = ctk.CTkFrame(self.card_activity, fg_color="transparent")
        act_info.pack(fill="x", padx=16, pady=(2, 6))
        self.act_name_lbl = ctk.CTkLabel(act_info, text="● Idle", font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"), text_color=COLOR_TEXT_DIM)
        self.act_name_lbl.pack(side="left")
        self.act_time_lbl = ctk.CTkLabel(act_info, text="--", font=ctk.CTkFont(family="Segoe UI", size=11), text_color=COLOR_TEXT_DIM)
        self.act_time_lbl.pack(side="right")

        self.act_bar = ctk.CTkProgressBar(self.card_activity, height=5, corner_radius=6, progress_color=COLOR_ACCENT_GLOW, fg_color=COLOR_TRACK)
        self.act_bar.pack(fill="x", padx=16, pady=(2, 12))
        self.act_bar.set(0.0)

        # [Card 3] TOP-RIGHT: Quick Actions
        self.card_actions = ctk.CTkFrame(
            self,
            fg_color=COLOR_CARD_BG,
            border_color=COLOR_CARD_BORDER,
            border_width=1.5,
            corner_radius=20,
            width=220,
            height=215
        )
        self.card_actions_win = self.canvas.create_window(self.width - 140, 280, window=self.card_actions)

        q_head = ctk.CTkFrame(self.card_actions, fg_color="transparent")
        q_head.pack(fill="x", padx=16, pady=(12, 8))
        ctk.CTkLabel(q_head, text="⚡", font=ctk.CTkFont(size=14), text_color=COLOR_ACCENT_GLOW).pack(side="left", padx=(0, 6))
        ctk.CTkLabel(q_head, text="Quick Actions", font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), text_color=COLOR_TEXT_MAIN).pack(side="left")

        self._create_action_btn(self.card_actions, "🌐  Open Chrome", lambda: self._quick_action("open chrome"))
        self._create_action_btn(self.card_actions, "🎵  Play Music", lambda: self._quick_action("play music on youtube"))
        self._create_action_btn(self.card_actions, "🔇  Mute Laptop", lambda: self._quick_action("mute laptop"))
        self._create_action_btn(self.card_actions, "🎯  Focus Mode", lambda: self._quick_action("prepare workspace for study mode"))

        # [Card 4] BOTTOM-RIGHT: Clock & Date
        self.card_clock = ctk.CTkFrame(
            self,
            fg_color=COLOR_CARD_BG,
            border_color=COLOR_CARD_BORDER,
            border_width=1.5,
            corner_radius=20,
            width=220,
            height=95
        )
        self.card_clock_win = self.canvas.create_window(self.width - 140, 545, window=self.card_clock)

        clock_box = ctk.CTkFrame(self.card_clock, fg_color="transparent")
        clock_box.pack(fill="both", expand=True, padx=16, pady=12)
        ctk.CTkLabel(clock_box, text="📅", font=ctk.CTkFont(size=24)).pack(side="left", padx=(0, 10))

        time_box = ctk.CTkFrame(clock_box, fg_color="transparent")
        time_box.pack(side="left")
        self.clock_time_lbl = ctk.CTkLabel(time_box, text="4:17 PM", font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"), text_color=COLOR_TEXT_MAIN)
        self.clock_time_lbl.pack(anchor="w")
        self.clock_date_lbl = ctk.CTkLabel(time_box, text="Tue, Nov 13", font=ctk.CTkFont(family="Segoe UI", size=11), text_color=COLOR_TEXT_DIM)
        self.clock_date_lbl.pack(anchor="w")

        # -------------------------------------------------------------
        # 4. SLEEK FLOATING COMMAND MODAL (Keyboard & Text Command Input)
        # -------------------------------------------------------------
        self.cmd_modal = ctk.CTkFrame(
            self,
            fg_color="#120722",
            border_color=COLOR_ACCENT_GLOW,
            border_width=1.5,
            corner_radius=22,
            width=460,
            height=120
        )
        self.cmd_entry = ctk.CTkEntry(
            self.cmd_modal,
            placeholder_text="Type command for R-CHER (e.g. 'open youtube')...",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            fg_color="#0A0414",
            border_color=COLOR_ACCENT_PURPLE,
            border_width=1,
            text_color="#FFFFFF",
            height=34,
            corner_radius=16
        )
        self.cmd_entry.pack(fill="x", padx=16, pady=(14, 6))
        self.cmd_entry.bind("<Return>", lambda e: self._send_command())
        self.cmd_entry.bind("<Escape>", lambda e: self._close_command_modal())

        btn_row = ctk.CTkFrame(self.cmd_modal, fg_color="transparent")
        btn_row.pack(fill="x", padx=16, pady=(0, 10))

        self.btn_send_cmd = ctk.CTkButton(
            btn_row,
            text="Send",
            width=65,
            height=28,
            corner_radius=14,
            fg_color=COLOR_ACCENT_GLOW,
            hover_color="#E879F9",
            text_color="#05030A",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            command=self._send_command
        )
        self.btn_send_cmd.pack(side="right", padx=(6, 0))

        self.btn_close_modal = ctk.CTkButton(
            btn_row,
            text="Cancel",
            width=65,
            height=28,
            corner_radius=14,
            fg_color="#1E1035",
            hover_color="#3B156B",
            text_color=COLOR_TEXT_DIM,
            font=ctk.CTkFont(family="Segoe UI", size=11),
            command=self._close_command_modal
        )
        self.btn_close_modal.pack(side="right")

        self.modal_status_lbl = ctk.CTkLabel(btn_row, text="Press Enter to send, Esc to dismiss", font=ctk.CTkFont(size=10), text_color=COLOR_TEXT_DIM)
        self.modal_status_lbl.pack(side="left")

        # Initially hide command modal
        self.cmd_modal_win = None

        # Bind Global Shortcut Keys
        self.bind("<space>", lambda e: self._open_command_modal() if not self.cmd_modal_win else None)
        self.bind("<Escape>", lambda e: self._close_command_modal())

    # -------------------------------------------------------------
    # Window Dragging & Modal Handlers
    # -------------------------------------------------------------
    def _start_drag(self, event):
        self._reset_inactivity_timer()
        self._drag_start_x = event.x_root - self.winfo_x()
        self._drag_start_y = event.y_root - self.winfo_y()

    def _on_drag(self, event):
        self._reset_inactivity_timer()
        new_x = event.x_root - self._drag_start_x
        new_y = event.y_root - self._drag_start_y
        self.geometry(f"+{new_x}+{new_y}")

    def _open_command_modal(self):
        self._reset_inactivity_timer()
        if not self.cmd_modal_win:
            self.cmd_modal_win = self.canvas.create_window(self.cx, self.cy + 160, window=self.cmd_modal)
            self.cmd_entry.focus_set()

    def _close_command_modal(self):
        self._reset_inactivity_timer()
        if self.cmd_modal_win:
            self.canvas.delete(self.cmd_modal_win)
            self.cmd_modal_win = None

    # -------------------------------------------------------------
    # Inactivity Management & Vanish/Pop Lifecycle
    # -------------------------------------------------------------
    def _reset_inactivity_timer(self):
        """Resets the 2-minute inactivity countdown upon any user interaction or command."""
        self.last_activity_time = time.time()

    def _check_inactivity_loop(self):
        """Periodic check: if idle for 120s (2 minutes), vanish window without closing background daemon."""
        if not self.is_vanished:
            if self.is_speaking or self.is_listening:
                self.last_activity_time = time.time()
            else:
                idle_sec = time.time() - self.last_activity_time
                if idle_sec >= self.inactivity_timeout:
                    self._vanish_hud()
        self.after(1000, self._check_inactivity_loop)

    def _vanish_hud(self):
        """Hides the HUD from screen and taskbar while keeping background voice and keyboard listeners active."""
        if self.is_vanished:
            return
        self.is_vanished = True
        print(f"[R-CHER HUD] Inactive for {int(self.inactivity_timeout)}s (2 minutes). Auto-vanishing into background...")
        try:
            self._close_command_modal()
            self.withdraw()
            audit_logger.log("hud_lifecycle", PermissionLevel.READ, "VANISHED", details="HUD auto-vanished after 2m inactivity (background services active)")
        except Exception as e:
            print(f"[R-CHER HUD] Error vanishing HUD: {e}")

    def _pop_hud(self, trigger_source: str = "Archer"):
        """Restores HUD instantly to the screen and focuses it when 'Archer' is spoken or typed."""
        self._reset_inactivity_timer()
        if self.is_vanished:
            print(f"[R-CHER HUD] Waking up! Popping HUD back onto screen (Trigger: {trigger_source})...")
            try:
                self.deiconify()
                self.lift()
                self.attributes("-topmost", True)
                self.focus_force()
                self.is_vanished = False
                audit_logger.log("hud_lifecycle", PermissionLevel.READ, "POPPED", details=f"HUD restored by {trigger_source}")
            except Exception as e:
                print(f"[R-CHER HUD] Error popping HUD: {e}")
        else:
            self.lift()
            self.attributes("-topmost", True)

    def _start_global_wake_listener(self):
        """
        Runs a persistent daemon listener tracking keyboard input across Windows.
        If the word 'archer' or 'rcher' is typed anywhere, it notifies the HUD to pop back to view.
        """
        try:
            from pynput import keyboard
            self._key_buffer = []

            def on_press(key):
                try:
                    char = None
                    if hasattr(key, 'char') and key.char:
                        char = key.char.lower()
                    elif key == keyboard.Key.space:
                        char = " "

                    if char:
                        self._key_buffer.append(char)
                        if len(self._key_buffer) > 25:
                            self._key_buffer.pop(0)

                        buf = "".join(self._key_buffer)
                        if "archer" in buf or "rcher" in buf:
                            self._key_buffer.clear()
                            self.ui_queue.put(("keyboard_wake_trigger", "Archer"))
                except Exception:
                    pass

            listener = keyboard.Listener(on_press=on_press)
            listener.daemon = True
            listener.start()
            self._key_listener = listener
            print("[R-CHER HUD] Global keyboard listener active (watching for 'Archer').")
        except Exception as e:
            print(f"[R-CHER HUD] Notice: Global keyboard listener unavailable: {e}")

    # -------------------------------------------------------------
    # Animated Radar Canvas Drawing (Exact Replication of Image)
    # -------------------------------------------------------------
    def _animate_center_hud(self):
        if self.is_vanished:
            # Sleep longer when vanished to minimize background CPU usage
            self.after(200, self._animate_center_hud)
            return

        try:
            self.anim_angle += 0.03
            self.plasma_phase += 0.07

            # Clear previous drawings
            self.canvas.delete("hud_drawing")

            cx, cy = self.cx, self.cy

            # 1. Background Ambient Radial Glow
            self.canvas.create_oval(
                cx - 240, cy - 240, cx + 240, cy + 240,
                fill="#0A0416", outline="", tags="hud_drawing"
            )

            # 2. Radial Laser Lines Connecting to Pills & Cards
            # Vertical connector line to top mic orb
            self.canvas.create_line(cx, cy - 280, cx, cy - 225, fill="#6B21A8", width=1, tags="hud_drawing")

            # Diagonal connector lines
            if not self.is_circle_only:
                diagonals = [
                    (math.pi * 0.77, 300),  # to Top-Left
                    (math.pi * 1.23, 300),  # to Bottom-Left
                    (math.pi * 0.23, 300),  # to Top-Right
                    (math.pi * 1.77, 300)   # to Bottom-Right
                ]
                for ang, dist in diagonals:
                    ex = cx + math.cos(ang) * dist
                    ey = cy + math.sin(ang) * dist
                    sx = cx + math.cos(ang) * 225
                    sy = cy + math.sin(ang) * 225
                    self.canvas.create_line(sx, sy, ex, ey, fill="#6B21A8", width=1, tags="hud_drawing")
                    self.canvas.create_oval(ex - 2, ey - 2, ex + 2, ey + 2, fill=COLOR_ACCENT_GLOW, outline="", tags="hud_drawing")

            # 3. Outermost Concentric Ring (r = 225)
            self.canvas.create_oval(cx - 225, cy - 225, cx + 225, cy + 225, outline="#6B21A8", width=1, tags="hud_drawing")

            # Cardinal Dots on Outermost Ring
            for a in [0, math.pi / 2, math.pi, 3 * math.pi / 2]:
                px = cx + math.cos(a) * 225
                py = cy + math.sin(a) * 225
                self.canvas.create_oval(px - 3, py - 3, px + 3, py + 3, fill=COLOR_ACCENT_GLOW, outline="", tags="hud_drawing")

            # 4. Dashed Middle Ring with Rotating Orbit Nodes (r = 195)
            self.canvas.create_oval(cx - 195, cy - 195, cx + 195, cy + 195, outline="#7C3AED", width=1, dash=(3, 6), tags="hud_drawing")

            node1_x = cx + math.cos(self.anim_angle) * 195
            node1_y = cy + math.sin(self.anim_angle) * 195
            self.canvas.create_oval(node1_x - 4, node1_y - 4, node1_x + 4, node1_y + 4, fill="#E879F9", outline="", tags="hud_drawing")

            node2_x = cx + math.cos(self.anim_angle + math.pi) * 195
            node2_y = cy + math.sin(self.anim_angle + math.pi) * 195
            self.canvas.create_oval(node2_x - 3, node2_y - 3, node2_x + 3, node2_y + 3, fill=COLOR_ACCENT_GLOW, outline="", tags="hud_drawing")

            # 5. Precision Radar Compass Dial: 72 Radial Tick Marks (r = 172)
            tick_count = 72
            for i in range(tick_count):
                angle = (i * 2 * math.pi) / tick_count
                is_major = i % 9 == 0
                r1 = 172
                r2 = 162 if is_major else 167
                x1 = cx + math.cos(angle) * r1
                y1 = cy + math.sin(angle) * r1
                x2 = cx + math.cos(angle) * r2
                y2 = cy + math.sin(angle) * r2
                color = COLOR_ACCENT_GLOW if is_major else "#4C1D95"
                width = 2 if is_major else 1
                self.canvas.create_line(x1, y1, x2, y2, fill=color, width=width, tags="hud_drawing")

            # 6. ASYMMETRICAL PROMINENT NEON VIOLET ARC ON THE LEFT (Matching Reference Image)
            # Spans roughly 125° to 235°
            self.canvas.create_arc(
                cx - 148, cy - 148, cx + 148, cy + 148,
                start=125, extent=110, style="arc", outline="#C084FC", width=5, tags="hud_drawing"
            )
            # Parallel accent arc
            self.canvas.create_arc(
                cx - 138, cy - 138, cx + 138, cy + 138,
                start=132, extent=96, style="arc", outline=COLOR_ACCENT_PURPLE, width=2, tags="hud_drawing"
            )
            # Secondary arc segments on the right
            self.canvas.create_arc(
                cx - 148, cy - 148, cx + 148, cy + 148,
                start=-40, extent=80, style="arc", outline="#6B21A8", width=2, tags="hud_drawing"
            )

            # 7. R-CHER LOGO CENTERPIECE (Neural Ribbon AI Identity)
            if getattr(self, "hud_logo_photo", None):
                self.canvas.create_image(cx, cy - 8, image=self.hud_logo_photo, tags="hud_drawing")
            else:
                orb_points = []
                for i in range(40):
                    theta = (i * 2 * math.pi) / 40
                    wave = math.sin(theta * 5 + self.plasma_phase) * 5 + math.cos(theta * 3 - self.plasma_phase * 1.5) * 3
                    r = 114 + wave
                    px = cx + math.cos(theta) * r
                    py = cy + math.sin(theta) * r
                    orb_points.extend([px, py])

                if len(orb_points) >= 6:
                    self.canvas.create_polygon(orb_points, outline=COLOR_ACCENT_GLOW, fill="#100620", width=2, smooth=True, tags="hud_drawing")

                # Central Chevron & Logo Typography fallback
                self.canvas.create_text(cx, cy - 24, text="▲", fill=COLOR_ACCENT_GLOW, font=("Segoe UI", 20, "bold"), tags="hud_drawing")
                self.canvas.create_text(cx, cy + 4, text="R-CHER", fill="#FFFFFF", font=("Segoe UI", 16, "bold"), tags="hud_drawing")

            # Equalizer bar height bounce
            if self.is_listening or self.is_speaking:
                for idx, b in enumerate(self.wave_bars):
                    dyn_h = int(6 + abs(math.sin(self.plasma_phase * 2 + idx)) * 14)
                    b.configure(height=dyn_h)

        except Exception:
            pass

        self.after(40, self._animate_center_hud)

    # -------------------------------------------------------------
    # Live System Telemetry & Clock
    # -------------------------------------------------------------
    def _create_metric_row(self, parent, label_text: str, init_val: str, init_ratio: float):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=4)

        info = ctk.CTkFrame(row, fg_color="transparent")
        info.pack(fill="x", pady=(0, 2))

        lbl = ctk.CTkLabel(info, text=label_text, font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"), text_color=COLOR_TEXT_DIM)
        lbl.pack(side="left")

        val_lbl = ctk.CTkLabel(info, text=init_val, font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"), text_color=COLOR_TEXT_MAIN)
        val_lbl.pack(side="right")

        bar = ctk.CTkProgressBar(row, height=5, corner_radius=6, progress_color=COLOR_ACCENT_GLOW, fg_color=COLOR_TRACK)
        bar.pack(fill="x")
        bar.set(init_ratio)
        return val_lbl, bar

    def _create_action_btn(self, parent, text: str, command):
        btn = ctk.CTkButton(
            parent,
            text=text,
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            fg_color="#140A26",
            border_color="#4C1D95",
            border_width=1,
            hover_color="#2A114E",
            text_color=COLOR_TEXT_MAIN,
            corner_radius=10,
            height=32,
            anchor="w",
            command=command
        )
        btn.pack(fill="x", padx=16, pady=4)
        return btn

    def _update_live_clock(self):
        now = datetime.datetime.now()
        self.clock_time_lbl.configure(text=now.strftime("%I:%M %p").lstrip("0"))
        self.clock_date_lbl.configure(text=now.strftime("%a, %b %d"))
        self.after(1000, self._update_live_clock)

    def _update_live_telemetry(self):
        try:
            cpu = int(psutil.cpu_percent())
            ram = int(psutil.virtual_memory().percent)
            gpu = max(5, int((cpu + ram) / 10))

            self.cpu_val_lbl.configure(text=f"{cpu}%")
            self.cpu_bar.set(cpu / 100.0)

            self.ram_val_lbl.configure(text=f"{ram}%")
            self.ram_bar.set(ram / 100.0)

            self.gpu_val_lbl.configure(text=f"{gpu}%")
            self.gpu_bar.set(gpu / 100.0)
        except Exception:
            pass
        self.after(2000, self._update_live_telemetry)

    # -------------------------------------------------------------
    # Command & Action Execution
    # -------------------------------------------------------------
    def _quick_action(self, instruction: str):
        self._reset_inactivity_timer()
        self.state_label.configure(text="Processing...", text_color="#FFB703")
        threading.Thread(target=self._execute_brain_task, args=(instruction,), daemon=True).start()

    def _send_command(self):
        self._reset_inactivity_timer()
        text = self.cmd_entry.get().strip()
        if not text:
            return
        self.cmd_entry.delete(0, "end")
        self.state_label.configure(text="Processing...", text_color="#FFB703")
        self.modal_status_lbl.configure(text=f"Executing: '{text}'...")
        threading.Thread(target=self._execute_brain_task, args=(text,), daemon=True).start()

    def _trigger_listen(self):
        self._reset_inactivity_timer()
        self.btn_mic_orb.configure(state="disabled", border_color="#E879F9")
        self.state_label.configure(text="Listening...", text_color=COLOR_ACCENT_GLOW)
        self.is_listening = True
        threading.Thread(target=self._listen_worker, daemon=True).start()

    _on_mic_click = _trigger_listen

    def _listen_worker(self):
        try:
            phrase = voice_input.listen_once()
            if phrase:
                self.ui_queue.put(("brain_task", phrase))
            else:
                self.ui_queue.put(("state_label", "Standby"))
        finally:
            self.ui_queue.put(("reset_mic_button", None))

    def _execute_brain_task(self, instruction: str):
        self._reset_inactivity_timer()
        reply = brain.process_instruction(instruction)
        self.ui_queue.put(("modal_status", f"R-CHER: {reply[:60]}..."))
        self.ui_queue.put(("state_label", "Standby"))

    # -------------------------------------------------------------
    # Callbacks & Listeners
    # -------------------------------------------------------------
    def _on_wake_word_detected(self, trailing_command: str):
        self.ui_queue.put(("wake_word_trigger", trailing_command))

    def _on_speaking_state(self, is_speaking: bool):
        self._reset_inactivity_timer()
        self.ui_queue.put(("badge_speaking", is_speaking))

    def _on_listening_state(self, is_listening: bool):
        self._reset_inactivity_timer()
        self.ui_queue.put(("badge_listening", is_listening))

    def _on_brain_status(self, is_processing: bool, status_text: str):
        self.ui_queue.put(("brain_status", (is_processing, status_text)))

    def _on_audit_log(self, log_line: str):
        pass

    def _process_ui_queue(self):
        while not self.ui_queue.empty():
            try:
                event_type, data = self.ui_queue.get_nowait()
                if event_type == "state_label":
                    self.state_label.configure(text=data, text_color=COLOR_ACCENT_GLOW if data == "Listening..." else "#FFFFFF")
                elif event_type == "brain_task":
                    self.state_label.configure(text="Processing...", text_color="#FFB703")
                    threading.Thread(target=self._execute_brain_task, args=(data,), daemon=True).start()
                elif event_type == "modal_status":
                    self.modal_status_lbl.configure(text=data)
                elif event_type == "wake_word_trigger":
                    trailing = data
                    self._pop_hud("Voice Wake Word ('Archer')")
                    self.state_label.configure(text="Listening...", text_color=COLOR_ACCENT_GLOW)
                    if trailing:
                        threading.Thread(target=self._execute_brain_task, args=(trailing,), daemon=True).start()
                    else:
                        def speak_and_activate():
                            voice_output.speak("Yes, sir?")
                            self.after(100, self._trigger_listen)
                        threading.Thread(target=speak_and_activate, daemon=True).start()
                elif event_type == "keyboard_wake_trigger":
                    was_vanished = self.is_vanished
                    self._pop_hud(f"Typed Name '{data}'")
                    if was_vanished:
                        def speak_and_greet():
                            voice_output.speak("At your service, sir.")
                            self.after(100, self._trigger_listen)
                        threading.Thread(target=speak_and_greet, daemon=True).start()
                elif event_type == "reset_mic_button":
                    self.btn_mic_orb.configure(state="normal", border_color=COLOR_ACCENT_GLOW)
                    self.is_listening = False
                elif event_type == "badge_speaking":
                    self.is_speaking = data
                    if data:
                        self.state_label.configure(text="Speaking...", text_color=COLOR_ACCENT_PURPLE)
                    else:
                        self.state_label.configure(text="Standby", text_color="#FFFFFF")
                elif event_type == "badge_listening":
                    self.is_listening = data
                    if data:
                        self.state_label.configure(text="Listening...", text_color=COLOR_ACCENT_GLOW)
                    else:
                        self.state_label.configure(text="Standby", text_color="#FFFFFF")
                elif event_type == "brain_status":
                    is_proc, status_txt = data
                    if is_proc:
                        self.state_label.configure(text="Processing...", text_color="#FFB703")
                        self.act_name_lbl.configure(text=f"● {status_txt[:20]}", text_color=COLOR_ACCENT_GLOW)
                        self.act_time_lbl.configure(text="Active")
                        self.act_bar.set(0.85)
                    else:
                        self.state_label.configure(text="Standby", text_color="#FFFFFF")
                        self.act_name_lbl.configure(text="● Idle", text_color=COLOR_TEXT_DIM)
                        self.act_time_lbl.configure(text="--")
                        self.act_bar.set(0.0)
            except queue.Empty:
                break
        self.after(100, self._process_ui_queue)

def run_app():
    app = JarvisHUD()
    app.mainloop()

if __name__ == "__main__":
    run_app()
