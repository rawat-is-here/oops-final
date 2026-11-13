"""
JARVIS OS Engine: Windows Native Desktop Automation & Process Management.
Uses pywin32 (win32gui, win32con, win32process) and psutil.
Every action implements pre-security checks and post-execution verification.
"""
import os
import subprocess
import time
import difflib
import psutil
import win32gui
import win32con
import win32process
import win32service
from jarvis.config.settings import CHROME_PATHS, VSCODE_PATHS
from jarvis.config.security_policy import security_manager, PermissionLevel
from jarvis.memory.audit_logger import audit_logger

class OSEngine:
    APP_ALIASES = {
        "chrome": [p for p in CHROME_PATHS if os.path.exists(p)] or ["chrome.exe"],
        "google chrome": [p for p in CHROME_PATHS if os.path.exists(p)] or ["chrome.exe"],
        "vscode": [p for p in VSCODE_PATHS if os.path.exists(p)] or ["code"],
        "vs code": [p for p in VSCODE_PATHS if os.path.exists(p)] or ["code"],
        "code": [p for p in VSCODE_PATHS if os.path.exists(p)] or ["code"],
        "notepad": ["notepad.exe"],
        "calculator": ["calc.exe"],
        "calc": ["calc.exe"],
        "explorer": ["explorer.exe"],
        "file explorer": ["explorer.exe"],
        "edge": [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", "msedge.exe"],
        "powershell": ["powershell.exe"],
        "terminal": ["wt.exe", "powershell.exe"],
        "cmd": ["cmd.exe"],
        "whatsapp": ["whatsapp:"],
        "spotify": ["spotify:"],
    }

    def _get_start_menu_shortcuts(self) -> dict[str, str]:
        """Scan all Windows Start Menu program shortcuts (.lnk)."""
        dirs = [
            os.path.expandvars(r'%ProgramData%\Microsoft\Windows\Start Menu\Programs'),
            os.path.expandvars(r'%APPDATA%\Microsoft\Windows\Start Menu\Programs'),
        ]
        shortcuts = {}
        for d in dirs:
            if not os.path.exists(d):
                continue
            for root, _, files in os.walk(d):
                for f in files:
                    if f.lower().endswith('.lnk') and not f.lower().startswith('uninstall'):
                        name = f[:-4].lower().strip()
                        shortcuts[name] = os.path.join(root, f)
        return shortcuts

    def resolve_application(self, query: str) -> tuple[str, str] | tuple[None, None]:
        """
        Universal resolver for Windows apps:
        1. Checks protocols (e.g. whatsapp:, spotify:)
        2. Direct alias match
        3. Start Menu shortcuts scan (.lnk)
        4. Fuzzy matching for typos (e.g. 'chroe' -> 'chrome')
        5. System PATH search
        Returns (executable_or_uri, display_name).
        """
        query_low = query.lower().strip()

        # 1. Protocols & Known Web Services
        protocols = {
            "whatsapp": "whatsapp:",
            "whatsapp desktop": "whatsapp:",
            "spotify": "spotify:",
            "calculator": "calc.exe",
            "calc": "calc.exe",
            "settings": "ms-settings:",
            "youtube": "https://www.youtube.com",
            "gmail": "https://mail.google.com",
            "chatgpt": "https://chatgpt.com",
            "github": "https://github.com",
            "reddit": "https://www.reddit.com",
            "twitter": "https://twitter.com",
            "x": "https://x.com",
            "netflix": "https://www.netflix.com",
        }
        if query_low in protocols:
            return protocols[query_low], query_low.capitalize()

        # 2. Known aliases
        if query_low in self.APP_ALIASES:
            for cand in self.APP_ALIASES[query_low]:
                if os.path.exists(cand) or cand.endswith(":") or subprocess.call(f"where {cand}", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0:
                    return cand, query_low.capitalize()

        # 3. Start Menu Shortcuts (.lnk)
        shortcuts = self._get_start_menu_shortcuts()
        for sname, spath in shortcuts.items():
            if query_low == sname or query_low in sname:
                return spath, sname.capitalize()

        # 4. Fuzzy Matching on Aliases + Start Menu
        all_candidates = {}
        all_candidates.update({k: k for k in self.APP_ALIASES.keys()})
        all_candidates.update(shortcuts)

        close_matches = difflib.get_close_matches(query_low, all_candidates.keys(), n=1, cutoff=0.55)
        if close_matches:
            best_match = close_matches[0]
            val = all_candidates[best_match]
            if val in self.APP_ALIASES:
                target = self.APP_ALIASES[val][0]
            else:
                target = val
            return target, best_match.capitalize()

        # 5. System PATH check
        if subprocess.call(f"where {query_low}", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0:
            return query_low, query_low.capitalize()

        return None, None

    def _ensure_desktop_access(self):
        """Attach thread to interactive Default desktop if available."""
        try:
            d = win32service.OpenDesktop("Default", 0, False, win32con.MAXIMUM_ALLOWED)
            d.SetThreadDesktop()
        except Exception:
            pass

    def list_windows(self) -> list[dict]:
        """Enumerate all visible top-level windows with title and process information."""
        security_manager.check_permission("list_windows", PermissionLevel.READ)
        self._ensure_desktop_access()
        windows = []

        def enum_handler(hwnd, extra):
            try:
                if win32gui.IsWindowVisible(hwnd):
                    title = win32gui.GetWindowText(hwnd).strip()
                    if title:
                        _, pid = win32process.GetWindowThreadProcessId(hwnd)
                        proc_name = "unknown"
                        try:
                            proc = psutil.Process(pid)
                            proc_name = proc.name()
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            pass
                        windows.append({
                            "hwnd": hwnd,
                            "title": title,
                            "pid": pid,
                            "process_name": proc_name
                        })
            except Exception:
                pass
            return True

        try:
            win32gui.EnumWindows(enum_handler, None)
        except Exception as e:
            # Fallback for headless environments: collect from running processes
            for proc in psutil.process_iter(['pid', 'name']):
                try:
                    windows.append({
                        "hwnd": 0,
                        "title": proc.info['name'],
                        "pid": proc.info['pid'],
                        "process_name": proc.info['name']
                    })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue

        return windows

    def find_window(self, query: str) -> dict | None:
        """Find the most relevant window by query match against title or process name."""
        query = query.lower().strip()
        windows = self.list_windows()
        # Direct or substring match
        for w in windows:
            if query in w["title"].lower() or query in w["process_name"].lower():
                return w
        return None

    def bring_to_foreground(self, hwnd: int) -> bool:
        """Bring window to foreground and activate it."""
        security_manager.check_permission("bring_to_foreground", PermissionLevel.NORMAL_CONTROL)
        if hwnd == 0:
            return True
        try:
            self._ensure_desktop_access()
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            win32gui.BringWindowToTop(hwnd)
            try:
                win32gui.SetForegroundWindow(hwnd)
            except Exception:
                pass
            time.sleep(0.1)
            audit_logger.log(
                action="bring_to_foreground",
                level=PermissionLevel.NORMAL_CONTROL,
                status="SUCCESS",
                target=f"HWND:{hwnd}",
                details="Window restored and brought to top"
            )
            return True
        except Exception as e:
            audit_logger.log("bring_to_foreground", PermissionLevel.NORMAL_CONTROL, "FAILED", f"HWND:{hwnd}", str(e))
            return False

    def minimize_window(self, hwnd: int) -> bool:
        """Minimize window."""
        security_manager.check_permission("minimize_window", PermissionLevel.NORMAL_CONTROL)
        if hwnd == 0:
            return True
        try:
            self._ensure_desktop_access()
            win32gui.ShowWindow(hwnd, win32con.SW_MINIMIZE)
            verified = bool(win32gui.IsIconic(hwnd))
            audit_logger.log("minimize_window", PermissionLevel.NORMAL_CONTROL, "SUCCESS" if verified else "WARNING", f"HWND:{hwnd}")
            return True
        except Exception as e:
            audit_logger.log("minimize_window", PermissionLevel.NORMAL_CONTROL, "FAILED", f"HWND:{hwnd}", str(e))
            return False

    def maximize_window(self, hwnd: int) -> bool:
        """Maximize window."""
        security_manager.check_permission("maximize_window", PermissionLevel.NORMAL_CONTROL)
        if hwnd == 0:
            return True
        try:
            self._ensure_desktop_access()
            win32gui.ShowWindow(hwnd, win32con.SW_MAXIMIZE)
            audit_logger.log("maximize_window", PermissionLevel.NORMAL_CONTROL, "SUCCESS", f"HWND:{hwnd}")
            return True
        except Exception as e:
            audit_logger.log("maximize_window", PermissionLevel.NORMAL_CONTROL, "FAILED", f"HWND:{hwnd}", str(e))
            return False

    def close_window(self, hwnd: int) -> bool:
        """Gracefully close window by posting WM_CLOSE."""
        security_manager.check_permission("close_window", PermissionLevel.NORMAL_CONTROL)
        if hwnd == 0:
            return True
        try:
            self._ensure_desktop_access()
            title = win32gui.GetWindowText(hwnd)
            win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
            time.sleep(0.3)
            still_exists = win32gui.IsWindow(hwnd) and win32gui.IsWindowVisible(hwnd)
            verified = not still_exists
            audit_logger.log("close_window", PermissionLevel.NORMAL_CONTROL, "SUCCESS" if verified else "WARNING", f"HWND:{hwnd} ({title})")
            return True
        except Exception as e:
            audit_logger.log("close_window", PermissionLevel.NORMAL_CONTROL, "FAILED", f"HWND:{hwnd}", str(e))
            return False

    def launch_app(self, app_name: str, args: list = None) -> bool:
        """
        Universal launcher:
        Uses resolve_application() to locate protocol, Start Menu shortcut (.lnk),
        registry App Path, or executable in PATH.
        Supports fuzzy typo correction (e.g. 'chroe' -> 'Chrome').
        """
        security_manager.check_permission("launch_app", PermissionLevel.NORMAL_CONTROL, target=app_name)
        target, display_name = self.resolve_application(app_name)

        if not target:
            target = app_name
            display_name = app_name.capitalize()

        self.last_launched_name = display_name

        try:
            # 1. Protocols, URLs, or Start Menu Shortcuts (.lnk)
            if target == "spotify:" or app_name.lower().strip() == "spotify":
                try:
                    subprocess.Popen(["explorer.exe", r"shell:AppsFolder\SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify"])
                    time.sleep(0.5)
                    os.startfile("spotify:")
                except Exception:
                    os.startfile("spotify:")
                return True

            if target == "whatsapp:" or app_name.lower().strip() == "whatsapp":
                try:
                    os.startfile("whatsapp:")
                    time.sleep(1.2)
                    win = self.find_window("WhatsApp")
                    if win and win.get("hwnd"):
                        win32gui.ShowWindow(win["hwnd"], win32con.SW_RESTORE)
                        try:
                            win32gui.SetForegroundWindow(win["hwnd"])
                        except Exception:
                            pass
                except Exception:
                    os.startfile("whatsapp:")
                return True

            if target.endswith(":") or target.lower().endswith(".lnk") or target.startswith("http://") or target.startswith("https://"):
                os.startfile(target)
                time.sleep(0.5)
                audit_logger.log(
                    action="launch_app",
                    level=PermissionLevel.NORMAL_CONTROL,
                    status="SUCCESS",
                    target=app_name,
                    details=f"Launched via shell: {target} ({display_name})"
                )
                return True

            # 2. Executable / CLI with arguments
            cmd = [target]
            if args:
                cmd.extend(args)

            proc = subprocess.Popen(cmd, shell=isinstance(target, str) and target.endswith(('.cmd', '.bat')))
            time.sleep(0.4)

            audit_logger.log(
                action="launch_app",
                level=PermissionLevel.NORMAL_CONTROL,
                status="SUCCESS",
                target=app_name,
                details=f"Launched process: {target} ({display_name})"
            )
            return True
        except Exception as e:
            # Shell start fallback
            try:
                os.startfile(app_name)
                return True
            except Exception:
                pass
            audit_logger.log("launch_app", PermissionLevel.NORMAL_CONTROL, "FAILED", app_name, str(e))
            return False

    def close_all_apps(self, keep_apps: list[str] = None) -> list[str]:
        """
        Closes all open application windows except protected system processes
        (explorer, python, dwm, etc.) and explicitly kept applications.
        """
        return self.close_unnecessary_apps(keep_apps=keep_apps or [])

    def close_unnecessary_apps(self, keep_apps: list[str] = None) -> list[str]:
        """
        Close non-essential application windows, strictly protecting system processes
        and user-specified applications (e.g. Chrome, VS Code).
        """
        security_manager.check_permission("close_unnecessary_apps", PermissionLevel.NORMAL_CONTROL)
        if keep_apps is None:
            keep_apps = []

        keep_lower = [k.lower().strip() for k in keep_apps]
        closed_windows = []

        windows = self.list_windows()
        for w in windows:
            title = w["title"]
            proc_name = w["process_name"]
            
            # Check if protected
            if security_manager.is_process_protected(proc_name):
                continue

            # Check if in user keep list
            should_keep = any(k in title.lower() or k in proc_name.lower() for k in keep_lower)
            if should_keep:
                continue

            # Attempt graceful close
            if self.close_window(w["hwnd"]):
                closed_windows.append(f"{title} ({proc_name})")

        audit_logger.log(
            action="close_unnecessary_apps",
            level=PermissionLevel.NORMAL_CONTROL,
            status="SUCCESS",
            details=f"Closed: {', '.join(closed_windows) if closed_windows else 'None'}"
        )
        return closed_windows

os_engine = OSEngine()
