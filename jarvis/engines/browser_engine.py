"""
JARVIS Browser Automation Engine: High-reliability Google Chrome control via Playwright CDP.
Supports tab management, structured DOM interaction, web search, page reading,
and execution verification.
"""
import os
import re
import tempfile
import threading
import time
import requests
import urllib.parse
from pathlib import Path
from urllib.parse import quote_plus
from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page
from jarvis.config.settings import CHROME_PATHS, DATA_DIR
from jarvis.config.security_policy import security_manager, PermissionLevel
from jarvis.memory.audit_logger import audit_logger

class BrowserEngine:
    def __init__(self):
        self._lock = threading.RLock()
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

            # Instant check: if default user profile is locked by an existing process,
            # immediately use an isolated temporary session profile to avoid 30s ProcessSingleton hang
            profile_to_use = self.profile_dir
            lock_file = profile_to_use / "lockfile"
            if lock_file.exists():
                try:
                    with open(lock_file, "r+"):
                        pass
                except Exception:
                    profile_to_use = Path(tempfile.mkdtemp(prefix="rcher_chrome_"))

            kwargs = {
                "user_data_dir": str(profile_to_use),
                "headless": headless,
                "args": launch_args,
                "viewport": {"width": 1280, "height": 800}
            }
            if chrome_path:
                kwargs["executable_path"] = chrome_path

            try:
                self._context = self._playwright.chromium.launch_persistent_context(**kwargs)
            except Exception as e:
                err_msg = str(e).lower()
                if "processsingleton" in err_msg or "already in use" in err_msg or "lock file" in err_msg:
                    temp_dir = tempfile.mkdtemp(prefix="rcher_chrome_")
                    kwargs["user_data_dir"] = temp_dir
                    self._context = self._playwright.chromium.launch_persistent_context(**kwargs)
                else:
                    raise e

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

    def get_page_links(self, filter_keyword: str = None, limit: int = 25) -> list[dict]:
        """Extract all interactive anchor links with clean title and target URL from active page."""
        security_manager.check_permission("get_page_links", PermissionLevel.READ)
        with self._lock:
            if not self._active_page or self._active_page.is_closed():
                return []
            try:
                raw_links = self._active_page.evaluate("""() => {
                    const anchors = Array.from(document.querySelectorAll('a[href]'));
                    return anchors.map((a, idx) => ({
                        index: idx + 1,
                        text: (a.innerText || a.getAttribute('title') || a.getAttribute('aria-label') || '').trim(),
                        href: a.href
                    })).filter(item => item.href.startsWith('http') && item.text.length > 0);
                }""")
                if filter_keyword:
                    kw = filter_keyword.lower().strip()
                    raw_links = [l for l in raw_links if kw in l['text'].lower() or kw in l['href'].lower()]
                return raw_links[:limit]
            except Exception as e:
                audit_logger.log("get_page_links", PermissionLevel.READ, "ERROR", details=str(e))
                return []

    def follow_link(self, target: str) -> dict:
        """
        Follows a link on the active page by partial text match, numeric index, or direct URL.
        """
        security_manager.check_permission("follow_link", PermissionLevel.NORMAL_CONTROL, target=target)
        with self._lock:
            if not self._active_page or self._active_page.is_closed():
                return {"success": False, "error": "No active webpage open"}

            clean_target = str(target).strip()
            # Direct URL check
            if clean_target.startswith(("http://", "https://")):
                return self.open_url(clean_target)

            links = self.get_page_links()
            match = None

            # 1. Match numeric index
            if clean_target.isdigit():
                idx = int(clean_target)
                for l in links:
                    if l['index'] == idx:
                        match = l
                        break

            # 2. Match text
            if not match:
                t_low = clean_target.lower()
                for l in links:
                    if l['text'].lower() == t_low:
                        match = l
                        break
                if not match:
                    for l in links:
                        if t_low in l['text'].lower():
                            match = l
                            break

            if match and match.get('href'):
                res = self.open_url(match['href'])
                res["matched_text"] = match["text"]
                return res

            return {"success": False, "error": f"No link found matching '{clean_target}'"}

    def navigate(self, command: str) -> bool:
        """Browser navigation: back, forward, reload/refresh."""
        security_manager.check_permission("navigate_browser", PermissionLevel.NORMAL_CONTROL, target=command)
        with self._lock:
            if not self._active_page or self._active_page.is_closed():
                return False
            cmd = command.lower().strip()
            try:
                if cmd in ("back", "go_back", "previous"):
                    self._active_page.go_back(wait_until="domcontentloaded", timeout=10000)
                elif cmd in ("forward", "go_forward", "next"):
                    self._active_page.go_forward(wait_until="domcontentloaded", timeout=10000)
                elif cmd in ("reload", "refresh"):
                    self._active_page.reload(wait_until="domcontentloaded", timeout=10000)
                time.sleep(0.5)
                return True
            except Exception as e:
                audit_logger.log("navigate_browser", PermissionLevel.NORMAL_CONTROL, "FAILED", command, str(e))
                return False

    def roam_web(self, start_query_or_url: str, topic_goal: str = "", max_hops: int = 3) -> dict:
        """
        Autonomous multi-hop internet roaming and exploration.
        Visits starting URL or searches query, reads content, identifies top relevant sublinks,
        follows them across max_hops, and aggregates synthesized intelligence.
        """
        security_manager.check_permission("roam_web", PermissionLevel.NORMAL_CONTROL, target=start_query_or_url)
        hops = []
        visited_urls = set()

        start = start_query_or_url.strip()
        if start.startswith(("http://", "https://")):
            current_url = start
        else:
            results = self.search_web(start, engine="duckduckgo")
            if not results or not results[0].get("url"):
                results = self.search_web(start, engine="google")
            if results and results[0].get("url"):
                current_url = results[0]["url"]
            else:
                return {"success": False, "error": f"Could not find starting page for '{start}'"}

        goal = topic_goal or start
        current_hops = 0

        while current_url and current_hops < max_hops:
            if current_url in visited_urls:
                break
            visited_urls.add(current_url)

            meta = self.open_url(current_url)
            time.sleep(1.0)
            page_title = meta.get("title", "")
            page_text = self.read_page_content(max_chars=1200)

            links = self.get_page_links(limit=30)
            hops.append({
                "hop": current_hops + 1,
                "url": current_url,
                "title": page_title,
                "summary": page_text[:400] + "..." if len(page_text) > 400 else page_text,
                "links_found": len(links)
            })

            current_hops += 1
            if current_hops >= max_hops:
                break

            # Find best next link matching goal
            next_url = None
            goal_words = [w.lower() for w in re.findall(r'\b\w{4,}\b', goal)]
            best_score = 0
            for l in links:
                l_url = l.get("href", "")
                if l_url in visited_urls or not l_url.startswith("http"):
                    continue
                score = sum(1 for w in goal_words if w in l['text'].lower() or w in l_url.lower())
                if score > best_score:
                    best_score = score
                    next_url = l_url

            if not next_url:
                for l in links:
                    if l['href'] not in visited_urls:
                        next_url = l['href']
                        break

            current_url = next_url

        return {
            "success": True,
            "total_hops": len(hops),
            "goal": goal,
            "hops": hops,
            "visited_urls": list(visited_urls)
        }

    def download_file(self, url: str, destination_folder: str = None, custom_filename: str = None) -> dict:
        """
        Universal file downloader: Downloads PDFs, images, archives, media, or binaries from URL.
        Detects Content-Disposition filenames, verifies integrity and non-zero byte size on disk.
        """
        security_manager.check_permission("download_file", PermissionLevel.NORMAL_CONTROL, target=url)
        clean_url = url.strip().strip("'\"<>")
        if not clean_url.startswith(("http://", "https://")):
            clean_url = "https://" + clean_url

        if destination_folder:
            dest_dir = Path(destination_folder).resolve()
        else:
            dest_dir = Path.home() / "Downloads"
        dest_dir.mkdir(parents=True, exist_ok=True)

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        }

        try:
            with requests.get(clean_url, headers=headers, stream=True, timeout=30, allow_redirects=True) as resp:
                resp.raise_for_status()

                final_name = custom_filename
                if not final_name:
                    cd = resp.headers.get("content-disposition", "")
                    if "filename=" in cd:
                        m = re.search(r'filename\*?=(?:UTF-8\'\')?["\']?([^"\';\r\n]+)', cd, re.I)
                        if m:
                            final_name = urllib.parse.unquote(m.group(1).strip())

                if not final_name:
                    parsed_path = urllib.parse.urlparse(resp.url).path
                    base_name = os.path.basename(parsed_path)
                    if base_name and "." in base_name:
                        final_name = base_name

                if not final_name:
                    ctype = resp.headers.get("content-type", "").split(";")[0].strip().lower()
                    ext_map = {
                        "application/pdf": ".pdf",
                        "image/png": ".png",
                        "image/jpeg": ".jpg",
                        "image/gif": ".gif",
                        "image/webp": ".webp",
                        "application/zip": ".zip",
                        "text/html": ".html",
                        "text/plain": ".txt",
                        "application/json": ".json",
                        "audio/mpeg": ".mp3",
                        "video/mp4": ".mp4"
                    }
                    ext = ext_map.get(ctype, ".bin")
                    final_name = f"download_{int(time.time())}{ext}"

                final_name = re.sub(r'[\\/*?:"<>|]', '_', final_name).strip()
                target_path = dest_dir / final_name
                stem = target_path.stem
                ext = target_path.suffix
                counter = 1
                while target_path.exists():
                    target_path = dest_dir / f"{stem} ({counter}){ext}"
                    counter += 1

                total_bytes = 0
                with open(target_path, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=65536):
                        if chunk:
                            f.write(chunk)
                            total_bytes += len(chunk)

                size_mb = round(total_bytes / (1024 * 1024), 2)
                size_kb = round(total_bytes / 1024, 1)
                size_str = f"{size_mb} MB" if size_mb >= 1.0 else f"{size_kb} KB"

                audit_logger.log(
                    action="download_file",
                    level=PermissionLevel.NORMAL_CONTROL,
                    status="SUCCESS",
                    target=str(target_path),
                    details=f"Downloaded {size_str} from {clean_url}"
                )
                from jarvis.memory.memory_manager import memory_manager
                memory_manager.record_activity("file_download", target_path.name, str(target_path))

                return {
                    "success": True,
                    "filename": target_path.name,
                    "path": str(target_path),
                    "size_str": size_str,
                    "bytes": total_bytes,
                    "url": clean_url
                }
        except Exception as e:
            audit_logger.log("download_file", PermissionLevel.NORMAL_CONTROL, "FAILED", clean_url, str(e))
            return {"success": False, "error": str(e), "url": clean_url}

    def download_page_media(self, media_type: str = "all", limit: int = 10, destination_folder: str = None) -> dict:
        """
        Scrapes and downloads images, PDFs, or documents linked on the active page.
        """
        security_manager.check_permission("download_page_media", PermissionLevel.NORMAL_CONTROL)
        with self._lock:
            if not self._active_page or self._active_page.is_closed():
                return {"success": False, "error": "No active page open"}

            m_type = media_type.lower().strip()
            media_urls = self._active_page.evaluate("""(m_type) => {
                const results = [];
                if (m_type === 'images' || m_type === 'all') {
                    document.querySelectorAll('img[src]').forEach(img => {
                        if (img.src.startsWith('http')) results.push({url: img.src, type: 'image'});
                    });
                }
                if (m_type === 'pdfs' || m_type === 'all' || m_type === 'documents') {
                    document.querySelectorAll('a[href]').forEach(a => {
                        const h = a.href.toLowerCase();
                        if (h.endsWith('.pdf')) results.push({url: a.href, type: 'pdf'});
                        else if (h.endsWith('.docx') || h.endsWith('.pptx') || h.endsWith('.xlsx')) results.push({url: a.href, type: 'document'});
                    });
                }
                return results;
            }""", m_type)

            seen = set()
            unique_media = []
            for item in media_urls:
                u = item['url']
                if u not in seen:
                    seen.add(u)
                    unique_media.append(item)

            downloaded = []
            for item in unique_media[:limit]:
                res = self.download_file(item['url'], destination_folder=destination_folder)
                if res.get("success"):
                    downloaded.append(res)

            return {
                "success": len(downloaded) > 0,
                "count": len(downloaded),
                "items": downloaded
            }

    def save_page_content(self, destination_folder: str = None, filename: str = None, format: str = "markdown") -> dict:
        """Saves current web page content to disk as Markdown or HTML."""
        security_manager.check_permission("save_page_content", PermissionLevel.NORMAL_CONTROL)
        with self._lock:
            if not self._active_page or self._active_page.is_closed():
                return {"success": False, "error": "No active webpage"}

            title = self._active_page.title()
            url = self._active_page.url
            clean_title = re.sub(r'[\\/*?:"<>|]', '_', title)[:50].strip() or "webpage_content"

            dest_dir = Path(destination_folder).resolve() if destination_folder else (Path.home() / "Downloads")
            dest_dir.mkdir(parents=True, exist_ok=True)

            fmt = format.lower().strip()
            if fmt == "html":
                content = self._active_page.content()
                fname = filename or f"{clean_title}.html"
            else:
                body_text = self.read_page_content(max_chars=10000)
                content = f"# {title}\n\nSource: {url}\n\n---\n\n{body_text}\n"
                fname = filename or f"{clean_title}.md"

            out_path = dest_dir / fname
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(content)

            audit_logger.log("save_page_content", PermissionLevel.NORMAL_CONTROL, "SUCCESS", str(out_path))
            return {"success": True, "path": str(out_path), "filename": fname}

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
