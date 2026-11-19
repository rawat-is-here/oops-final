"""
JARVIS Input Engine: Native Keyboard & Mouse Automation using pynput and pyperclip.
"""
import time
import ctypes
from typing import Optional
from pynput.keyboard import Controller as KeyboardController, Key
from pynput.mouse import Controller as MouseController, Button
import pyperclip
from jarvis.config.security_policy import security_manager, PermissionLevel
from jarvis.memory.audit_logger import audit_logger

class InputEngine:
    KEY_MAP = {
        "enter": Key.enter,
        "return": Key.enter,
        "tab": Key.tab,
        "space": Key.space,
        "backspace": Key.backspace,
        "delete": Key.delete,
        "esc": Key.esc,
        "escape": Key.esc,
        "ctrl": Key.ctrl,
        "control": Key.ctrl,
        "alt": Key.alt,
        "shift": Key.shift,
        "cmd": Key.cmd,
        "win": Key.cmd,
        "up": Key.up,
        "down": Key.down,
        "left": Key.left,
        "right": Key.right,
    }

    def __init__(self):
        self.keyboard = KeyboardController()
        self.mouse = MouseController()

    def type_text(self, text: str, fast: bool = True):
        """Type text. If fast is True, uses clipboard paste to avoid lag and preserve unicode."""
        security_manager.check_permission("type_text", PermissionLevel.NORMAL_CONTROL)
        if fast:
            pyperclip.copy(text)
            with self.keyboard.pressed(Key.ctrl):
                self.keyboard.press('v')
                self.keyboard.release('v')
            time.sleep(0.05)
        else:
            self.keyboard.type(text)
        audit_logger.log("type_text", PermissionLevel.NORMAL_CONTROL, "SUCCESS", details=f"Typed {len(text)} chars")

    def press_key(self, key_name: str):
        """Press and release a single key."""
        security_manager.check_permission("press_key", PermissionLevel.NORMAL_CONTROL, target=key_name)
        k = self.KEY_MAP.get(key_name.lower(), key_name)
        self.keyboard.press(k)
        time.sleep(0.05)
        self.keyboard.release(k)
        audit_logger.log("press_key", PermissionLevel.NORMAL_CONTROL, "SUCCESS", key_name)

    def hotkey(self, *keys: str):
        """Press a combination of keys simultaneously (e.g. 'ctrl', 't')."""
        security_manager.check_permission("hotkey", PermissionLevel.NORMAL_CONTROL, target="+".join(keys))
        resolved_keys = [self.KEY_MAP.get(k.lower(), k) for k in keys]
        for k in resolved_keys:
            self.keyboard.press(k)
        time.sleep(0.05)
        for k in reversed(resolved_keys):
            self.keyboard.release(k)
        audit_logger.log("hotkey", PermissionLevel.NORMAL_CONTROL, "SUCCESS", "+".join(keys))

    def move_mouse(self, x: int, y: int):
        """Move cursor to screen coordinates (x, y)."""
        security_manager.check_permission("move_mouse", PermissionLevel.NORMAL_CONTROL, target=f"{x},{y}")
        self.mouse.position = (int(x), int(y))

    def click_mouse(self, button: str = "left"):
        """Click mouse button ('left', 'right', 'middle')."""
        security_manager.check_permission("click_mouse", PermissionLevel.NORMAL_CONTROL, target=button)
        btn = Button.left if button.lower() == "left" else (Button.right if button.lower() == "right" else Button.middle)
        self.mouse.click(btn, 1)

    def click(self, x: Optional[int] = None, y: Optional[int] = None, button: str = "left"):
        """Move cursor to (x, y) if specified, and click mouse button."""
        if x is not None and y is not None:
            self.move_mouse(int(x), int(y))
            time.sleep(0.08)
            # Send hardware mouse event directly as well to bypass any pynput hook blocks
            try:
                ctypes.windll.user32.SetCursorPos(int(x), int(y))
                time.sleep(0.05)
                # MOUSEEVENTF_LEFTDOWN = 0x0002, MOUSEEVENTF_LEFTUP = 0x0004
                down_flag = 0x0002 if button == "left" else 0x0008
                up_flag = 0x0004 if button == "left" else 0x0010
                ctypes.windll.user32.mouse_event(down_flag, 0, 0, 0, 0)
                time.sleep(0.05)
                ctypes.windll.user32.mouse_event(up_flag, 0, 0, 0, 0)
                audit_logger.log("click", PermissionLevel.NORMAL_CONTROL, "SUCCESS", f"{x},{y}")
                return
            except Exception:
                pass
        self.click_mouse(button)
        audit_logger.log("click", PermissionLevel.NORMAL_CONTROL, "SUCCESS", f"{x},{y}" if x else button)

    def scroll(self, dx: int = 0, dy: int = -5, direction: str = "down", amount: int = 5) -> tuple[bool, str]:
        """
        Scrolls the active window smoothly using native Windows mouse wheel events.
        direction: 'down' or 'up'
        amount: number of notches to scroll (default 5, ~600 delta)
        """
        security_manager.check_permission("scroll_mouse", PermissionLevel.NORMAL_CONTROL)
        dir_low = str(direction).lower().strip()
        is_down = dir_low in ("down", "bottom", "next", "lower")
        sign = -1 if is_down else 1
        delta = sign * 120 * max(1, amount)

        try:
            import ctypes
            # MOUSEEVENTF_WHEEL = 0x0800
            ctypes.windll.user32.mouse_event(0x0800, 0, 0, delta, 0)
            dir_text = "down" if is_down else "up"
            audit_logger.log("scroll_mouse", PermissionLevel.NORMAL_CONTROL, "SUCCESS", details=f"Scrolled {dir_text} ({amount} notches)")
            return True, f"scrolled {dir_text}"
        except Exception:
            try:
                self.mouse.scroll(dx, sign * max(1, amount))
                dir_text = "down" if is_down else "up"
                audit_logger.log("scroll_mouse", PermissionLevel.NORMAL_CONTROL, "SUCCESS", details=f"Scrolled {dir_text}")
                return True, f"scrolled {dir_text}"
            except Exception as e2:
                audit_logger.log("scroll_mouse", PermissionLevel.NORMAL_CONTROL, "FAILED", details=str(e2))
                return False, f"failed to scroll: {e2}"

input_engine = InputEngine()
