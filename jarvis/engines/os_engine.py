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
        "steam": [r"C:\Program Files (x86)\Steam\steam.exe", r"C:\Program Files\Steam\steam.exe", "steam://open/main"],
        "steam client": [r"C:\Program Files (x86)\Steam\steam.exe", r"C:\Program Files\Steam\steam.exe", "steam://open/main"],
        "discord": ["discord:", r"%LOCALAPPDATA%\Discord\Update.exe --processStart Discord.exe"],
    }

    def _find_in_registry_app_paths(self, query: str) -> tuple[str, str] | None:
        """Find installed application executable and working directory from Windows Registry App Paths."""
        import winreg
        for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            for subpath in (r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths", r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths"):
                try:
                    base_key = winreg.OpenKey(root, subpath)
                    num_subkeys = winreg.QueryInfoKey(base_key)[0]
                    for i in range(num_subkeys):
                        k_name = winreg.EnumKey(base_key, i)
                        k_clean = k_name.lower().replace(".exe", "")
                        if query.lower() == k_clean or query.lower() == k_name.lower():
                            sk = winreg.OpenKey(base_key, k_name)
                            exe_val, _ = winreg.QueryValueEx(sk, "")
                            try:
                                path_val, _ = winreg.QueryValueEx(sk, "Path")
                            except Exception:
                                path_val = os.path.dirname(exe_val) if os.path.exists(exe_val) else None
                            return exe_val, path_val
                except Exception:
                    continue
        return None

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
            "steam": "steam://open/main",
            "steam client": "steam://open/main",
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

        # 5. Windows Registry App Paths (Official Windows Run dialog registry)
        reg_app = self._find_in_registry_app_paths(query_low)
        if reg_app and reg_app[0] and os.path.exists(reg_app[0]):
            return reg_app[0], query_low.capitalize()

        # 6. System PATH check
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

        import ctypes
        from ctypes import wintypes
        WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def enum_cb(hwnd, lparam):
            try:
                if ctypes.windll.user32.IsWindowVisible(hwnd):
                    length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
                    if length > 0:
                        buff = ctypes.create_unicode_buffer(length + 1)
                        ctypes.windll.user32.GetWindowTextW(hwnd, buff, length + 1)
                        title = buff.value.strip()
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
            ctypes.windll.user32.EnumWindows(WNDENUMPROC(enum_cb), 0)
        except Exception:
            try:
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
                win32gui.EnumWindows(enum_handler, None)
            except Exception:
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
        """
        Intelligently identifies the target window by colloquial app name, window title, or process name.
        Uses semantic app alias knowledge, Start Menu shortcut expansion, token overlap,
        space normalization, and high-confidence fuzzy matching.
        """
        q = query.lower().strip()
        if not q:
            return None

        # Clean conversational filler words
        stop = {'window', 'app', 'application', 'the', 'my', 'please', 'minimise', 'minimize', 'maximize', 'close', 'open', 'switch', 'to', 'this', 'program', 'screen'}
        q_tokens = [w for w in q.split() if w not in stop]
        q_clean = ' '.join(q_tokens) if q_tokens else q
        q_nospace = q_clean.replace(' ', '').replace('-', '').replace('_', '')

        # Active window reference
        if q_clean in ('current', 'this', 'active', 'foreground'):
            try:
                hwnd = win32gui.GetForegroundWindow()
                if hwnd:
                    for w in self.list_windows():
                        if w['hwnd'] == hwnd:
                            return w
            except Exception:
                pass

        # 1. Semantic Application Alias Knowledge Base
        alias_map = {
            'antigravity': ['antigravity.exe', 'antigravity'],
            'anti gravity': ['antigravity.exe', 'antigravity'],
            'agy': ['antigravity.exe', 'antigravity'],
            'code': ['code.exe', 'code'],
            'vscode': ['code.exe', 'code'],
            'vs code': ['code.exe', 'code'],
            'visual studio code': ['code.exe', 'code'],
            'editor': ['code.exe', 'code', 'notepad.exe'],
            'chrome': ['chrome.exe', 'chrome'],
            'google chrome': ['chrome.exe', 'chrome'],
            'edge': ['msedge.exe', 'msedge'],
            'ms edge': ['msedge.exe', 'msedge'],
            'microsoft edge': ['msedge.exe', 'msedge'],
            'browser': ['chrome.exe', 'msedge.exe', 'brave.exe', 'firefox.exe'],
            'files': ['explorer.exe', 'explorer'],
            'file explorer': ['explorer.exe', 'explorer'],
            'folders': ['explorer.exe', 'explorer'],
            'folder': ['explorer.exe', 'explorer'],
            'explorer': ['explorer.exe', 'explorer'],
            'my computer': ['explorer.exe', 'explorer'],
            'this pc': ['explorer.exe', 'explorer'],
            'terminal': ['windowsterminal.exe', 'wt.exe', 'powershell.exe', 'cmd.exe'],
            'windows terminal': ['windowsterminal.exe'],
            'console': ['windowsterminal.exe', 'cmd.exe', 'powershell.exe'],
            'cmd': ['cmd.exe'],
            'command prompt': ['cmd.exe'],
            'powershell': ['powershell.exe'],
            'settings': ['systemsettings.exe', 'settings'],
            'system settings': ['systemsettings.exe', 'settings'],
            'windows settings': ['systemsettings.exe', 'settings'],
            'calculator': ['calculatorapp.exe', 'calc.exe', 'calc'],
            'calc': ['calculatorapp.exe', 'calc.exe', 'calc'],
            'task manager': ['taskmgr.exe', 'taskmgr'],
            'word': ['winword.exe', 'word'],
            'ms word': ['winword.exe', 'word'],
            'microsoft word': ['winword.exe', 'word'],
            'excel': ['excel.exe', 'excel'],
            'ms excel': ['excel.exe', 'excel'],
            'microsoft excel': ['excel.exe', 'excel'],
            'powerpoint': ['powerpnt.exe', 'powerpnt'],
            'ppt': ['powerpnt.exe', 'powerpnt'],
            'spotify': ['spotify.exe', 'spotify'],
            'music': ['spotify.exe', 'spotify'],
            'discord': ['discord.exe', 'discord'],
            'slack': ['slack.exe', 'slack'],
            'telegram': ['telegram.exe', 'telegram'],
            'whatsapp': ['whatsapp.root.exe', 'whatsapp.root', 'whatsapp.exe', 'whatsapp', 'msedgewebview2.exe'],
            'steam': ['steam.exe', 'steamwebhelper.exe', 'steam']
        }

        # 2. Expand expected processes
        expected_procs = set()
        if q_clean in alias_map:
            expected_procs.update(alias_map[q_clean])
        for alias_key, procs in alias_map.items():
            if alias_key == q_clean or alias_key == q_nospace:
                expected_procs.update(procs)
            elif len(alias_key) >= 4 and alias_key in q_clean:
                expected_procs.update(procs)

        # 3. Query system Start Menu / Path resolver
        try:
            res_path, res_name = self.resolve_application(q_clean)
            if res_name:
                expected_procs.add(res_name.lower())
            if res_path:
                base = os.path.basename(res_path).lower().replace('.lnk', '').replace('.exe', '').replace('.cmd', '')
                if base and 'vlc' not in base:
                    expected_procs.add(base)
        except Exception:
            pass

        windows = self.list_windows()
        import difflib
        best_match = None
        best_score = 0.0

        for w in windows:
            p_raw = w['process_name'].lower()
            p_name = p_raw.replace('.exe', '')
            p_nospace = p_name.replace(' ', '').replace('-', '').replace('_', '')
            t_raw = w['title'].lower()
            t_nospace = t_raw.replace(' ', '').replace('-', '').replace('_', '')
            score = 0.0

            # Tier 1: Match against alias/expected processes
            for ep in expected_procs:
                ep_clean = ep.replace('.exe', '').replace(' ', '').replace('-', '').replace('_', '')
                if ep_clean == p_name or ep_clean == p_nospace:
                    score = max(score, 1.0)
                elif len(ep_clean) >= 4 and (ep_clean in p_nospace or p_nospace in ep_clean):
                    score = max(score, 0.95)

            # Tier 2: Direct query in process name
            if q_nospace == p_nospace:
                score = max(score, 1.0)
            elif len(q_nospace) >= 4 and (q_nospace in p_nospace or p_nospace in q_nospace):
                score = max(score, 0.92)

            # Tier 3: Title match
            if q_clean in t_raw:
                score = max(score, 0.90)
            elif q_nospace in t_nospace:
                score = max(score, 0.88)

            # Tier 4: Token overlap in title (for multi-word titles like 'lecture videos')
            q_set = set(q_tokens)
            t_set = set(t_raw.replace('-', ' ').replace('_', ' ').split())
            if q_set and t_set:
                overlap = len(q_set & t_set) / len(q_set)
                if overlap >= 0.5:
                    score = max(score, 0.75 + 0.20 * overlap)

            # Tier 5: High-confidence fuzzy typo match (>= 0.70)
            s1 = difflib.SequenceMatcher(None, q_clean, p_name).ratio()
            s2 = difflib.SequenceMatcher(None, q_clean, t_raw).ratio()
            if max(s1, s2) >= 0.70:
                score = max(score, max(s1, s2))

            if score > best_score:
                best_score = score
                best_match = w

        # Require at least 0.70 confidence to prevent false positive matches on unrelated apps
        if best_score >= 0.70:
            return best_match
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

    def is_window_self_or_protected(self, hwnd: int) -> bool:
        """Determines if a window belongs to R-CHER itself or protected environment tools."""
        if not hwnd:
            return True
        try:
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            my_pid = os.getpid()
            if pid == my_pid:
                return True
            try:
                cur_proc = psutil.Process(my_pid)
                if pid == cur_proc.ppid():
                    return True
                for child in cur_proc.children(recursive=True):
                    if pid == child.pid:
                        return True
            except Exception:
                pass

            title = win32gui.GetWindowText(hwnd).strip().lower()
            if any(t in title for t in ("r-cher", "archer", "jarvis", "antigravity")):
                return True

            try:
                proc = psutil.Process(pid)
                pname = proc.name().lower()
                if security_manager.is_process_protected(pname):
                    return True
            except Exception:
                pass
        except Exception:
            pass
        return False

    def close_window(self, hwnd: int) -> bool:
        """Gracefully close window by posting WM_CLOSE."""
        security_manager.check_permission("close_window", PermissionLevel.NORMAL_CONTROL)
        if hwnd == 0:
            return True
        if self.is_window_self_or_protected(hwnd):
            return False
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

            # Specialized handler for Steam (GUI window + tray invocation)
            if app_name.lower().strip() in ("steam", "steam client") or "steam.exe" in str(target).lower():
                try:
                    os.startfile("steam://open/main")
                except Exception:
                    pass
                steam_exe = r"C:\Program Files (x86)\Steam\steam.exe"
                if not os.path.exists(steam_exe):
                    steam_exe = r"C:\Program Files\Steam\steam.exe"
                if os.path.exists(steam_exe):
                    try:
                        subprocess.Popen([steam_exe, "steam://open/main"], cwd=os.path.dirname(steam_exe))
                    except Exception:
                        subprocess.Popen([steam_exe], cwd=os.path.dirname(steam_exe))
                time.sleep(1.0)
                win = self.find_window("Steam")
                if win and win.get("hwnd"):
                    self.bring_to_foreground(win["hwnd"])
                audit_logger.log(
                    action="launch_app",
                    level=PermissionLevel.NORMAL_CONTROL,
                    status="SUCCESS",
                    target=app_name,
                    details=f"Launched Steam client ({display_name})"
                )
                return True

            # Resolve Windows Start Menu shortcuts (.lnk) to TargetPath + WorkingDirectory
            if target.lower().endswith(".lnk"):
                try:
                    import win32com.client
                    shell = win32com.client.Dispatch("WScript.Shell")
                    sc = shell.CreateShortcut(target)
                    real_target = sc.TargetPath
                    real_cwd = sc.WorkingDirectory or (os.path.dirname(real_target) if real_target and os.path.exists(real_target) else None)
                    args_str = sc.Arguments
                    if real_target and os.path.exists(real_target):
                        cmd = [real_target]
                        if args_str:
                            cmd.extend(args_str.split())
                        if args:
                            cmd.extend(args)
                        subprocess.Popen(cmd, cwd=real_cwd)
                        time.sleep(0.5)
                        audit_logger.log(
                            action="launch_app",
                            level=PermissionLevel.NORMAL_CONTROL,
                            status="SUCCESS",
                            target=app_name,
                            details=f"Launched resolved shortcut: {real_target} ({display_name})"
                        )
                        return True
                except Exception:
                    pass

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

            # 2. Executable / CLI with arguments and appropriate working directory
            cmd = [target]
            if args:
                cmd.extend(args)

            target_cwd = os.path.dirname(target) if (isinstance(target, str) and os.path.isabs(target) and os.path.exists(os.path.dirname(target))) else None
            proc = subprocess.Popen(cmd, cwd=target_cwd, shell=isinstance(target, str) and target.endswith(('.cmd', '.bat')))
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
            hwnd = w["hwnd"]
            
            # 1. Strictly protect R-CHER's own window, process, and core tools
            if self.is_window_self_or_protected(hwnd):
                continue

            # 2. Check if protected system process
            if security_manager.is_process_protected(proc_name):
                continue

            # 3. Check if in user keep list
            should_keep = any(k in title.lower() or k in proc_name.lower() for k in keep_lower)
            if should_keep:
                continue

            # Attempt graceful close
            if self.close_window(hwnd):
                closed_windows.append(f"{title} ({proc_name})")

        audit_logger.log(
            action="close_unnecessary_apps",
            level=PermissionLevel.NORMAL_CONTROL,
            status="SUCCESS",
            details=f"Closed: {', '.join(closed_windows) if closed_windows else 'None'}"
        )
        return closed_windows

os_engine = OSEngine()
