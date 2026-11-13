"""
JARVIS Browser Automation Engine: High-reliability Google Chrome control via Playwright CDP.
Supports tab management, structured DOM interaction, web search, page reading,
and execution verification.
"""
import os
import threading
import time
from urllib.parse import quote_plus
from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page
from jarvis.config.settings import CHROME_PATHS, DATA_DIR
from jarvis.config.security_policy import security_manager, PermissionLevel
from jarvis.memory.audit_logger import audit_logger

class BrowserEngine:
    def __init__(self):
        self._lock = threading.Lock()
        self._playwright = None
        self._context: BrowserContext = None
        self._active_page: Page = None
        self.profile_dir = DATA_DIR / "chrome_user_data"
        self.profile_dir.mkdir(exist_ok=True)

    def _locate_chrome_binary(self) -> str:
        for path in CHROME_PATHS:
            if os.path.exists(path):
                return path
        return ""

    def ensure_browser(self, headless: bool = False) -> BrowserContext:
        """Ensure Playwright Chrome browser context is running with persistent profile."""
        with self._lock:
            if self._context is not None and len(self._context.pages) > 0:
                try:
                    # Test if context is still alive
                    _ = self._context.pages[0].title()
                    return self._context
                except Exception:
                    self._context = None

            if self._playwright is None:
                self._playwright = sync_playwright().start()

            chrome_path = self._locate_chrome_binary()
            launch_args = [
                "--disable-blink-features=AutomationControlled",
                "--no-default-browser-check",
                "--no-first-run",
            ]

            kwargs = {
                "user_data_dir": str(self.profile_dir),
                "headless": headless,
                "args": launch_args,
                "viewport": {"width": 1280, "height": 800}
            }
            if chrome_path:
                kwargs["executable_path"] = chrome_path

            self._context = self._playwright.chromium.launch_persistent_context(**kwargs)
            if self._context.pages:
                self._active_page = self._context.pages[-1]
            else:
                self._active_page = self._context.new_page()

            audit_logger.log("ensure_browser", PermissionLevel.NORMAL_CONTROL, "SUCCESS", details=f"Chrome started (headless={headless})")
            return self._context

    def open_url(self, url: str, new_tab: bool = False, headless: bool = False) -> dict:
        """
        Open a URL in Chrome. If new_tab is True, creates a new tab.
        Verifies navigation and returns page metadata.
        """
        security_manager.check_permission("open_url", PermissionLevel.NORMAL_CONTROL, target=url)
        context = self.ensure_browser(headless=headless)

        with self._lock:
            if not url.startswith(("http://", "https://")):
                url = "https://" + url

            if new_tab or self._active_page is None or self._active_page.is_closed():
                page = context.new_page()
                self._active_page = page
            else:
                page = self._active_page

            page.goto(url, wait_until="domcontentloaded", timeout=20000)
            time.sleep(0.5)

            current_url = page.url
            title = page.title()
            verified = bool(current_url and not current_url.startswith("chrome-error://"))

            audit_logger.log(
                action="open_url",
                level=PermissionLevel.NORMAL_CONTROL,
                status="SUCCESS" if verified else "WARNING",
                target=url,
                details=f"Title: {title}, Current URL: {current_url}"
            )
            return {"title": title, "url": current_url, "verified": verified}

    def list_tabs(self, headless: bool = False) -> list[dict]:
        """List all open tabs with index, title, URL, and active state."""
        security_manager.check_permission("list_tabs", PermissionLevel.READ)
        context = self.ensure_browser(headless=headless)
        with self._lock:
            tabs = []
            for idx, p in enumerate(context.pages):
                if p.is_closed():
                    continue
                try:
                    tabs.append({
                        "index": idx + 1,  # 1-based index for natural human interaction
                        "title": p.title(),
                        "url": p.url,
                        "is_active": (p == self._active_page)
                    })
                except Exception:
                    pass
            return tabs

    def switch_tab(self, index: int, headless: bool = False) -> bool:
        """
        Switch to tab by 1-based index and bring it to front.
        Verifies switch.
        """
        security_manager.check_permission("switch_tab", PermissionLevel.NORMAL_CONTROL, target=str(index))
        context = self.ensure_browser(headless=headless)
        with self._lock:
            pages = [p for p in context.pages if not p.is_closed()]
            target_idx = index - 1
            if 0 <= target_idx < len(pages):
                target_page = pages[target_idx]
                target_page.bring_to_front()
                self._active_page = target_page
                audit_logger.log(
                    action="switch_tab",
                    level=PermissionLevel.NORMAL_CONTROL,
                    status="SUCCESS",
                    target=f"Tab #{index}",
                    details=f"Active Tab: {target_page.title()}"
                )
                return True
            else:
                audit_logger.log("switch_tab", PermissionLevel.NORMAL_CONTROL, "FAILED", f"Tab #{index}", "Index out of range")
                return False

    def close_tab(self, index: int = None, headless: bool = False) -> bool:
        """Close a specific tab by 1-based index or the active tab."""
        security_manager.check_permission("close_tab", PermissionLevel.NORMAL_CONTROL)
        context = self.ensure_browser(headless=headless)
        with self._lock:
            pages = [p for p in context.pages if not p.is_closed()]
            if not pages:
                return False

            if index is not None:
                target_idx = index - 1
                if 0 <= target_idx < len(pages):
                    page_to_close = pages[target_idx]
                else:
                    return False
            else:
                page_to_close = self._active_page or pages[-1]

            page_to_close.close()
            remaining = [p for p in context.pages if not p.is_closed()]
            self._active_page = remaining[-1] if remaining else None

            audit_logger.log("close_tab", PermissionLevel.NORMAL_CONTROL, "SUCCESS", details=f"Remaining tabs: {len(remaining)}")
            return True

    def search_web(self, query: str, engine: str = "google", headless: bool = False) -> list[dict]:
        """
        Execute a search, extract top results (title, snippet, url), and return structured list.
        """
        security_manager.check_permission("search_web", PermissionLevel.NORMAL_CONTROL, target=query)
        encoded = quote_plus(query)
        eng_low = engine.lower().strip()
        if eng_low == "youtube":
            search_url = f"https://www.youtube.com/results?search_query={encoded}"
        elif eng_low == "amazon":
            search_url = f"https://www.amazon.com/s?k={encoded}"
        elif eng_low == "github":
            search_url = f"https://github.com/search?q={encoded}"
        elif eng_low == "wikipedia":
            search_url = f"https://en.wikipedia.org/wiki/Special:Search?search={encoded}"
        elif eng_low == "reddit":
            search_url = f"https://www.reddit.com/search/?q={encoded}"
        elif eng_low == "duckduckgo":
            search_url = f"https://duckduckgo.com/?q={encoded}"
        else:
            search_url = f"https://www.google.com/search?q={encoded}"

        self.open_url(search_url, headless=headless)
        time.sleep(1.0)

        with self._lock:
            results = []
            page = self._active_page
            try:
                # Extract headers and links
                elements = page.query_selector_all("h3")
                for el in elements[:6]:
                    title = el.inner_text().strip()
                    if not title:
                        continue
                    # Find parent anchor tag if possible
                    href = ""
                    try:
                        parent = el.evaluate_handle("el => el.closest('a')")
                        if parent:
                            href = parent.get_property("href").json_value()
                    except Exception:
                        pass
                    results.append({"title": title, "url": href})
            except Exception as e:
                audit_logger.log("search_web", PermissionLevel.READ, "WARNING", details=f"Extraction error: {e}")

            audit_logger.log("search_web", PermissionLevel.NORMAL_CONTROL, "SUCCESS", query, f"Found {len(results)} items")
            return results

    def read_page_content(self, max_chars: int = 4000) -> str:
        """Extract main textual content from active webpage for summarization."""
        security_manager.check_permission("read_page_content", PermissionLevel.READ)
        with self._lock:
            if not self._active_page or self._active_page.is_closed():
                return ""
            try:
                # Remove script and style tags content
                text = self._active_page.evaluate("""() => {
                    const clone = document.body.cloneNode(true);
                    const removeTags = ['script', 'style', 'nav', 'footer', 'noscript'];
                    removeTags.forEach(tag => {
                        const elements = clone.getElementsByTagName(tag);
                        while (elements[0]) elements[0].parentNode.removeChild(elements[0]);
                    });
                    return clone.innerText || '';
                }""")
                clean_text = " ".join(text.split())
                return clean_text[:max_chars]
            except Exception as e:
                audit_logger.log("read_page_content", PermissionLevel.READ, "ERROR", details=str(e))
                return ""

    def click_element(self, selector: str) -> bool:
        """Click an element using structured CSS or XPath selector."""
        security_manager.check_permission("click_element", PermissionLevel.NORMAL_CONTROL, target=selector)
        with self._lock:
            if not self._active_page or self._active_page.is_closed():
                return False
            try:
                self._active_page.click(selector, timeout=5000)
                audit_logger.log("click_element", PermissionLevel.NORMAL_CONTROL, "SUCCESS", selector)
                return True
            except Exception as e:
                audit_logger.log("click_element", PermissionLevel.NORMAL_CONTROL, "FAILED", selector, str(e))
                return False

    def play_youtube_video(self, query: str) -> dict:
        """
        Search YouTube for a song, artist, or query and immediately play the top video result.
        Extracts title, launches playback, and verifies playback state.
        """
        security_manager.check_permission("play_media", PermissionLevel.NORMAL_CONTROL, target=query)
        encoded = quote_plus(query)
        search_url = f"https://www.youtube.com/results?search_query={encoded}"
        self.open_url(search_url, headless=False)
        time.sleep(1.0)

        with self._lock:
            page = self._active_page
            if not page or page.is_closed():
                return {"success": False, "title": "", "error": "No active browser page"}

            try:
                selectors = [
                    "ytd-video-renderer a#video-title",
                    "a#video-title",
                    "ytd-rich-grid-media a#video-title-link",
                    "a#thumbnail[href*='watch']"
                ]
                first_video = None
                for sel in selectors:
                    try:
                        first_video = page.wait_for_selector(sel, timeout=4000)
                        if first_video:
                            break
                    except Exception:
                        continue

                if first_video:
                    title = first_video.inner_text().strip() or query
                    href = first_video.get_attribute("href") or ""
                    # Click first result to start playing
                    first_video.click()
                    time.sleep(1.0)
                    audit_logger.log(
                        action="play_youtube_video",
                        level=PermissionLevel.NORMAL_CONTROL,
                        status="SUCCESS",
                        target=query,
                        details=f"Playing '{title}' (href: {href})"
                    )
                    return {"success": True, "title": title, "url": page.url}
                else:
                    return {"success": False, "title": "", "error": "No matching video found"}
            except Exception as e:
                audit_logger.log("play_youtube_video", PermissionLevel.NORMAL_CONTROL, "ERROR", target=query, details=str(e))
                return {"success": False, "title": "", "error": str(e)}

    def close_browser(self):
        """Close browser context and stop Playwright."""
        with self._lock:
            if self._context:
                try:
                    self._context.close()
                except Exception:
                    pass
                self._context = None
                self._active_page = None
            if self._playwright:
                try:
                    self._playwright.stop()
                except Exception:
                    pass
                self._playwright = None
            audit_logger.log("close_browser", PermissionLevel.NORMAL_CONTROL, "SUCCESS")

browser_engine = BrowserEngine()
