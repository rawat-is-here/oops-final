"""
R-CHER Transparent Neural Splash Screen:
Displays the official R-CHER logo (R emblem and R-CHER wordmark) with a 100%
transparent background floating in the center of the desktop.
Features exactly 2 clean solid purple dots moving along the borders of the 'R'
with zero outer glazing, glow balls, or trailing lines.
Runs for 5 seconds before revealing the main interface.
"""
import os
import json
import time
import customtkinter as ctk
import tkinter as tk
from PIL import Image, ImageTk

COLOR_TRANSPARENT = "#000001"
COLOR_PURPLE_DOT = "#A855F7"  # Clean, vivid HUD purple

class RcherSplashScreen(ctk.CTkToplevel):
    def __init__(self, master=None, on_complete=None, duration_seconds: float = 5.0,
                 r_target_x: int = 938, r_target_y: int = 596):
        super().__init__(master)

        self.on_complete = on_complete
        self.duration_seconds = float(duration_seconds)
        self.r_target_x = r_target_x
        self.r_target_y = r_target_y
        self.start_time = time.time()
        self.phase = 0.0

        # Window Geometry & Complete Desktop Transparency
        self.width = 360
        self.height = 360

        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-transparentcolor", COLOR_TRANSPARENT)
        self.configure(fg_color=COLOR_TRANSPARENT)

        # Precise Desktop Positioning: Center of R placed at (938, 596)
        # Inside the 360x360 canvas, the R contour bounds are X:[105, 262] and Y:[43, 241],
        # placing the optical center of R at local offset (184, 142).
        self.update_idletasks()
        r_local_center_x = 184
        r_local_center_y = 142
        pos_x = self.r_target_x - r_local_center_x  # 938 - 184 = 754
        pos_y = self.r_target_y - r_local_center_y  # 596 - 142 = 454
        self.geometry(f"{self.width}x{self.height}+{pos_x}+{pos_y}")

        # Set Window / Taskbar Icon
        assets_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "assets"))
        ico_path = os.path.join(assets_dir, "rcher.ico")
        if os.path.exists(ico_path):
            try:
                self.iconbitmap(ico_path)
            except Exception:
                pass

        # Load normalized R perimeter contour points (360 points along the border of R)
        coords_path = os.path.join(assets_dir, "splash_r_contour.json")
        self.contour_points = []
        if os.path.exists(coords_path):
            try:
                with open(coords_path, "r") as f:
                    self.contour_points = json.load(f)
            except Exception:
                self.contour_points = []

        # Load the Transparent Logo Image (Chroma-keyed to #000001)
        self.logo_photo = None
        img_path = os.path.join(assets_dir, "splash_chroma_full.png")
        if os.path.exists(img_path):
            try:
                raw_img = Image.open(img_path).resize((self.width, self.height), Image.Resampling.LANCZOS)
                self.logo_photo = ImageTk.PhotoImage(raw_img)
            except Exception as e:
                print(f"[Splash Image Load] {e}")

        # Master Drawing Canvas with transparent chroma-key background
        self.canvas = tk.Canvas(
            self,
            width=self.width,
            height=self.height,
            bg=COLOR_TRANSPARENT,
            highlightthickness=0
        )
        self.canvas.pack(fill="both", expand=True)

        # Draw the Transparent Logo (R + R-CHER)
        if self.logo_photo:
            self.canvas.create_image(
                self.width // 2,
                self.height // 2,
                image=self.logo_photo,
                tags="transparent_logo"
            )

        # Start 50 FPS 2-Purple-Dot Animation Loop
        self._animate_dots()

    def _animate_dots(self):
        """Animates exactly 2 clean solid purple dots along the borders of the R without glaze or trails."""
        now = time.time()
        elapsed = now - self.start_time

        # Conclude at exactly 5.0 seconds
        if elapsed >= self.duration_seconds:
            self._finish_and_transition()
            return

        # Clear previous frame's purple dots
        self.canvas.delete("purple_dot")

        num_coords = len(self.contour_points)
        if num_coords > 0:
            # Advance phase smoothly around the continuous loop
            self.phase = (self.phase + 1.8) % num_coords

            # Exactly 2 clean purple dots, diametrically opposite
            dot_offsets = [0, num_coords // 2]
            dot_radius = 3.5  # Crisp, solid dot size (no outer glow balls or glaze)

            for offset in dot_offsets:
                idx = int((self.phase + offset) % num_coords)
                px, py = self.contour_points[idx]

                # Draw pure, solid purple dot
                self.canvas.create_oval(
                    px - dot_radius, py - dot_radius,
                    px + dot_radius, py + dot_radius,
                    fill=COLOR_PURPLE_DOT,
                    outline="",
                    tags="purple_dot"
                )

        # Refresh at 20ms (~50 FPS)
        self.after(20, self._animate_dots)

    def _finish_and_transition(self):
        """Cleanly destroys the splash window and reveals the main R-CHER interface."""
        try:
            self.destroy()
        except Exception:
            pass

        if self.on_complete and callable(self.on_complete):
            try:
                self.on_complete()
            except Exception as e:
                print(f"[Splash Transition Error] {e}")
