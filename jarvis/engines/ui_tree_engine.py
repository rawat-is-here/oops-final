"""
JARVIS Window UI View Tree Engine: Semantic Screen Perception Without Heavy Computer Vision Models.
Inspects native Windows applications, dialogs, and controls via dual-layer Windows UIAutomation (UIA)
and Win32/MSAA hierarchy. Allows the cognitive agent to "see", read, click, and interact with desktop
controls without requiring a slow/expensive Vision-Language Model.
Adheres strictly to C++ OOP abstraction patterns.
"""
import abc
import os
import re
import time
from typing import Any, Dict, List, Optional, Tuple
import win32con
import win32gui
import win32process
import win32service
import psutil

from jarvis.config.security_policy import security_manager, PermissionLevel
from jarvis.memory.audit_logger import audit_logger
from jarvis.engines.os_engine import os_engine
from jarvis.engines.input_engine import input_engine

# Attach thread to interactive Windows desktop BEFORE initializing COM / uiautomation
try:
    _d = win32service.OpenDesktop("Default", 0, False, win32con.MAXIMUM_ALLOWED)
    _d.SetThreadDesktop()
except Exception:
    pass

try:
    import uiautomation as auto
    _UIA_AVAILABLE = True
except ImportError:
    auto = None
    _UIA_AVAILABLE = False


# ============================================================================
# C++ OOP ARCHITECTURE: UI TREE ENGINE INTERFACE
# ============================================================================

class IUITreeEngine(abc.ABC):
    """Pure virtual interface for Windows Desktop UI Tree inspection and interaction."""

    @abc.abstractmethod
    def get_window_tree(self, window_query: str = "active", max_depth: int = 3, max_elements: int = 60) -> dict:
        """Inspect and return hierarchical UI control tree of target window."""
        pass

    @abc.abstractmethod
    def read_window_content(self, window_query: str = "active") -> str:
        """Extract and consolidate visible text content from target window."""
        pass

    @abc.abstractmethod
    def find_element(self, query: str, control_type: str = None, window_query: str = "active") -> Optional[dict]:
        """Locate a specific interactable element by name or automation ID."""
        pass

    @abc.abstractmethod
    def click_element(self, query: str, control_type: str = None, window_query: str = "active") -> Tuple[bool, str]:
        """Click a UI element located via semantic tree search."""
        pass

    @abc.abstractmethod
    def type_into_element(self, query: str, text: str, clear_first: bool = True, window_query: str = "active") -> Tuple[bool, str]:
        """Focus a UI input field, optionally wipe stale text, and type new content."""
        pass


# ============================================================================
# WINDOWS DUAL-LAYER UI TREE ENGINE IMPLEMENTATION
# ============================================================================

