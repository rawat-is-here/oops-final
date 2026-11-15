"""
JARVIS Media Engine: Intelligent multi-platform media playback and control.
Supports native Spotify desktop, Spotify web player, and YouTube.
Automatically searches artists and songs, triggers immediate playback in the user's browser or desktop player,
and provides Windows virtual hardware media key controls (play/pause, next, previous).
"""
import os
import re
import time
import ctypes
import subprocess
import urllib.parse
import urllib.request
from jarvis.config.security_policy import security_manager, PermissionLevel
from jarvis.memory.audit_logger import audit_logger
from jarvis.memory.memory_manager import memory_manager
from jarvis.engines.os_engine import os_engine
from jarvis.engines.input_engine import input_engine

class MediaEngine:
    VK_MAP = {
        "play": 0xB3,         # VK_MEDIA_PLAY_PAUSE
        "pause": 0xB3,
        "play_pause": 0xB3,
        "resume": 0xB3,
        "toggle": 0xB3,
        "next": 0xB0,         # VK_MEDIA_NEXT_TRACK
        "skip": 0xB0,
        "previous": 0xB1,     # VK_MEDIA_PREV_TRACK
        "prev": 0xB1,
        "back": 0xB1,
        "stop": 0xB2,         # VK_MEDIA_STOP
    }

    def clean_query(self, query: str) -> str:
        """Strip filler commands and platform references, leaving clean song or artist name."""
        q = query.strip()
        # Remove platform references first
        q = re.sub(r'\b(?:on|in|from)?\s*(?:spotify|youtube|yt)\b', '', q, flags=re.I).strip()
        # Strip open/launch prefix
        q = re.sub(r'^(?:open|launch)?\s*(?:spotify|youtube|yt)?\s*(?:and\s+)?(?:play|listen to|stream|start|put on)?\s*', '', q, flags=re.I).strip()
        # Strip leading play words
        q = re.sub(r'^(?:play|listen to|stream|start|put on)\s+', '', q, flags=re.I).strip()
        # Strip Hindi trailing music verbs
        q = re.sub(r'\b(?:ka\s+)?(?:gana|gaana|song|songs|track|music|video)?\s*(?:bajao|sunao|chalao)\b', '', q, flags=re.I).strip()
        # Strip standalone words like 'song', 'track'
        q = re.sub(r'\b(?:song|songs|track|music|video)\b', '', q, flags=re.I).strip()
        # Strip leftover punctuation/quotes
        q = q.strip(' "\'').strip()
        return q or query.strip()

    def send_media_key(self, command: str) -> bool:
        """Send virtual Windows hardware media key via user32."""
        vk_code = self.VK_MAP.get(command.lower().strip(), 0xB3)
        try:
            user32 = ctypes.windll.user32
            # Key down
            user32.keybd_event(vk_code, 0, 0, 0)
            time.sleep(0.05)
            # Key up (KEYEVENTF_KEYUP = 2)
            user32.keybd_event(vk_code, 0, 2, 0)
            return True
        except Exception as e:
            audit_logger.log("send_media_key", PermissionLevel.NORMAL_CONTROL, "ERROR", details=str(e))
            return False

    def play(self, query: str, platform: str = "auto") -> tuple[bool, str]:
        """
        Intelligently searches for any artist, song, or playlist and initiates playback.
        Works across Spotify (desktop & web) and YouTube with automatic fallback.
        """
        security_manager.check_permission("play_media", PermissionLevel.NORMAL_CONTROL, target=query)
        cleaned_query = self.clean_query(query)
        plat = platform.lower().strip() if platform else "auto"

        # 0. Check for matching local media file (video/movie/audio) first unless platform is explicitly stated in query
        explicit_online = any(w in query.lower() for w in ("on youtube", "from youtube", "on spotify", "from spotify", "youtube", "spotify", "yt"))
        if not explicit_online:
            try:
                from jarvis.engines.file_engine import file_engine
                active_folder = file_engine.get_active_folder()
                
                # Direct check inside active focused folder
                if active_folder and os.path.isdir(active_folder):
                    for entry in os.scandir(active_folder):
                        if entry.is_file():
                            ext = os.path.splitext(entry.name)[1].lower()
                            if ext in (".mp4", ".mkv", ".mp3", ".wav", ".flac", ".avi", ".mov", ".wmv"):
                                if cleaned_query.lower() in entry.name.lower():
                                    ok, note = file_engine.open_file(entry.path)
                                    if ok:
                                        return True, f"Playing local media '{entry.name}', sir."

                # Broader search across authorized directories
                matches = file_engine.search_files(cleaned_query, folder_hint=active_folder, limit=3, min_confidence=0.55)
                media_matches = [m for m in matches if m.get("ext", "").lower() in (
                    ".mp4", ".mkv", ".mp3", ".wav", ".flac", ".avi", ".mov", ".wmv"
                )]
                if media_matches:
                    top = media_matches[0]
                    if top.get("confidence", 0) >= 0.65:
                        ok, note = file_engine.open_file(top["path"])
                        if ok:
                            return True, f"Playing local media '{top['filename']}', sir."
            except Exception:
                pass

        # Resolve auto platform
        if plat == "auto":
            query_lower = query.lower()
            if "spotify" in query_lower:
                plat = "spotify"
            elif "youtube" in query_lower or "yt" in query_lower:
                plat = "youtube"
            else:
                plat = memory_manager.get_preference("preferred_music_platform", "youtube")

        # 1. Attempt Spotify Playback
        if plat == "spotify":
            ok, note = self._play_spotify(cleaned_query)
            if ok:
                memory_manager.record_activity("media_playback", f"Spotify: {cleaned_query}", "spotify")
                return True, note
            # If Spotify desktop failed, fallback to YouTube seamlessly
            audit_logger.log("play_media", PermissionLevel.NORMAL_CONTROL, "WARNING", details="Spotify playback deferred to YouTube fallback")
            plat = "youtube"

        # 2. YouTube Playback
        if plat == "youtube":
            ok, note = self._play_youtube(cleaned_query)
            if ok:
                memory_manager.record_activity("media_playback", f"YouTube: {cleaned_query}", "youtube")
                return True, note

        return False, f"Could not initiate media playback for '{cleaned_query}'"

    def _play_spotify(self, query: str) -> tuple[bool, str]:
        """
        Open Spotify Desktop with search URI, bring to front, and trigger playback.
        Uses native Windows AppsFolder execution for installed Spotify app.
        """
        encoded = urllib.parse.quote(query)
        try:
            # 1. Launch installed Spotify desktop app via Windows AppsFolder & search URI
            subprocess.Popen(["explorer.exe", r"shell:AppsFolder\SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify"])
            time.sleep(0.5)
            subprocess.Popen(["cmd", "/c", "start", "", f"spotify:search:{encoded}"], shell=True)
            time.sleep(1.2)

            # 2. Trigger top track playback
            input_engine.press_key("enter")
            time.sleep(0.2)
            self.send_media_key("play")
            audit_logger.log("play_spotify", PermissionLevel.NORMAL_CONTROL, "SUCCESS", target=query)
            return True, f"playing '{query}' on Spotify"

        except Exception as e:
            audit_logger.log("play_spotify", PermissionLevel.NORMAL_CONTROL, "ERROR", target=query, details=str(e))
            # Seamless fallback to YouTube
            return self._play_youtube(query)

    def _play_youtube(self, query: str) -> tuple[bool, str]:
        """
        Fast-resolve the top YouTube video watch URL and launch it directly in the
        user's default browser window to begin instant streaming with sound.
        """
        encoded = urllib.parse.quote(query)
        search_url = f"https://www.youtube.com/results?search_query={encoded}"
        watch_url = search_url
        video_title = query

        try:
            # Fast direct video ID extraction (0.3s)
            req = urllib.request.Request(search_url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
            html = urllib.request.urlopen(req, timeout=4).read().decode("utf-8")
            ids = [x for x in re.findall(r'watch\?v=([a-zA-Z0-9_-]{11})', html) if len(x) == 11]
            if ids:
                watch_url = f"https://www.youtube.com/watch?v={ids[0]}"
                # Extract clean video title if possible
                title_matches = re.findall(r'"title":\{"runs":\[\{"text":"(.*?)"\}\]', html)
                if title_matches:
                    video_title = title_matches[0]
        except Exception as e:
            audit_logger.log("play_youtube_fast_resolve", PermissionLevel.READ, "WARNING", details=str(e))

        try:
            # Launch watch URL directly in the user's browser
            subprocess.Popen(["cmd", "/c", "start", "", watch_url], shell=True)
            time.sleep(0.5)
            audit_logger.log("play_youtube", PermissionLevel.NORMAL_CONTROL, "SUCCESS", target=query, details=f"Playing {video_title} ({watch_url})")
            return True, f"playing '{video_title}' on YouTube"
        except Exception as e:
            audit_logger.log("play_youtube", PermissionLevel.NORMAL_CONTROL, "ERROR", target=query, details=str(e))
            return False, str(e)

    def control(self, command: str) -> tuple[bool, str]:
        """
        Controls ongoing media playback: pause, resume, next, previous, stop.
        """
        security_manager.check_permission("media_control", PermissionLevel.NORMAL_CONTROL, target=command)
        cmd = command.lower().strip()
        ok = self.send_media_key(cmd)
        if ok:
            action_labels = {
                "pause": "paused media playback",
                "stop": "stopped media playback",
                "resume": "resumed media playback",
                "play": "started media playback",
                "next": "skipped to the next track",
                "skip": "skipped to the next track",
                "previous": "returned to the previous track",
                "prev": "returned to the previous track",
            }
            label = action_labels.get(cmd, f"sent media {cmd}")
            audit_logger.log("media_control", PermissionLevel.NORMAL_CONTROL, "SUCCESS", target=cmd)
            return True, label
        return False, f"Failed to execute media control: {cmd}"

media_engine = MediaEngine()
