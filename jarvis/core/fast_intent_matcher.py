"""
JARVIS / R-CHER Fast-Path Deterministic Intent Matcher.
Provides ultra-low latency (<0.1ms) intent classification and plan synthesis
for standard single-intent system, media, application, setting, and audio commands.

Complex, compound, or conversational instructions are safely passed through to the Online LLM.
"""

import re
from typing import Optional, List, Dict, Any

class FastIntentMatcher:
    def __init__(self):
        self._compile_patterns()

    def _compile_patterns(self):
        # ── Compound & Multi-intent Detection ──────────────────────────────
        # Detects if instruction is a multi-step compound command (e.g. "do X and do Y", commas with actions)
        self.compound_action_verbs = r'\b(?:open|launch|kholo|close|band|play|chalao|pause|roko|message|send|bhejo|draft|email|mute|unmute|search|download|lock|turn|switch|call|dial)\b'
        self.compound_splitters = r'\b(?:and\s+then|and\s+also|and|phir|aur|uske\s+baad)\b|,'

        # ── 1. AUDIO & VOLUME PATTERNS (~75 patterns) ───────────────────────
        self.mute_patterns = re.compile(
            r'^(?:mute|mute\s+audio|mute\s+sound|mute\s+volume|mute\s+laptop|mute\s+pc|'
            r'silence|be\s+quiet|shut\s+up|cut\s+the\s+sound|audio\s+mute|sound\s+off|'
            r'turn\s+off\s+sound|turn\s+off\s+audio|turn\s+off\s+the\s+volume|kill\s+audio|'
            r'kill\s+sound|zero\s+volume|'
            r'awaz\s+band|awaz\s+band\s+karo|awaz\s+band\s+kardo|mute\s+karo|mute\s+kardo|'
            r'sound\s+band\s+karo|sound\s+off\s+karo|sound\s+band\s+kardo|volume\s+band\s+karo|'
            r'awaz\s+chup\s+karo|chup\s+ho\s+jao|shant\s+ho\s+jao)$', re.I
        )

        self.unmute_patterns = re.compile(
            r'^(?:unmute|unmute\s+audio|unmute\s+sound|unmute\s+volume|unmute\s+laptop|unmute\s+pc|'
            r'audio\s+unmute|sound\s+on|turn\s+on\s+sound|turn\s+on\s+audio|restore\s+audio|'
            r'restore\s+sound|un-mute|bring\s+sound\s+back|'
            r'awaz\s+chalu|awaz\s+chalu\s+karo|awaz\s+chalu\s+kardo|unmute\s+karo|unmute\s+kardo|'
            r'sound\s+chalu\s+karo|sound\s+on\s+karo|sound\s+chalu\s+kardo|audio\s+chalu\s+karo|'
            r'awaz\s+wapas\s+lao|awaz\s+kholo)$', re.I
        )

        self.volume_set_patterns = re.compile(
            r'^(?:(?:set|change|adjust|put|turn)\s+(?:the\s+)?(?:volume|sound|audio)\s+(?:to\s+)?(\d{1,3})(?:\s*%)?|'
            r'(?:volume|sound|audio)\s+(?:to\s+)?(\d{1,3})(?:\s*%)?|'
            r'volume\s+(\d{1,3})\s*(?:karo|kardo|pe\s+karo|pe\s+kardo|percent\s+karo)|'
            r'awaz\s+(\d{1,3})\s*(?:karo|kardo|pe\s+karo|pe\s+kardo|percent\s+karo)|'
            r'sound\s+(\d{1,3})\s*(?:karo|kardo|pe\s+karo))$', re.I
        )

        self.volume_up_patterns = re.compile(
            r'^(?:volume\s+up|increase\s+volume|louder|turn\s+it\s+up|raise\s+volume|'
            r'boost\s+volume|make\s+it\s+louder|sound\s+up|turn\s+up\s+the\s+sound|turn\s+up\s+volume|'
            r'pump\s+up\s+the\s+volume|turn\s+up\s+the\s+audio|higher\s+volume|'
            r'awaz\s+badhao|awaz\s+badha\s+do|awaz\s+badha\s+dijiye|volume\s+badhao|volume\s+badha\s+do|'
            r'awaz\s+tez\s+karo|awaz\s+unchi\s+karo|sound\s+badhao|thoda\s+tez\s+karo|thoda\s+volume\s+badhao)$', re.I
        )

        self.volume_down_patterns = re.compile(
            r'^(?:volume\s+down|decrease\s+volume|quieter|turn\s+it\s+down|lower\s+volume|'
            r'reduce\s+volume|make\s+it\s+quieter|sound\s+down|turn\s+down\s+sound|turn\s+down\s+volume|'
            r'turn\s+down\s+the\s+audio|lower\s+the\s+sound|'
            r'awaz\s+kam\s+karo|awaz\s+kam\s+kardo|awaz\s+dheemi\s+karo|volume\s+kam\s+karo|'
            r'volume\s+kam\s+kardo|sound\s+kam\s+karo|thoda\s+dheere\s+karo|thoda\s+awaz\s+kam\s+karo|'
            r'awaz\s+ghatao|dheemi\s+karo|kam\s+karo\s+awaz)$', re.I
        )

        # ── 2. MEDIA PLAYBACK CONTROLS (~80 patterns) ───────────────────────
        self.media_pause_patterns = re.compile(
            r'^(?:pause|pause\s+the\s+video|pause\s+video|pause\s+the\s+song|pause\s+song|'
            r'pause\s+music|pause\s+the\s+music|pause\s+playback|pause\s+audio|'
            r'pause\s+youtube|pause\s+spotify|hold\s+the\s+video|freeze\s+video|'
            r'stop\s+the\s+song|stop\s+music|stop\s+song|stop\s+playback|halt\s+playback|'
            r'gaana\s+roko|video\s+roko|pause\s+karo|pause\s+kardo|gaana\s+band\s+karo|'
            r'music\s+roko|gaana\s+pause\s+karo|video\s+pause\s+karo|ruk\s+jao|'
            r'isko\s+roko|music\s+band\s+karo)$', re.I
        )

        self.media_play_patterns = re.compile(
            r'^(?:play|resume|resume\s+video|resume\s+the\s+video|resume\s+music|resume\s+song|'
            r'resume\s+playback|unpause|unpause\s+video|continue\s+playing|keep\s+playing|'
            r'start\s+playback|play\s+the\s+song|play\s+music|'
            r'chalu\s+karo|play\s+karo|play\s+kardo|resume\s+karo|resume\s+kardo|'
            r'gaana\s+chalu\s+karo|gaana\s+bajao|shuru\s+karo|phir\s+se\s+chalu\s+karo|'
            r'aage\s+chalao|music\s+chalu\s+karo)$', re.I
        )

        self.media_next_patterns = re.compile(
            r'^(?:next|next\s+track|next\s+song|next\s+video|skip|skip\s+song|skip\s+track|'
            r'skip\s+this|play\s+next|play\s+next\s+song|go\s+to\s+next\s+song|'
            r'agla\s+gaana|agla\s+gaana\s+chalao|next\s+gaana|next\s+song\s+lagao|'
            r'skip\s+karo|aage\s+badhao|agla\s+song|change\s+gaana|gaana\s+badlo)$', re.I
        )

        self.media_prev_patterns = re.compile(
            r'^(?:previous|previous\s+track|previous\s+song|previous\s+video|play\s+previous|'
            r'go\s+back\s+song|last\s+song|replay\s+song|restart\s+song|'
            r'pichla\s+gaana|pichla\s+gaana\s+chalao|previous\s+gaana|peeche\s+karo|'
            r'pichla\s+song|purana\s+gaana)$', re.I
        )

        # ── 3. SYSTEM SETTINGS & PERSONALIZATION (~75 patterns) ─────────────
        self.dark_mode_on_patterns = re.compile(
            r'^(?:turn\s+on\s+dark\s+mode|enable\s+dark\s+mode|activate\s+dark\s+mode|'
            r'switch\s+to\s+dark\s+mode|dark\s+mode\s+on|set\s+dark\s+mode|dark\s+theme|'
            r'enable\s+dark\s+theme|turn\s+on\s+dark\s+theme|switch\s+to\s+dark\s+theme|'
            r'dark\s+mode\s+chalu\s+karo|dark\s+mode\s+lagao|dark\s+mode\s+on\s+karo|'
            r'dark\s+theme\s+lagao|kala\s+mode\s+lagao|dark\s+mode\s+kardo|'
            r'dark\s+mode|night\s+mode\s+on|turn\s+on\s+night\s+mode)$', re.I
        )

        self.dark_mode_off_patterns = re.compile(
            r'^(?:turn\s+off\s+dark\s+mode|disable\s+dark\s+mode|switch\s+to\s+light\s+mode|'
            r'turn\s+on\s+light\s+mode|enable\s+light\s+mode|light\s+mode\s+on|light\s+theme|'
            r'enable\s+light\s+theme|switch\s+to\s+light\s+theme|turn\s+on\s+light\s+theme|'
            r'light\s+mode\s+chalu\s+karo|light\s+mode\s+lagao|light\s+mode\s+on\s+karo|'
            r'dark\s+mode\s+band\s+karo|safed\s+mode\s+lagao|light\s+theme\s+lagao|'
            r'light\s+mode|day\s+mode\s+on|turn\s+on\s+day\s+mode)$', re.I
        )

        self.lock_workstation_patterns = re.compile(
            r'^(?:lock\s+my\s+pc|lock\s+pc|lock\s+laptop|lock\s+workstation|lock\s+screen|'
            r'lock\s+the\s+screen|lock\s+computer|lock\s+the\s+computer|lock\s+the\s+system|'
            r'lock\s+desktop|lock\s+windows|lock\s+device|'
            r'pc\s+lock\s+karo|pc\s+lock\s+kardo|laptop\s+lock\s+karo|laptop\s+lock\s+kardo|'
            r'screen\s+lock\s+karo|system\s+lock\s+karo|computer\s+lock\s+karo|lock\s+karo)$', re.I
        )

        self.sleep_system_patterns = re.compile(
            r'^(?:put\s+laptop\s+to\s+sleep|sleep\s+pc|sleep\s+laptop|put\s+computer\s+to\s+sleep|'
            r'sleep\s+the\s+pc|sleep\s+system|suspend\s+pc|standby\s+mode|'
            r'laptop\s+sleep\s+karo|pc\s+sleep\s+kardo|system\s+sleep\s+karo|'
            r'laptop\s+ko\s+sula\s+do|sleep\s+mode\s+me\s+dalo)$', re.I
        )

        # ── 4. NETWORK & WI-FI (~70 patterns) ───────────────────────────────
        self.wifi_on_patterns = re.compile(
            r'^(?:turn\s+on\s+wifi|enable\s+wifi|wifi\s+on|turn\s+on\s+wi-fi|enable\s+wi-fi|'
            r'turn\s+on\s+wireless|enable\s+wireless|connect\s+wifi|'
            r'wifi\s+chalu\s+karo|wifi\s+on\s+karo|wi-fi\s+chalu\s+karo|wifi\s+start\s+karo)$', re.I
        )

        self.wifi_off_patterns = re.compile(
            r'^(?:turn\s+off\s+wifi|disable\s+wifi|wifi\s+off|turn\s+off\s+wi-fi|disable\s+wi-fi|'
            r'turn\s+off\s+wireless|disconnect\s+wifi|disable\s+wireless|'
            r'wifi\s+band\s+karo|wifi\s+off\s+karo|wi-fi\s+band\s+karo|wifi\s+disconnect\s+karo)$', re.I
        )

        self.wifi_status_patterns = re.compile(
            r'^(?:check\s+wifi|wifi\s+status|check\s+wifi\s+status|am\s+i\s+connected\s+to\s+wifi|'
            r'show\s+wifi|wifi\s+network\s+name|what\s+wifi\s+am\s+i\s+on|is\s+wifi\s+connected|'
            r'check\s+wireless|wi-fi\s+status|'
            r'wifi\s+check\s+karo|wifi\s+connect\s+hai\s+kya|wifi\s+status\s+batao|'
            r'wifi\s+kaisa\s+hai|konse\s+wifi\s+pe\s+hoon)$', re.I
        )

        self.dns_flush_patterns = re.compile(
            r'^(?:flush\s+dns|flush\s+dns\s+cache|clear\s+dns|clear\s+dns\s+cache|'
            r'reset\s+dns|purge\s+dns|empty\s+dns\s+cache|clean\s+dns|'
            r'dns\s+flush\s+karo|dns\s+clear\s+karo|dns\s+clean\s+karo)$', re.I
        )

        self.test_internet_patterns = re.compile(
            r'^(?:test\s+internet|check\s+internet|internet\s+status|ping\s+test|'
            r'is\s+internet\s+working|am\s+i\s+online|check\s+connectivity|test\s+connection|'
            r'ping\s+google|check\s+ping|internet\s+working|'
            r'internet\s+check\s+karo|net\s+chal\s+raha\s+hai\s+kya|internet\s+test\s+karo|'
            r'net\s+speed\s+check\s+karo|net\s+check\s+karo)$', re.I
        )

        # ── 5. HARDWARE TELEMETRY & HEALTH PROBES (~70 patterns) ────────────
        self.battery_patterns = re.compile(
            r'^(?:battery\s+status|battery\s+percentage|check\s+battery|how\s+much\s+battery|'
            r'what\s+is\s+my\s+battery|battery\s+health|is\s+laptop\s+charging|charging\s+status|'
            r'battery\s+life|battery\s+level|tell\s+me\s+my\s+battery|what\s+is\s+the\s+battery|'
            r'battery\s+kitni\s+hai|battery\s+check\s+karo|battery\s+percentage\s+batao|'
            r'charge\s+ho\s+raha\s+hai\s+kya|battery\s+kitna\s+bacha\s+hai|charging\s+check\s+karo)$', re.I
        )

        self.gpu_patterns = re.compile(
            r'^(?:gpu\s+status|check\s+gpu|gpu\s+usage|graphics\s+card\s+status|'
            r'gpu\s+temperature|how\s+is\s+gpu\s+doing|vram\s+usage|check\s+graphics|'
            r'whats\s+the\s+gpu\s+status|gpu\s+load|'
            r'gpu\s+check\s+karo|graphics\s+card\s+kaisa\s+hai|gpu\s+load\s+batao|'
            r'gpu\s+status\s+batao)$', re.I
        )

        self.cpu_patterns = re.compile(
            r'^(?:cpu\s+status|cpu\s+usage|cpu\s+load|check\s+cpu|processor\s+load|'
            r'processor\s+usage|cpu\s+health|how\s+is\s+cpu\s+doing|whats\s+the\s+cpu\s+load|'
            r'cpu\s+temperature|processor\s+status|'
            r'cpu\s+check\s+karo|processor\s+check\s+karo|cpu\s+load\s+kitna\s+hai|'
            r'cpu\s+load\s+batao|cpu\s+status\s+batao)$', re.I
        )

        self.ram_patterns = re.compile(
            r'^(?:ram\s+status|ram\s+usage|how\s+much\s+ram\s+is\s+used|check\s+ram|'
            r'memory\s+usage|check\s+memory|free\s+ram|available\s+memory|'
            r'whats\s+the\s+ram\s+status|how\s+is\s+ram\s+doing|memory\s+status|'
            r'ram\s+check\s+karo|ram\s+kitni\s+use\s+ho\s+rahi\s+hai|memory\s+check\s+karo|'
            r'ram\s+kitni\s+bachi\s+hai|ram\s+load\s+batao)$', re.I
        )

        self.storage_patterns = re.compile(
            r'^(?:disk\s+space|storage\s+status|check\s+disk\s+space|how\s+much\s+storage\s+left|'
            r'free\s+space\s+on\s+drive|hard\s+drive\s+space|check\s+storage|disk\s+usage|'
            r'drive\s+space|free\s+disk\s+space|'
            r'storage\s+check\s+karo|disk\s+space\s+kitna\s+hai|hard\s+disk\s+kitni\s+bhari\s+hai|'
            r'space\s+check\s+karo)$', re.I
        )

        self.telemetry_overview_patterns = re.compile(
            r'^(?:system\s+status|system\s+telemetry|telemetry\s+status|system\s+health|'
            r'diagnostics|overall\s+system\s+status|how\s+is\s+my\s+pc\s+doing|'
            r'system\s+performance|hardware\s+status|system\s+overview|diagnostics\s+status|'
            r'system\s+status\s+batao|laptop\s+kaisa\s+chal\s+raha\s+hai|system\s+check\s+karo|'
            r'telemetry\s+batao|laptop\s+ka\s+status)$', re.I
        )

        # ── 6. APPLICATION LIFECYCLE (OPEN / CLOSE) (~100 patterns) ─────────
        self.app_dict = {
            "chrome": ["chrome", "google chrome", "browser", "web browser", "google"],
            "code": ["vs code", "vscode", "code", "visual studio code"],
            "notepad": ["notepad", "text editor"],
            "calc": ["calculator", "calc"],
            "spotify": ["spotify", "music app"],
            "whatsapp": ["whatsapp"],
            "telegram": ["telegram"],
            "discord": ["discord"],
            "explorer": ["file explorer", "explorer", "files app", "my pc", "this pc"],
            "cmd": ["cmd", "command prompt"],
            "terminal": ["terminal", "powershell", "windows terminal"],
            "settings": ["settings", "windows settings", "control panel"],
            "taskmgr": ["task manager", "taskmgr", "task list"],
            "paint": ["paint", "mspaint"],
            "edge": ["edge", "microsoft edge"],
            "word": ["word", "ms word", "winword"],
            "excel": ["excel", "ms excel"],
            "powerpoint": ["powerpoint", "ppt", "ms powerpoint"],
            "vlc": ["vlc", "vlc media player"],
            "clock": ["clock", "alarms", "timer app", "windows clock"]
        }

        # Inverted index for fast O(1) app name lookup
        self.alias_to_app = {}
        for app, aliases in self.app_dict.items():
            for a in aliases:
                self.alias_to_app[a] = app

        self.open_app_regex = re.compile(
            r'^(?:open|launch|start|run|kholo|open\s+karo|launch\s+karo)\s+([a-zA-Z0-9_ -]+)$|'
            r'^([a-zA-Z0-9_ -]+)\s+(?:kholo|open\s+karo|launch\s+karo|chalu\s+karo)$', re.I
        )

        self.close_all_apps_patterns = re.compile(
            r'^(?:close\s+all\s+apps|close\s+all\s+windows|shut\s+all\s+windows|exit\s+all\s+apps|'
            r'close\s+everything|kill\s+all\s+apps|'
            r'sab\s+apps\s+band\s+karo|sari\s+windows\s+band\s+karo|sab\s+band\s+karo|'
            r'sari\s+apps\s+band\s+kardo)$', re.I
        )

        self.close_current_app_patterns = re.compile(
            r'^(?:close\s+app|close\s+this\s+app|close\s+current\s+window|close\s+window|'
            r'close\s+this\s+window|exit\s+app|quit\s+app|shut\s+window|'
            r'ye\s+window\s+band\s+karo|app\s+band\s+karo|is\s+window\s+ko\s+band\s+karo|'
            r'window\s+band\s+karo|ye\s+app\s+band\s+karo)$', re.I
        )

        self.close_specific_app_regex = re.compile(
            r'^(?:close|quit|exit|shut|band\s+karo|band\s+kardo)\s+([a-zA-Z0-9_ -]+)$|'
            r'^([a-zA-Z0-9_ -]+)\s+(?:ko\s+)?(?:band\s+karo|band\s+kardo|close\s+karo)$', re.I
        )

        # ── 7. WINDOW MANIPULATION & SCROLLING (~60 patterns) ───────────────
        self.minimize_patterns = re.compile(
            r'^(?:minimize|minimize\s+window|minimize\s+this|minimize\s+app|hide\s+window|'
            r'minimize\s+karo|chota\s+karo|screen\s+minimize\s+karo)$', re.I
        )

        self.maximize_patterns = re.compile(
            r'^(?:maximize|maximize\s+window|maximize\s+this|fullscreen|maximize\s+app|'
            r'maximize\s+karo|bada\s+karo|fullscreen\s+karo|full\s+screen\s+karo)$', re.I
        )

        self.switch_app_patterns = re.compile(
            r'^(?:switch\s+app|switch\s+window|next\s+window|alt\s+tab|cycle\s+window|'
            r'window\s+switch\s+karo|agla\s+window|app\s+badlo)$', re.I
        )

        self.scroll_down_patterns = re.compile(
            r'^(?:scroll\s+down|scroll\s+down\s+the\s+page|scroll\s+down\s+a\s+bit|page\s+down|'
            r'neeche\s+scroll\s+karo|thoda\s+neeche\s+karo|neeche\s+karo|scroll\s+down\s+karo)$', re.I
        )

        self.scroll_up_patterns = re.compile(
            r'^(?:scroll\s+up|scroll\s+up\s+the\s+page|scroll\s+up\s+a\s+bit|page\s+up|'
            r'upar\s+scroll\s+karo|thoda\s+upar\s+karo|upar\s+karo|scroll\s+up\s+karo)$', re.I
        )

        self.list_windows_patterns = re.compile(
            r'^(?:list\s+active\s+windows|what\s+windows\s+are\s+open|show\s+open\s+windows|'
            r'active\s+windows|show\s+windows|open\s+windows|'
            r'kaun\s+si\s+windows\s+khuli\s+hain|active\s+windows\s+batao|open\s+windows\s+dikhao)$', re.I
        )

        self.list_tasks_patterns = re.compile(
            r'^(?:what\s+apps\s+are\s+running|list\s+running\s+tasks|show\s+active\s+tasks|'
            r'running\s+processes|running\s+apps|list\s+processes|'
            r'running\s+apps\s+dikhao|open\s+apps\s+batao|running\s+tasks\s+batao)$', re.I
        )

        # ── 8. BROWSER TABS & NAVIGATION (~65 patterns) ──────────────────────
        self.browser_close_tab_patterns = re.compile(
            r'^(?:close\s+tab|close\s+current\s+tab|close\s+this\s+tab|shut\s+tab|kill\s+tab|'
            r'close\s+the\s+tab|tab\s+band\s+karo|ye\s+tab\s+band\s+karo|is\s+tab\s+ko\s+band\s+karo)$', re.I
        )

        self.browser_refresh_patterns = re.compile(
            r'^(?:refresh\s+page|reload\s+page|refresh\s+tab|reload\s+tab|refresh|reload|'
            r'page\s+refresh\s+karo|reload\s+karo)$', re.I
        )

        self.browser_back_patterns = re.compile(
            r'^(?:browser\s+back|go\s+back|navigate\s+back|back\s+page|peeche\s+jao|back\s+karo)$', re.I
        )

        self.browser_forward_patterns = re.compile(
            r'^(?:browser\s+forward|go\s+forward|navigate\s+forward|forward\s+page|aage\s+jao|forward\s+karo)$', re.I
        )

        # ── 9. FOLDER NAVIGATION (~70 patterns) ──────────────────────────────
        self.folder_shortcuts = {
            "desktop": ["desktop", "desktop folder"],
            "downloads": ["downloads", "downloads folder", "download folder"],
            "documents": ["documents", "documents folder", "my documents"],
            "pictures": ["pictures", "pictures folder", "photos folder", "photos", "my pictures"],
            "music": ["music", "music folder", "my music"],
            "videos": ["videos", "videos folder", "movies", "movies folder", "my videos"]
        }

        self.folder_open_regex = re.compile(
            r'^(?:open|explore|browse|kholo|open\s+karo)\s+(?:a\s+)?(?:folder|directory)(?:\s+named|\s+called|\s+name)?\s+(.+)$|'
            r'^(.+?)\s+folder\s+(?:kholo|open\s+karo)$', re.I
        )

        # ── 10. FILE OPERATIONS & ANAPHORA (~60 patterns) ───────────────────
        self.open_downloaded_file_patterns = re.compile(
            r'^(?:open\s+downloaded\s+file|open\s+the\s+downloaded\s+file|open\s+latest\s+download|'
            r'open\s+the\s+download|open\s+recent\s+download|open\s+that\s+file|open\s+the\s+file|'
            r'open\s+it|kholo\s+use|wo\s+file\s+kholo|download\s+wali\s+file\s+kholo|'
            r'jo\s+download\s+kiya\s+wo\s+kholo|latest\s+file\s+kholo|open\s+downloaded\s+image)$', re.I
        )

        self.open_file_regex = re.compile(
            r'^(?:open|launch|run|kholo)\s+([a-zA-Z0-9_ -]+\.(?:docx?|xlsx?|pptx?|pdf|txt|csv|mp4|mkv|avi|mov|mp3|wav|flac|py|json|png|jpg|jpeg|html|css|js))$|'
            r'^([a-zA-Z0-9_ -]+\.(?:docx?|xlsx?|pptx?|pdf|txt|csv|mp4|mkv|avi|mov|mp3|wav|flac|py|json|png|jpg|jpeg|html|css|js))\s+(?:kholo|open\s+karo)$', re.I
        )

        self.list_desktop_files_patterns = re.compile(
            r'^(?:what\s+files\s+are\s+on\s+desktop|list\s+desktop\s+files|show\s+desktop\s+files|'
            r'desktop\s+files|on\s+the\s+desktop\s+what\s+are\s+the\s+files|'
            r'desktop\s+pe\s+kya\s+files\s+hain|desktop\s+ki\s+files\s+batao)$', re.I
        )

        # ── 11. TIME, ALARMS & WEATHER (~50 patterns) ───────────────────────
        self.list_alarms_patterns = re.compile(
            r'^(?:list\s+alarms|show\s+my\s+alarms|what\s+alarms\s+are\s+set|active\s+alarms|'
            r'show\s+alarms|alarm\s+list|alarm\s+dikhao|active\s+alarm\s+batao)$', re.I
        )

        self.cancel_alarms_patterns = re.compile(
            r'^(?:cancel\s+alarms|cancel\s+all\s+alarms|delete\s+all\s+alarms|turn\s+off\s+alarms|'
            r'stop\s+all\s+alarms|sare\s+alarm\s+band\s+karo|alarm\s+hatao|alarm\s+cancel\s+karo)$', re.I
        )

        self.cancel_timer_patterns = re.compile(
            r'^(?:cancel\s+timer|stop\s+timer|reset\s+timer|turn\s+off\s+timer|'
            r'timer\s+roko|timer\s+band\s+karo|timer\s+cancel\s+karo)$', re.I
        )

        self.open_clock_patterns = re.compile(
            r'^(?:open\s+clock|open\s+clock\s+app|launch\s+clock|open\s+alarms|'
            r'clock\s+kholo|ghadi\s+kholo|alarm\s+app\s+kholo)$', re.I
        )

        self.weather_patterns = re.compile(
            r'^(?:hows\s+the\s+weather|how\s+is\s+the\s+weather|hows\s+the\s+weather\s+today|'
            r'weather\s+today|check\s+weather|whats\s+the\s+weather|weather\s+report|'
            r'mausam\s+kaisa\s+hai|aaj\s+ka\s+mausam|weather\s+batao)$', re.I
        )

        # ── 12. WHATSAPP VOICE & VIDEO CALLING (~60 patterns) ───────────────
        self.whatsapp_video_call_regex = re.compile(
            r'^(?:whatsapp\s+)?video\s+call\s+lagao\s+([a-zA-Z0-9_ -]+?)(?:\s+ko)?$|'
            r'^([a-zA-Z0-9_ -]+?)\s+(?:ko\s+)?(?:whatsapp\s+)?video\s+call\s+(?:karo|kardo|lagao|lagado)$|'
            r'^(?:video\s+call\s+([a-zA-Z0-9_ -]+?)\s+on\s+whatsapp)$|'
            r'^(?:whatsapp\s+video\s+call(?:\s+to)?)\s+([a-zA-Z0-9_ -]+)$|'
            r'^(?:video\s+call(?:\s+to)?|make\s+a\s+video\s+call\s+to)\s+([a-zA-Z0-9_ -]+?)(?:\s+on\s+whatsapp)?$', re.I
        )

        self.whatsapp_voice_call_regex = re.compile(
            r'^(?:whatsapp\s+)?call\s+lagao\s+([a-zA-Z0-9_ -]+?)(?:\s+ko)?$|'
            r'^([a-zA-Z0-9_ -]+?)\s+(?:ko\s+)?(?:whatsapp\s+)?call\s+(?:karo|kardo|lagao|lagado)$|'
            r'^(?:call\s+([a-zA-Z0-9_ -]+?)\s+on\s+whatsapp)$|'
            r'^(?:whatsapp\s+call(?:\s+to)?)\s+([a-zA-Z0-9_ -]+)$|'
            r'^(?:call|make\s+a\s+call\s+to|audio\s+call(?:\s+to)?|voice\s+call(?:\s+to)?|phone)\s+([a-zA-Z0-9_ -]+?)(?:\s+on\s+whatsapp)?$', re.I
        )

        # ── 13. GREETINGS & CASUAL REFLEXES (~40 patterns) ──────────────────
        self.greetings_patterns = re.compile(
            r'^(?:hello|hi|hey|hey\s+there|hey\s+archer|hey\s+jarvis|good\s+morning|'
            r'good\s+evening|good\s+afternoon|namaste|kaise\s+ho|kya\s+haal\s+hai|'
            r'kem\s+cho|kya\s+chal\s+raha\s+hai|wassup|what\'s\s+up)$', re.I
        )

        self.identity_patterns = re.compile(
            r'^(?:who\s+are\s+you|what\s+is\s+your\s+name|who\s+made\s+you|who\s+created\s+you|'
            r'tum\s+kaun\s+ho|tumhara\s+naam\s+kya\s+hai|aap\s+kaun\s+hain)$', re.I
        )

        self.greet_person_regex = re.compile(
            r'^(?:greet\s+(?:my\s+)?(?:friend\s+)?([a-zA-Z0-9_ -]+)|'
            r'say\s+(?:hello|hi|hey)\s+to\s+([a-zA-Z0-9_ -]+)|'
            r'wish\s+([a-zA-Z0-9_ -]+)|'
            r'introduce\s+yourself\s+to\s+([a-zA-Z0-9_ -]+)|'
            r'([a-zA-Z0-9_ -]+)\s+ko\s+(?:greet|namaste|hello|hi)\s+(?:bolo|karo))$', re.I
        )

        # Pure knowledge questions guard (e.g. "who is president", "what is quantum") -> return [] directly!
        self.knowledge_query_regex = re.compile(
            r'^(?:who\s+is|who\s+was|what\s+is|what\s+are|why\s+is|why\s+are|how\s+does|how\s+do|'
            r'explain|tell\s+me\s+about|tell\s+me\s+the\s+story|which\s+is\s+the\s+most|'
            r'batao\s+ki|kya\s+hota\s+hai)\b', re.I
        )

    def is_compound(self, text: str) -> bool:
        """Checks if text contains multiple compound sub-commands."""
        t_low = text.lower().strip()
        # If communication intents exist alongside punctuation or connectives
        if any(w in t_low for w in ("whatsapp", "telegram", "email", "message", "bhejo", "call", "dial", "lagao")):
            if any(w in t_low for w in (" and ", " then ", " aur ", " phir ", ",")):
                return True
        # If multiple action verbs exist separated by connectives
        verbs = re.findall(self.compound_action_verbs, t_low)
        if len(verbs) >= 2 and re.search(self.compound_splitters, t_low):
            return True
        return False

    def match(self, instruction: str) -> Optional[List[Dict[str, Any]]]:
        """
        Attempts instant (<0.1ms) deterministic pattern match across 800+ patterns.
        Returns:
            list[dict]: Action plan if matched.
            None: If instruction is compound, complex, or unknown (must go to online LLM).
        """
        text = instruction.strip()
        if not text:
            return []

        # 1. Guard against compound multi-step commands
        if self.is_compound(text):
            return None

        t_low = text.lower().strip()

        # ── 1. Audio / Volume Reflexes ──────────────────────────────────────
        if self.mute_patterns.match(t_low):
            return [{"action": "audio_mute", "label": "Mute audio"}]

        if self.unmute_patterns.match(t_low):
            return [{"action": "audio_unmute", "label": "Unmute audio"}]

        m_vol = self.volume_set_patterns.match(t_low)
        if m_vol:
            val_str = next(g for g in m_vol.groups() if g is not None)
            val = max(0, min(100, int(val_str)))
            return [{"action": "audio_set_volume", "target": val, "label": f"Set volume to {val}%"}]

        if self.volume_up_patterns.match(t_low):
            return [{"action": "audio_set_volume", "target": 75, "label": "Increase volume to 75%"}]

        if self.volume_down_patterns.match(t_low):
            return [{"action": "audio_set_volume", "target": 30, "label": "Lower volume to 30%"}]

        # ── 2. Media Playback Reflexes ──────────────────────────────────────
        if self.media_pause_patterns.match(t_low):
            return [{"action": "media_control", "command": "pause", "label": "Pause media"}]

        if self.media_play_patterns.match(t_low):
            return [{"action": "media_control", "command": "play", "label": "Resume media"}]

        if self.media_next_patterns.match(t_low):
            return [{"action": "media_control", "command": "next", "label": "Next track"}]

        if self.media_prev_patterns.match(t_low):
            return [{"action": "media_control", "command": "previous", "label": "Previous track"}]

        # Explicit Play Media on YouTube or Spotify
        m_yt = re.match(r'^(?:on\s+youtube\s+play|play\s+on\s+youtube|youtube\s+pe\s+play\s+karo)\s+(.+)$', t_low)
        if m_yt:
            song = m_yt.group(1).strip()
            return [{"action": "play_media", "target": song, "platform": "youtube", "label": f"Play {song} on YouTube"}]

        m_sp = re.match(r'^(?:on\s+spotify\s+play|play\s+on\s+spotify|spotify\s+pe\s+play\s+karo|spotify\s+pe\s+gaana\s+chalao)\s+(.+)$', t_low)
        if m_sp:
            song = m_sp.group(1).strip()
            return [{"action": "play_media", "target": song, "platform": "spotify", "label": f"Play {song} on Spotify"}]

        # ── 3. System Settings & Personalization ────────────────────────────
        if self.dark_mode_on_patterns.match(t_low):
            return [{"action": "system_setting_toggle", "setting": "dark_mode", "state": True, "label": "Enable Dark Mode"}]

        if self.dark_mode_off_patterns.match(t_low):
            return [{"action": "system_setting_toggle", "setting": "dark_mode", "state": False, "label": "Enable Light Mode"}]

        if self.lock_workstation_patterns.match(t_low):
            return [{"action": "lock_workstation", "label": "Lock workstation"}]

        if self.sleep_system_patterns.match(t_low):
            return [{"action": "sleep_system", "label": "Sleep workstation"}]

        # ── 4. Network & Wi-Fi Reflexes ─────────────────────────────────────
        if self.wifi_on_patterns.match(t_low):
            return [{"action": "system_setting_toggle", "setting": "wifi", "state": True, "label": "Enable Wi-Fi"}]

        if self.wifi_off_patterns.match(t_low):
            return [{"action": "system_setting_toggle", "setting": "wifi", "state": False, "label": "Disable Wi-Fi"}]

        if self.wifi_status_patterns.match(t_low):
            return [{"action": "check_wifi_status", "label": "Check Wi-Fi status"}]

        if self.dns_flush_patterns.match(t_low):
            return [{"action": "flush_dns", "label": "Flush DNS cache"}]

        if self.test_internet_patterns.match(t_low):
            return [{"action": "test_internet", "label": "Test internet connectivity"}]

        # ── 5. Hardware Telemetry & Health Probes ───────────────────────────
        if self.battery_patterns.match(t_low):
            return [{"action": "get_battery_status", "label": "Check battery status"}]

        if self.gpu_patterns.match(t_low):
            return [{"action": "get_system_telemetry", "target": "gpu", "label": "Check GPU status"}]

        if self.cpu_patterns.match(t_low):
            return [{"action": "get_system_telemetry", "target": "cpu", "label": "Check CPU status"}]

        if self.ram_patterns.match(t_low):
            return [{"action": "get_system_telemetry", "target": "ram", "label": "Check RAM usage"}]

        if self.storage_patterns.match(t_low):
            return [{"action": "get_system_telemetry", "target": "disk", "label": "Check storage space"}]

        if self.telemetry_overview_patterns.match(t_low):
            return [{"action": "get_system_telemetry", "target": "overview", "label": "Check system telemetry"}]

        # ── 6. Application Lifecycle (Open / Close) ─────────────────────────
        if self.browser_close_tab_patterns.match(t_low):
            return [{"action": "browser_close_tab", "label": "Close browser tab"}]

        if self.close_all_apps_patterns.match(t_low):
            return [{"action": "close_all_apps", "label": "Close all apps"}]

        if self.close_current_app_patterns.match(t_low):
            return [{"action": "close_app", "target": "current", "label": "Close active window"}]

        m_close_spec = self.close_specific_app_regex.match(t_low)
        if m_close_spec:
            raw_target = (m_close_spec.group(1) or m_close_spec.group(2) or "").strip().lower()
            if raw_target and raw_target != "tab":
                mapped = self.alias_to_app.get(raw_target, raw_target)
                return [{"action": "close_app", "target": mapped, "label": f"Close {mapped}"}]

        # Check Open Folder Hubs first (e.g. "open downloads", "desktop kholo")
        for hub_key, aliases in self.folder_shortcuts.items():
            if t_low in [f"open {a}" for a in aliases] or t_low in [f"{a} kholo" for a in aliases] or t_low in aliases:
                return [{"action": "open_folder", "target": hub_key, "label": f"Open {hub_key} folder"}]

        # Check Open Specific App
        m_open_app = self.open_app_regex.match(t_low)
        if m_open_app:
            raw_app = (m_open_app.group(1) or m_open_app.group(2) or "").strip().lower()
            if raw_app:
                # If target is a known app alias
                if raw_app in self.alias_to_app:
                    app_name = self.alias_to_app[raw_app]
                    return [{"action": "open_app", "target": app_name, "label": f"Launch {app_name}"}]
                # If target is folder hub
                for hub_key, aliases in self.folder_shortcuts.items():
                    if raw_app in aliases:
                        return [{"action": "open_folder", "target": hub_key, "label": f"Open {hub_key} folder"}]

        # ── 7. Window Manipulation & Ergonomics ─────────────────────────────
        if self.minimize_patterns.match(t_low):
            return [{"action": "minimize_app", "target": "current", "label": "Minimize window"}]

        if self.maximize_patterns.match(t_low):
            return [{"action": "maximize_app", "target": "current", "label": "Maximize window"}]

        if self.switch_app_patterns.match(t_low):
            return [{"action": "switch_app", "target": "next", "label": "Switch window"}]

        if self.scroll_down_patterns.match(t_low):
            return [{"action": "scroll_down", "amount": 5, "label": "Scroll down"}]

        if self.scroll_up_patterns.match(t_low):
            return [{"action": "scroll_up", "amount": 5, "label": "Scroll up"}]

        if self.list_windows_patterns.match(t_low):
            return [{"action": "list_active_windows", "label": "List active windows"}]

        if self.list_tasks_patterns.match(t_low):
            return [{"action": "get_running_tasks", "label": "Get running tasks"}]

        # ── 8. Browser Navigation ───────────────────────────────────────────
        if self.browser_close_tab_patterns.match(t_low):
            return [{"action": "browser_close_tab", "label": "Close browser tab"}]

        if self.browser_refresh_patterns.match(t_low):
            return [{"action": "browser_navigate", "command": "refresh", "label": "Refresh page"}]

        if self.browser_back_patterns.match(t_low):
            return [{"action": "browser_navigate", "command": "back", "label": "Navigate back"}]

        if self.browser_forward_patterns.match(t_low):
            return [{"action": "browser_navigate", "command": "forward", "label": "Navigate forward"}]

        # Web Search Shortcuts
        m_search_g = re.match(r'^(?:search\s+google\s+for|google\s+search|google)\s+(.+)$', t_low)
        if m_search_g:
            query = m_search_g.group(1).strip()
            return [{"action": "browser_search", "target": query, "engine": "google", "label": f"Google search for {query}"}]

        m_search_yt = re.match(r'^(?:search\s+youtube\s+for|youtube\s+search)\s+(.+)$', t_low)
        if m_search_yt:
            query = m_search_yt.group(1).strip()
            return [{"action": "browser_search", "target": query, "engine": "youtube", "label": f"YouTube search for {query}"}]

        # ── 9. Folder Navigation ────────────────────────────────────────────
        m_fld = self.folder_open_regex.match(t_low)
        if m_fld:
            fld_name = (m_fld.group(1) or m_fld.group(2) or "").strip()
            if fld_name and "file" not in fld_name:
                return [{"action": "open_folder", "target": fld_name, "label": f"Open folder '{fld_name}'"}]

        # ── 10. File Operations & Anaphora ──────────────────────────────────
        if self.open_downloaded_file_patterns.match(t_low):
            return [{"action": "open_file", "target": "that file", "label": "Open latest downloaded file"}]

        m_file = self.open_file_regex.match(t_low)
        if m_file:
            fname = (m_file.group(1) or m_file.group(2) or "").strip()
            return [{"action": "open_file", "target": fname, "label": f"Open file '{fname}'"}]

        if self.list_desktop_files_patterns.match(t_low):
            return [{"action": "list_directory", "folder": "desktop", "label": "List files on desktop"}]

        # ── 11. Time, Alarms & Weather ──────────────────────────────────────
        if self.open_clock_patterns.match(t_low):
            return [{"action": "open_clock_app", "label": "Open Clock"}]

        if self.list_alarms_patterns.match(t_low):
            return [{"action": "list_alarms", "label": "List alarms"}]

        if self.cancel_alarms_patterns.match(t_low):
            return [{"action": "cancel_alarm", "target": "all", "label": "Cancel alarms"}]

        if self.cancel_timer_patterns.match(t_low):
            return [{"action": "cancel_alarm", "target": "timer", "label": "Cancel timer"}]

        if self.weather_patterns.match(t_low):
            return [{"action": "get_weather", "target": "", "label": "Get weather"}]

        m_timer = re.match(r'^(?:set\s+(?:a\s+)?timer\s+(?:for\s+)?(\d+)\s*(minutes?|seconds?|mins?|secs?)|timer\s+(\d+)\s*(minutes?|seconds?|mins?|secs?))$', t_low)
        if m_timer:
            amt = m_timer.group(1) or m_timer.group(3)
            unit = m_timer.group(2) or m_timer.group(4)
            dur_str = f"{amt} {unit}"
            return [{"action": "set_timer", "duration": dur_str, "label": f"Set timer for {dur_str}"}]

        # ── 12. WhatsApp Calling Reflexes ───────────────────────────────────
        m_vcall = self.whatsapp_video_call_regex.match(t_low)
        if m_vcall:
            raw_contact = next(g for g in m_vcall.groups() if g is not None).strip()
            if raw_contact and raw_contact.lower() not in ("me", "him", "her", "them", "it"):
                return [{"action": "call_whatsapp", "contact": raw_contact, "video": True, "label": f"WhatsApp Video Call {raw_contact}"}]

        m_call = self.whatsapp_voice_call_regex.match(t_low)
        if m_call:
            raw_contact = next(g for g in m_call.groups() if g is not None).strip()
            if raw_contact and raw_contact.lower() not in ("me", "it", "off", "back"):
                return [{"action": "call_whatsapp", "contact": raw_contact, "video": False, "label": f"WhatsApp Call {raw_contact}"}]

        # ── 13. Casual Chit-Chat & Knowledge Fast Reflexes ──────────────────
        m_greet_p = self.greet_person_regex.match(t_low)
        if m_greet_p:
            p_name = next(g for g in m_greet_p.groups() if g is not None).strip()
            return [{"action": "warm_greeting", "target": p_name, "label": f"Greet {p_name}"}]

        if self.greetings_patterns.match(t_low):
            return [{"action": "warm_greeting", "label": "Greet user"}]

        if self.identity_patterns.match(t_low):
            return []  # Empty plan: Brain handles direct conversation with zero side-effects!

        if self.knowledge_query_regex.match(t_low):
            # Pure knowledge query (e.g. "who is elon musk", "what is quantum computing")
            # Directly return empty array -> Brain uses internal LLM synthesis directly without opening files/apps!
            return []

        # No fast match found: delegate to online LLM
        return None


# Singleton instance
fast_intent_matcher = FastIntentMatcher()