class WindowsUITreeEngine(IUITreeEngine):
    """
    Dual-layer Desktop UI Perception Engine:
    Layer 1: Windows UIAutomation (modern WinUI 3, UWP, WPF, Electron, Chromium).
    Layer 2: Win32 native control tree fallback (dialogs, WinForms, classic Win32 controls).
    """

    def __init__(self):
        self._uia_available = _UIA_AVAILABLE
        self._auto = auto

    def _ensure_desktop_access(self):
        """Attaches current thread to interactive Default desktop."""
        try:
            d = win32service.OpenDesktop("Default", 0, False, win32con.MAXIMUM_ALLOWED)
            d.SetThreadDesktop()
        except Exception:
            pass

    def get_target_control(self, query: str = "active"):
        """
        Locates the UIAutomation control corresponding to target window or desktop.
        Restores window if minimized.
        """
        self._ensure_desktop_access()
        if not self._uia_available:
            return None

        q = (query or "active").strip().lower()

        # Desktop root
        if q in ("desktop", "desktop 1", "screen", "all", "display"):
            return self._auto.GetRootControl()

        # Active foreground window
        if q in ("active", "current", "foreground", "this"):
            try:
                hwnd = win32gui.GetForegroundWindow()
                if hwnd:
                    for win in self._auto.GetRootControl().GetChildren():
                        if win.NativeWindowHandle == hwnd:
                            w_name = win.Name.strip().lower()
                            # If foreground window is the user's actual app (not R-CHER HUD or desktop shell)
                            if not any(s in w_name for s in ("taskbar", "program manager", "desktop 1", "r-cher", "archer", "launching r-cher", "debug console")):
                                return win
            except Exception:
                pass

            # Smart fallback if no user app is actively focused or if HUD is focused: pick top-most user window
            try:
                for w in os_engine.list_windows():
                    w_title = w.get("title", "").strip().lower()
                    p_name = w.get("process_name", "").strip().lower()
                    if w_title and not any(s in w_title for s in (
                        "taskbar", "program manager", "desktop 1", "windows input experience",
                        "r-cher", "archer hud", "archer", "launching r-cher", "debug console", "c++ project code analysis"
                    )) and not any(s in p_name for s in ("python", "windowsterminal", "cmd")):
                        hwnd = w.get("hwnd")
                        if hwnd:
                            try:
                                ctrl = self._auto.ControlFromHandle(hwnd)
                                if ctrl:
                                    return ctrl
                            except Exception:
                                pass
            except Exception:
                pass

            try:
                for win in self._auto.GetRootControl().GetChildren():
                    w_name = win.Name.strip().lower()
                    if w_name and not any(s in w_name for s in (
                        "taskbar", "program manager", "desktop 1", "windows input experience",
                        "r-cher", "archer hud", "archer", "launching r-cher", "debug console", "c++ project code analysis"
                    )):
                        return win
                for win in self._auto.GetRootControl().GetChildren():
                    if "program manager" in win.Name.lower():
                        return win
            except Exception:
                pass
            return self._auto.GetRootControl()

        # Special handling for hybrid WebView2 / Chromium apps like WhatsApp
        if "whatsapp" in q:
            try:
                for w in os_engine.list_windows():
                    pname = w.get("process_name", "").lower()
                    title = w.get("title", "").lower()
                    if "whatsapp" in title and "msedge" in pname:
                        hwnd = w.get("hwnd")
                        if hwnd:
                            ctrl = self._auto.ControlFromHandle(hwnd)
                            if ctrl:
                                return ctrl
            except Exception:
                pass

        # Scan top-level windows from UIA root
        try:
            top_windows = self._auto.GetRootControl().GetChildren()
            # 1. Substring match on window title
            for win in top_windows:
                name_low = win.Name.lower()
                if q in name_low:
                    hwnd = win.NativeWindowHandle
                    if hwnd:
                        try:
                            rect = win32gui.GetWindowRect(hwnd)
                            if rect[0] < -1000 or rect[1] < -1000:
                                win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
                                time.sleep(0.15)
                                win32gui.SetForegroundWindow(hwnd)
                                time.sleep(0.15)
                        except Exception:
                            pass
                    return win

            # 2. Match via process name
            for win in top_windows:
                hwnd = win.NativeWindowHandle
                if hwnd:
                    try:
                        _, pid = win32process.GetWindowThreadProcessId(hwnd)
                        pname = psutil.Process(pid).name().lower()
                        if q in pname or q in pname.replace(".exe", ""):
                            return win
                    except Exception:
                        pass
        except Exception:
            pass

        # 3. Fallback: match via os_engine.list_windows
        try:
            for w in os_engine.list_windows():
                title_low = w.get("title", "").lower()
                proc_low = w.get("process_name", "").lower()
                if q in title_low or q in proc_low:
                    hwnd = w.get("hwnd")
                    if hwnd:
                        ctrl = self._auto.ControlFromHandle(hwnd)
                        if ctrl:
                            return ctrl
        except Exception:
            pass

        return None

    def get_window_tree(self, window_query: str = "active", max_depth: int = 3, max_elements: int = 60) -> dict:
        """
        Extracts structured UI tree and generates a compact ASCII visualization for the LLM.
        """
        security_manager.check_permission("get_window_ui_tree", PermissionLevel.READ)
        self._ensure_desktop_access()

        ctrl = self.get_target_control(window_query)
        if not ctrl:
            # Fallback check via os_engine.find_window
            win_meta = os_engine.find_window(window_query)
            if win_meta and win_meta.get("hwnd"):
                hwnd = win_meta["hwnd"]
                try:
                    ctrl = self._auto.ControlFromHandle(hwnd)
                except Exception:
                    ctrl = None

        if not ctrl:
            return {
                "success": False,
                "error": f"Target window '{window_query}' not found or no active window focused.",
                "elements": [],
                "tree_view": f"No active window found matching '{window_query}'."
            }

        title = ctrl.Name or window_query
        hwnd = ctrl.NativeWindowHandle
        pid = 0
        pname = "unknown"
        if hwnd:
            try:
                _, pid = win32process.GetWindowThreadProcessId(hwnd)
                pname = psutil.Process(pid).name()
            except Exception:
                pass

        elements = []

        # ── 1. Layer 1: Windows UIAutomation Walk ────────────────────────────
        if self._uia_available and ctrl:
            try:
                count = 0
                for child, depth in self._auto.WalkControl(ctrl, maxDepth=max_depth):
                    if count >= max_elements:
                        break
                    try:
                        c_name = child.Name.strip() if child.Name else ""
                        c_type = child.ControlTypeName or "Control"
                        c_id = getattr(child, "AutomationId", "") or ""
                        rect = child.BoundingRectangle

                        # Skip empty anonymous layout panels
                        if not c_name and not c_id and c_type in ("PaneControl", "GroupControl", "CustomControl"):
                            continue

                        w = rect.right - rect.left if rect else 0
                        h = rect.bottom - rect.top if rect else 0
                        if w <= 0 or h <= 0:
                            continue

                        cx = (rect.left + rect.right) // 2
                        cy = (rect.top + rect.bottom) // 2

                        clean_type = c_type.replace("Control", "")
                        is_interactable = clean_type in (
                            "Button", "Edit", "SplitButton", "MenuItem", "ListItem",
                            "CheckBox", "Hyperlink", "TabItem", "RadioButton", "ComboBox"
                        )

                        elements.append({
                            "name": c_name or c_id or clean_type,
                            "control_type": clean_type,
                            "automation_id": c_id,
                            "center": [cx, cy],
                            "bounds": [rect.left, rect.top, rect.right, rect.bottom],
                            "depth": depth,
                            "is_enabled": getattr(child, "IsEnabled", True),
                            "interactable": is_interactable
                        })
                        count += 1
                    except Exception:
                        continue
            except Exception as uia_err:
                print(f"[UITreeEngine UIA Warning: {uia_err}]")

        # ── 2. Layer 2: Win32 Fallback if UIA was blank ──────────────────────
        if not elements and hwnd:
            children = []
            def enum_cb(ch, _):
                children.append(ch)
                return True
            try:
                win32gui.EnumChildWindows(hwnd, enum_cb, None)
            except Exception:
                pass

            for c in children[:max_elements]:
                try:
                    if win32gui.IsWindowVisible(c):
                        rect = win32gui.GetWindowRect(c)
                        w = rect[2] - rect[0]
                        h = rect[3] - rect[1]
                        if w > 0 and h > 0:
                            c_text = win32gui.GetWindowText(c).strip()
                            c_class = win32gui.GetClassName(c)
                            cx = (rect[0] + rect[2]) // 2
                            cy = (rect[1] + rect[3]) // 2

                            elements.append({
                                "name": c_text or c_class,
                                "control_type": c_class,
                                "automation_id": "",
                                "center": [cx, cy],
                                "bounds": [rect[0], rect[1], rect[2], rect[3]],
                                "depth": 1,
                                "is_enabled": True,
                                "interactable": any(t in c_class.lower() for t in ("button", "edit", "list", "combo", "item", "link"))
                            })
                except Exception:
                    continue

        # Format compact ASCII tree visualization for the LLM
        tree_lines = [f"[Window: '{title}' (Process: {pname}, PID: {pid}) ({len(elements)} elements)]"]
        for el in elements:
            indent = "  " * el.get("depth", 1)
            ctype = el["control_type"]
            cname = el["name"]
            cx, cy = el["center"]
            flag = " [Clickable]" if el.get("interactable") else ""
            tree_lines.append(f"{indent}├── [{ctype}: {cname!r} @ ({cx}, {cy})]{flag}")

        tree_str = "\n".join(tree_lines)
        return {
            "success": True,
            "window": title,
            "process": pname,
            "total_elements": len(elements),
            "elements": elements,
            "tree_view": tree_str
        }

    def read_window_content(self, window_query: str = "active") -> str:
        """
        Consolidates visible text and labels from target window into a clear transcript.
        Answers queries like 'read what is on the screen' without heavy OCR models.
        """
        res = self.get_window_tree(window_query, max_depth=4, max_elements=80)
        if not res.get("success"):
            return res.get("error", "No active window found to read.")

        elements = res.get("elements", [])
        text_lines = []
        seen = set()

        for el in elements:
            name = el.get("name", "").strip()
            if name and name not in seen:
                if not name.startswith("Windows.UI") and not name.startswith("DirectUI"):
                    seen.add(name)
                    text_lines.append(f"• {name}")

        if not text_lines:
            return f"Window '{res.get('window')}' is open, but no readable text controls were exposed, sir."

        header = f"Visible content on '{res.get('window')}' ({res.get('process')}):\n"
        return header + "\n".join(text_lines)

    def find_element(self, query: str, control_type: str = None, window_query: str = "active") -> Optional[dict]:
        """
        Searches the window tree for a specific element matching query and optional control type.
        """
        depth = 16 if any(k in window_query.lower() for k in ("whatsapp", "chrome", "edge", "spotify", "electron", "web")) else 8
        tree_res = self.get_window_tree(window_query, max_depth=depth, max_elements=300)
        if not tree_res.get("success"):
            return None

        q_clean = query.strip().lower()
        candidates = tree_res.get("elements", [])

        # Filter by control type if specified
        if control_type:
            ct_clean = control_type.strip().lower().replace("control", "")
            candidates = [c for c in candidates if ct_clean in c.get("control_type", "").lower()]

        # 1. Exact match
        for c in candidates:
            if c.get("name", "").lower() == q_clean or c.get("automation_id", "").lower() == q_clean:
                return c

        # 2. Substring match
        for c in candidates:
            if q_clean in c.get("name", "").lower() or q_clean in c.get("automation_id", "").lower():
                return c

        return None

    def click_element(self, query: str, control_type: str = None, window_query: str = "active") -> Tuple[bool, str]:
        """
        Locates a UI element and clicks it.
        """
        security_manager.check_permission("click_ui_element", PermissionLevel.NORMAL_CONTROL, target=query)
        el = self.find_element(query, control_type=control_type, window_query=window_query)
        if not el:
            return False, f"Could not find UI element '{query}' on active window."

        cx, cy = el["center"]
        name = el["name"]
        ctype = el["control_type"]

        # 1. Try UIA direct invoke if available
        clicked = False
        if self._uia_available:
            try:
                ctrl = self._auto.ControlFromPoint(cx, cy)
                if ctrl:
                    if hasattr(ctrl, "Click"):
                        ctrl.Click(simulateMove=False)
                        clicked = True
                    elif hasattr(ctrl, "Invoke"):
                        ctrl.Invoke()
                        clicked = True
            except Exception:
                clicked = False

        # 2. Fallback: Hardware simulated mouse click at element center coordinates
        if not clicked:
            input_engine.click(cx, cy)

        audit_logger.log(
            action="click_ui_element",
            level=PermissionLevel.NORMAL_CONTROL,
            status="SUCCESS",
            target=f"{ctype}: {name} @ ({cx}, {cy})"
        )
        return True, f"clicked [{ctype}: '{name}'] at coordinates ({cx}, {cy}), sir."

    def type_into_element(self, query: str, text: str, clear_first: bool = True, window_query: str = "active") -> Tuple[bool, str]:
        """
        Focuses a UI input/edit field and types the provided text.
        """
        security_manager.check_permission("type_into_ui_element", PermissionLevel.NORMAL_CONTROL, target=query)
        el = self.find_element(query, control_type="Edit", window_query=window_query)
        if not el:
            el = self.find_element(query, window_query=window_query)

        if not el:
            return False, f"Could not find input element '{query}' on active window."

        cx, cy = el["center"]
        input_engine.click(cx, cy)
        time.sleep(0.15)

        if clear_first:
            input_engine.hotkey("ctrl", "a")
            time.sleep(0.1)
            input_engine.press_key("backspace")
            time.sleep(0.1)

        input_engine.type_text(text)
        audit_logger.log(
            action="type_into_ui_element",
            level=PermissionLevel.NORMAL_CONTROL,
            status="SUCCESS",
            target=f"Typed '{text}' into {el['name']}"
        )
        return True, f"typed '{text}' into [{el['control_type']}: '{el['name']}'], sir."


# Global Singleton Instance
ui_tree_engine = WindowsUITreeEngine()
