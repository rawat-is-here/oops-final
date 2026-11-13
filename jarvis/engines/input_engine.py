"""
JARVIS Input Engine: Native Keyboard & Mouse Automation using pynput and pyperclip.
"""
import time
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
        self.mouse.position = (x, y)

    def click_mouse(self, button: str = "left"):
        """Click mouse button ('left', 'right', 'middle')."""
        security_manager.check_permission("click_mouse", PermissionLevel.NORMAL_CONTROL, target=button)
        btn = Button.left if button.lower() == "left" else (Button.right if button.lower() == "right" else Button.middle)
        self.mouse.click(btn, 1)

    def scroll(self, dx: int, dy: int):
        """Scroll mouse wheel horizontally and vertically."""
        security_manager.check_permission("scroll_mouse", PermissionLevel.NORMAL_CONTROL)
        self.mouse.scroll(dx, dy)

input_engine = InputEngine()
