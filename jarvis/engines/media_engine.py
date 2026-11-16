"""
JARVIS Media Engine: Intelligent multi-platform media playback and control.
Supports native Spotify desktop, Spotify web player, YouTube, local video/audio playback,
Windows System Media Transport Controls (SMTC) introspection, and WASAPI audio stream probing.
Adheres strictly to C++ OOP abstraction patterns.
"""
import abc
import os
import re
import time
import json
import ctypes
import subprocess
import urllib.parse
import urllib.request
from jarvis.config.security_policy import security_manager, PermissionLevel
from jarvis.memory.audit_logger import audit_logger
from jarvis.memory.memory_manager import memory_manager
from jarvis.engines.os_engine import os_engine
from jarvis.engines.input_engine import input_engine


# ============================================================================
# C++ OOP ARCHITECTURE: MEDIA PROBING & SMTC CONTROLLER
# ============================================================================

class IAudioStreamProbe(abc.ABC):
    """Pure virtual interface for querying live audio streams across the OS."""

    @abc.abstractmethod
    def probe_streams(self) -> list[dict]:
        """Returns list of active audio streaming processes with peak levels."""
        pass


class WasapiAudioProbe(IAudioStreamProbe):
    """Probes Windows Core Audio API (WASAPI) via pycaw for active audio meters."""

    def probe_streams(self) -> list[dict]:
        results = []
        try:
            from pycaw.pycaw import AudioUtilities, IAudioMeterInformation
            for s in AudioUtilities.GetAllSessions():
                if not s.Process:
                    continue
                try:
                    meter = s._ctl.QueryInterface(IAudioMeterInformation)
                    peak = float(meter.GetPeakValue()) if meter else 0.0
                    results.append({
                        "name": s.Process.name(),
                        "pid": s.Process.pid,
                        "peak": peak,
                        "is_streaming": peak > 0.0005
                    })
                except Exception:
                    pass
        except Exception:
            pass
        return results


class ISMTCSessionController(abc.ABC):
    """Pure virtual interface for Windows System Media Transport Controls."""

    @abc.abstractmethod
    def get_session_info(self) -> dict | None:
        pass

    @abc.abstractmethod
    def execute_action(self, action: str) -> tuple[bool, str]:
        pass


class WindowsSMTCController(ISMTCSessionController):
    """Controls WinRT System Media Transport Controls via PowerShell bridge."""

    def __init__(self):
        self._script_path = os.path.join(os.path.dirname(__file__), "smtc_helper.ps1")

    def _friendly_app_name(self, app_id: str) -> str:
        low = app_id.lower()
        if "zune" in low or "media.player" in low:
            return "Windows Media Player"
        if "spotify" in low:
            return "Spotify"
        if "chrome" in low:
            return "Google Chrome"
        if "edge" in low:
            return "Microsoft Edge"
        if "vlc" in low:
            return "VLC Media Player"
        if "video.ui" in low:
            return "Movies & TV"
        if "firefox" in low:
            return "Firefox"
        return app_id.split("!")[-1] if "!" in app_id else app_id

    def get_session_info(self) -> dict | None:
        if not os.path.exists(self._script_path):
            return None
        try:
            cmd = ["powershell", "-ExecutionPolicy", "Bypass", "-File", self._script_path, "-Action", "info"]
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=2.5)
            if res.returncode == 0 and res.stdout.strip():
                data = json.loads(res.stdout.strip())
                if data.get("has_session"):
                    data["friendly_app"] = self._friendly_app_name(data.get("app", ""))
                    return data
        except Exception:
            pass
        return None

    def execute_action(self, action: str) -> tuple[bool, str]:
        if not os.path.exists(self._script_path):
            return False, "SMTC script missing"
        try:
            cmd = ["powershell", "-ExecutionPolicy", "Bypass", "-File", self._script_path, "-Action", action]
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=2.5)
            if res.returncode == 0 and res.stdout.strip():
                data = json.loads(res.stdout.strip())
                if data.get("has_session") and data.get("success"):
                    app = self._friendly_app_name(data.get("app", ""))
                    status = data.get("status", "")
                    return True, f"{action}d in {app} (Status: {status})"
        except Exception as e:
            return False, str(e)
        return False, "SMTC execution failed"


