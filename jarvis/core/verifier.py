"""
JARVIS Execution Verifier: Post-action state verification and truth checking.
Ensures JARVIS never claims an action succeeded without verifying ground truth.
"""
import time
import psutil
from jarvis.engines.audio_engine import audio_engine
from jarvis.engines.browser_engine import browser_engine
from jarvis.engines.os_engine import os_engine

class Verifier:
    def verify_app_running(self, app_name: str, timeout: float = 3.0) -> bool:
        """Check process table to confirm app is actually running."""
        app_lower = app_name.lower().strip()
        stems = [app_lower]
        if "chrome" in app_lower:
            stems.append("chrome")
        if "code" in app_lower:
            stems.append("code")
        if "pdfgear" in app_lower:
            stems.extend(["pdflauncher", "pdfgear"])
        if "whatsapp" in app_lower:
            stems.extend(["whatsapp", "whatsapp.root"])
        if "audacity" in app_lower:
            stems.append("audacity")
        if "steam" in app_lower:
            stems.extend(["steam", "steamwebhelper"])
        if any(w in app_lower for w in ("youtube", "gmail", "chatgpt", "reddit", "github", "twitter", "netflix", "http")):
            stems.extend(["chrome", "msedge", "firefox", "brave"])

        start = time.time()
        while time.time() - start < timeout:
            for p in psutil.process_iter(['name']):
                try:
                    pname = (p.info['name'] or '').lower()
                    if any(s in pname for s in stems):
                        return True
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            time.sleep(0.3)
        return False

    def verify_app_closed(self, app_name: str, timeout: float = 2.0) -> bool:
        """Check that no visible window remains for target app."""
        start = time.time()
        while time.time() - start < timeout:
            win = os_engine.find_window(app_name)
            if not win:
                return True
            time.sleep(0.3)
        return False

    def verify_audio_state(self, expected_muted: bool = None, expected_volume: int = None) -> bool:
        """Verify audio mute and/or volume percentage."""
        if expected_muted is not None:
            if audio_engine.is_muted() != expected_muted:
                return False
        if expected_volume is not None:
            current_vol = audio_engine.get_master_volume()
            if abs(current_vol - expected_volume) > 2:
                return False
        return True

    def verify_browser_navigation(self, expected_url_fragment: str = "", timeout: float = 4.0) -> bool:
        """Verify browser navigated to expected destination."""
        if not browser_engine._active_page or browser_engine._active_page.is_closed():
            return False
        start = time.time()
        expected = expected_url_fragment.lower().strip()
        while time.time() - start < timeout:
            try:
                curr_url = browser_engine._active_page.url.lower()
                curr_title = browser_engine._active_page.title().lower()
                if expected in curr_url or expected in curr_title:
                    return True
            except Exception:
                pass
            time.sleep(0.4)
        return False

    def verify_active_tab(self, expected_index: int) -> bool:
        """Verify the active tab corresponds to expected index."""
        tabs = browser_engine.list_tabs()
        for t in tabs:
            if t["index"] == expected_index:
                return t["is_active"]
        return False

    def verify_file_exists(self, file_path: str) -> bool:
        """Verify that target file exists on disk."""
        import os
        return os.path.isfile(file_path)

    def verify_directory_created(self, dir_path: str) -> bool:
        """Verify that target directory exists on disk."""
        import os
        return os.path.isdir(dir_path)

verifier = Verifier()