# ============================================================================
# C++ OOP ARCHITECTURE: MEDIA ENGINE FACADE
# ============================================================================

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

    def __init__(self):
        self._audio_probe: IAudioStreamProbe = WasapiAudioProbe()
        self._smtc_controller: ISMTCSessionController = WindowsSMTCController()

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

    def get_active_playback(self) -> dict | None:
        """
        Intelligently identifies active media playback across the entire system:
        Queries Windows SMTC session manager and cross-references with WASAPI live audio meters.
        """
        smtc_info = self._smtc_controller.get_session_info()
        streams = self._audio_probe.probe_streams()
        streaming_procs = [s for s in streams if s["is_streaming"]]

        if smtc_info:
            is_playing = smtc_info.get("status") == "Playing"
            max_peak = max([s["peak"] for s in streaming_procs], default=0.0)
            return {
                "has_playback": True,
                "app": smtc_info.get("friendly_app", "Media Player"),
                "raw_app": smtc_info.get("app", ""),
                "title": smtc_info.get("title", ""),
                "artist": smtc_info.get("artist", ""),
                "status": smtc_info.get("status", "Unknown"),
                "is_streaming_audio": bool(streaming_procs),
                "peak_audio": max_peak
            }

        if streaming_procs:
            top_stream = max(streaming_procs, key=lambda s: s["peak"])
            p_name = top_stream["name"]
            friendly = p_name.replace(".exe", "")
            return {
                "has_playback": True,
                "app": friendly,
                "raw_app": p_name,
                "title": "",
                "artist": "",
                "status": "Playing",
                "is_streaming_audio": True,
                "peak_audio": top_stream["peak"]
            }

        return None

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

        # 0. Check for matching local media file (video/movie/audio) ONLY if platform is 'auto' and not explicitly online
        explicit_online = (plat in ("youtube", "spotify", "yt")) or any(w in query.lower() for w in ("on youtube", "from youtube", "on spotify", "from spotify", "youtube", "spotify", "yt"))
        if not explicit_online and plat == "auto":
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

                # Broader search across authorized directories - requires HIGH confidence (>= 0.85) to avoid false positives on songs
                matches = file_engine.search_files(cleaned_query, folder_hint=active_folder, limit=3, min_confidence=0.85)
                media_matches = [m for m in matches if m.get("ext", "").lower() in (
                    ".mp4", ".mkv", ".mp3", ".wav", ".flac", ".avi", ".mov", ".wmv"
                )]
                if media_matches:
                    top = media_matches[0]
                    if top.get("confidence", 0) >= 0.85:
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
            # Launch installed Spotify desktop app via Windows AppsFolder & search URI
            subprocess.Popen(["explorer.exe", r"shell:AppsFolder\SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify"])
            time.sleep(0.5)
            subprocess.Popen(["cmd", "/c", "start", "", f"spotify:search:{encoded}"], shell=True)
            time.sleep(1.2)

            # Trigger top track playback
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
                title_matches = re.findall(r'"title":\{"runs":\[\{"text":"(.*?)"\}\]', html)
                if title_matches:
                    video_title = title_matches[0]
        except Exception as e:
            audit_logger.log("play_youtube_fast_resolve", PermissionLevel.READ, "WARNING", details=str(e))

        try:
            subprocess.Popen(["cmd", "/c", "start", "", watch_url], shell=True)
            time.sleep(0.5)
            audit_logger.log("play_youtube", PermissionLevel.NORMAL_CONTROL, "SUCCESS", target=query, details=f"Playing {video_title} ({watch_url})")
            return True, f"playing '{video_title}' on YouTube"
        except Exception as e:
            audit_logger.log("play_youtube", PermissionLevel.NORMAL_CONTROL, "ERROR", target=query, details=str(e))
            return False, str(e)

    def control(self, command: str) -> tuple[bool, str]:
        """
        Cognitive Media Control:
        1. Queries active media playback (SMTC + WASAPI).
        2. Dispatches targeted WinRT transport commands (TryPauseAsync / TryPlayAsync).
        3. Seamlessly falls back to virtual hardware media keys if SMTC is unavailable.
        """
        security_manager.check_permission("media_control", PermissionLevel.NORMAL_CONTROL, target=command)
        cmd = command.lower().strip()

        # Step 1: Detect current active playback info
        playback_info = self.get_active_playback()

        # Check if already in requested state
        if playback_info:
            status = str(playback_info.get("status", "")).lower()
            title = playback_info.get("title", "")
            app = playback_info.get("app", "media player")
            target_desc = f"'{title}'" if title else app

            if cmd in ("pause", "stop") and status in ("paused", "stopped"):
                return True, f"The video ({target_desc}) is already paused, sir."

            if cmd in ("play", "resume") and status in ("playing",):
                return True, f"The video ({target_desc}) is already playing, sir."

        # Step 2: Targeted control via SMTC if pausing or resuming
        if cmd in ("pause", "stop"):
            ok, note = self._smtc_controller.execute_action("pause")
            if ok:
                title = playback_info.get("title") if playback_info else ""
                app = playback_info.get("app") if playback_info else "media player"
                label = f"paused '{title}' in {app}" if title else f"paused playback in {app}"
                audit_logger.log("media_control", PermissionLevel.NORMAL_CONTROL, "SUCCESS", target=cmd, details=label)
                return True, label

        elif cmd in ("play", "resume"):
            ok, note = self._smtc_controller.execute_action("play")
            if ok:
                title = playback_info.get("title") if playback_info else ""
                app = playback_info.get("app") if playback_info else "media player"
                label = f"resumed '{title}' in {app}" if title else f"resumed playback in {app}"
                audit_logger.log("media_control", PermissionLevel.NORMAL_CONTROL, "SUCCESS", target=cmd, details=label)
                return True, label

        # Step 3: Fallback to hardware virtual media key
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
