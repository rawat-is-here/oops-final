"""
JARVIS / R-CHER Alarm & Timer Engine:
Full Windows system-level integration with:
1. Windows Task Scheduler (schtasks.exe) for persistent OS alarms.
2. Native Windows 10/11 Toast Notification Banners in Action Center.
3. Windows Clock App integration (ms-clock:).
4. Audio chimes, SAPI voice alerts, and asynchronous timers.
"""
import os
import re
import time
import base64
import datetime
import threading
import subprocess
try:
    import winsound
except ImportError:
    winsound = None

from jarvis.config.security_policy import security_manager, PermissionLevel
from jarvis.memory.audit_logger import audit_logger
from jarvis.perception.voice_output import voice_output

class AlarmEngine:
    def __init__(self):
        self.active_items = {}  # {item_id: dict}
        self.lock = threading.Lock()
        self._counter = 1

    @staticmethod
    def send_windows_toast(title: str, message: str):
        """
        Pushes a real, native Windows 10/11 Toast Notification banner into the Windows Action Center.
        Uses PowerShell WinRT ToastNotificationManager with Base64 encoding.
        """
        try:
            ps_code = f"""
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
$template = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02)
$text = $template.GetElementsByTagName('text')
$text.Item(0).InnerText = '{title}'
$text.Item(1).InnerText = '{message}'
$toast = [Windows.UI.Notifications.ToastNotification]::new($template)
$appId = '{{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}}\\WindowsPowerShell\\v1.0\\powershell.exe'
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($appId).Show($toast)
[System.Media.SystemSounds]::Exclamation.Play()
"""
            b64 = base64.b64encode(ps_code.encode("utf-16le")).decode("ascii")
            subprocess.Popen(
                ["powershell.exe", "-NoProfile", "-WindowStyle", "Hidden", "-EncodedCommand", b64],
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            )
        except Exception as e:
            print(f"[AlarmEngine Toast Error] {e}")

    @staticmethod
    def schedule_windows_system_task(task_name: str, target_dt: datetime.datetime, title: str, message: str) -> bool:
        """
        Creates a native scheduled task in the Windows Task Scheduler (schtasks.exe).
        This persists even if Python, R-CHER, or the terminal is closed!
        """
        try:
            from jarvis.config.settings import DATA_DIR
            st_time = target_dt.strftime("%H:%M")
            sd_date = target_dt.strftime("%d/%m/%Y")

            # Save concise PowerShell script file to avoid schtasks 260 character /TR limit
            script_path = DATA_DIR / f"{task_name}.ps1"
            ps_content = f"""[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
$template = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02)
$text = $template.GetElementsByTagName('text')
$text.Item(0).InnerText = '{title}'
$text.Item(1).InnerText = '{message}'
$toast = [Windows.UI.Notifications.ToastNotification]::new($template)
$appId = '{{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}}\\WindowsPowerShell\\v1.0\\powershell.exe'
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($appId).Show($toast)
[System.Media.SystemSounds]::Exclamation.Play()
$voice = New-Object -ComObject SAPI.SpVoice
$voice.Speak('{message}')
"""
            with open(script_path, "w", encoding="utf-8") as f:
                f.write(ps_content)

            tr_cmd = f'powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "{script_path}"'

            cmd = [
                "schtasks", "/Create",
                "/SC", "ONCE",
                "/TN", task_name,
                "/TR", tr_cmd,
                "/ST", st_time,
                "/SD", sd_date,
                "/F"
            ]
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode == 0:
                print(f"[AlarmEngine schtasks] Created Windows Scheduled Task '{task_name}' for {st_time} on {sd_date}")
                return True
            else:
                print(f"[AlarmEngine schtasks Warning] {res.stderr.strip() or res.stdout.strip()}")
                return False
        except Exception as e:
            print(f"[AlarmEngine schtasks Error] {e}")
            return False

    @staticmethod
    def remove_windows_system_task(task_name: str) -> bool:
        """Deletes a scheduled task from the Windows Task Scheduler and removes its script file."""
        try:
            from jarvis.config.settings import DATA_DIR
            script_path = DATA_DIR / f"{task_name}.ps1"
            if script_path.exists():
                try:
                    os.remove(script_path)
                except Exception:
                    pass

            cmd = ["schtasks", "/Delete", "/TN", task_name, "/F"]
            res = subprocess.run(cmd, capture_output=True, text=True)
            return res.returncode == 0
        except Exception:
            return False

    @staticmethod
    def parse_time_string(raw: str) -> tuple[int, int] | None:
        """Parses a natural language time string into (hour, minute) [24h]."""
        text = str(raw).lower().strip()
        if "noon" in text:
            return 12, 0
        if "midnight" in text:
            return 0, 0

        # Pattern 1: HH:MM (AM/PM optional)
        m = re.search(r'\b(\d{1,2})\s*[:\.]\s*(\d{2})\s*(am|pm)?\b', text)
        if m:
            hr = int(m.group(1))
            mn = int(m.group(2))
            merid = m.group(3)
            if merid == "pm" and hr < 12:
                hr += 12
            elif merid == "am" and hr == 12:
                hr = 0
            return hr, mn

        # Pattern 2: HH (AM/PM mandatory) e.g. "1 PM", "7 am"
        m = re.search(r'\b(\d{1,2})\s*(am|pm)\b', text)
        if m:
            hr = int(m.group(1))
            merid = m.group(2)
            if merid == "pm" and hr < 12:
                hr += 12
            elif merid == "am" and hr == 12:
                hr = 0
            return hr, 0

        # Pattern 3: "1 o'clock [pm/am]"
        m = re.search(r'\b(\d{1,2})\s*o\'?clock\s*(am|pm)?\b', text)
        if m:
            hr = int(m.group(1))
            merid = m.group(2)
            if (merid == "pm" or "pm" in text) and hr < 12:
                hr += 12
            elif merid == "am" and hr == 12:
                hr = 0
            return hr, 0

        # Pattern 4: Bare 24-hour e.g. "13:00"
        m = re.search(r'\b([01]?\d|2[0-3]):([0-5]\d)\b', text)
        if m:
            return int(m.group(1)), int(m.group(2))

        return None

    @staticmethod
    def parse_duration_string(raw: str) -> int | None:
        """Parses duration string like '5 minutes', '30 seconds', '1 hr' into total seconds."""
        text = str(raw).lower().strip()
        total_seconds = 0
        matched = False

        m_h = re.search(r'(\d+)\s*(?:hours?|hrs?|h)\b', text)
        if m_h:
            total_seconds += int(m_h.group(1)) * 3600
            matched = True

        m_m = re.search(r'(\d+)\s*(?:minutes?|mins?|m)\b', text)
        if m_m:
            total_seconds += int(m_m.group(1)) * 60
            matched = True

        m_s = re.search(r'(\d+)\s*(?:seconds?|secs?|s)\b', text)
        if m_s:
            total_seconds += int(m_s.group(1))
            matched = True

        if not matched:
            m_digit = re.search(r'\b(\d+)\b', text)
            if m_digit:
                total_seconds = int(m_digit.group(1)) * 60
                matched = True

        return total_seconds if matched and total_seconds > 0 else None

    def set_alarm(self, time_str: str, label: str = "Alarm") -> tuple[bool, str]:
        """
        Dynamically registers an alarm in:
        1. Windows Task Scheduler (schtasks.exe) so it triggers even if R-CHER is closed.
        2. R-CHER Live Asynchronous Watcher for instant voice & HUD responses.
        3. Native Windows 10/11 Toast Notification Banner in Action Center upon firing.
        """
        security_manager.check_permission("set_alarm", PermissionLevel.NORMAL_CONTROL)
        parsed = self.parse_time_string(time_str)
        if not parsed:
            return False, f"Could not understand alarm time from '{time_str}'. Please specify like '1:00 PM' or '7:30 AM'."

        hr, mn = parsed
        now = datetime.datetime.now()
        target_dt = now.replace(hour=hr, minute=mn, second=0, microsecond=0)

        # If the target time has already passed today, set it for tomorrow
        if target_dt <= now:
            target_dt += datetime.timedelta(days=1)

        display_time = target_dt.strftime("%I:%M %p").lstrip("0")
        is_tomorrow = target_dt.date() > now.date()
        day_str = " tomorrow" if is_tomorrow else ""

        item_id = f"RCHER_Alarm_{hr:02d}_{mn:02d}"
        alert_msg = f"Sir, it is {display_time}. Your {label.lower()} is ringing."

        # 1. Register with Windows OS Task Scheduler (system-level)
        self.schedule_windows_system_task(
            task_name=item_id,
            target_dt=target_dt,
            title=f"R-CHER {label}",
            message=alert_msg
        )

        # 2. Register in R-CHER internal memory for live UI coordination
        with self.lock:
            self.active_items[item_id] = {
                "id": item_id,
                "type": "alarm",
                "target_dt": target_dt,
                "display_time": display_time,
                "label": label or "Alarm",
                "created_at": now
            }

        # 3. Spawn background watcher thread
        worker = threading.Thread(
            target=self._alarm_worker,
            args=(item_id, target_dt, display_time, label),
            daemon=True
        )
        worker.start()

        msg = f"Alarm set for {display_time}{day_str}, sir."
        audit_logger.log("set_alarm", PermissionLevel.NORMAL_CONTROL, "SUCCESS", display_time, msg)
        return True, msg

    def set_timer(self, duration_input: str or int, label: str = "Timer") -> tuple[bool, str]:
        """
        Sets a non-blocking countdown timer.
        Alerts with native Windows Toast Banner, audio chime, and voice.
        """
        security_manager.check_permission("set_timer", PermissionLevel.NORMAL_CONTROL)
        if isinstance(duration_input, (int, float)):
            seconds = int(duration_input)
        else:
            seconds = self.parse_duration_string(str(duration_input))

        if not seconds or seconds <= 0:
            return False, f"Could not determine timer duration from '{duration_input}'. Please specify like '5 minutes' or '30 seconds'."

        now = datetime.datetime.now()
        target_dt = now + datetime.timedelta(seconds=seconds)

        parts = []
        hrs = seconds // 3600
        mins = (seconds % 3600) // 60
        secs = seconds % 60
        if hrs:
            parts.append(f"{hrs} hour{'s' if hrs > 1 else ''}")
        if mins:
            parts.append(f"{mins} minute{'s' if mins > 1 else ''}")
        if secs and not hrs:
            parts.append(f"{secs} second{'s' if secs > 1 else ''}")
        duration_display = " ".join(parts) or f"{seconds} seconds"

        with self.lock:
            item_id = f"RCHER_Timer_{self._counter}"
            self._counter += 1
            self.active_items[item_id] = {
                "id": item_id,
                "type": "timer",
                "target_dt": target_dt,
                "duration_seconds": seconds,
                "display": duration_display,
                "label": label or "Timer",
                "created_at": now
            }

        worker = threading.Thread(
            target=self._timer_worker,
            args=(item_id, target_dt, duration_display, label),
            daemon=True
        )
        worker.start()

        msg = f"Timer set for {duration_display}, sir."
        audit_logger.log("set_timer", PermissionLevel.NORMAL_CONTROL, "SUCCESS", duration_display, msg)
        return True, msg

    def cancel_alarm(self, target: str = None) -> tuple[bool, str]:
        """Cancels active alarms/timers from both Windows Task Scheduler and internal memory."""
        security_manager.check_permission("cancel_alarm", PermissionLevel.NORMAL_CONTROL)
        with self.lock:
            count = len(self.active_items)
            for item_id in list(self.active_items.keys()):
                if item_id.startswith("RCHER_Alarm_"):
                    self.remove_windows_system_task(item_id)
            self.active_items.clear()

        # Also purge any dangling RCHER_Alarm tasks in Windows schtasks
        try:
            q_res = subprocess.run(["schtasks", "/Query", "/FO", "LIST"], capture_output=True, text=True)
            for line in q_res.stdout.splitlines():
                if "TaskName:" in line and "RCHER_Alarm_" in line:
                    t_name = line.split("TaskName:")[-1].strip().lstrip("\\")
                    self.remove_windows_system_task(t_name)
        except Exception:
            pass

        msg = "Cancelled active alarms and timers from system schedule, sir."
        audit_logger.log("cancel_alarm", PermissionLevel.NORMAL_CONTROL, "SUCCESS", details=msg)
        return True, msg

    def list_active(self) -> list[dict]:
        """Returns list of pending active alarms and timers with remaining seconds."""
        now = datetime.datetime.now()
        results = []
        with self.lock:
            for item_id, item in list(self.active_items.items()):
                remaining = max(0, int((item["target_dt"] - now).total_seconds()))
                results.append({
                    "id": item_id,
                    "type": item["type"],
                    "target_dt": item["target_dt"].strftime("%Y-%m-%d %H:%M:%S"),
                    "display": item.get("display") or item.get("display_time"),
                    "remaining_seconds": remaining,
                    "remaining_minutes": round(remaining / 60.0, 1)
                })
        return results

    def get_active_summary(self) -> tuple[bool, str]:
        """Summarizes all pending alarms/timers for natural speech response."""
        active = self.list_active()
        if not active:
            return True, "You have no active alarms or timers set, sir."

        lines = []
        for item in active:
            typ = item["type"].capitalize()
            disp = item["display"]
            mins = item["remaining_minutes"]
            lines.append(f"{typ} for {disp} ({mins} minutes remaining)")

        summary = "Active system alerts: " + ", ".join(lines) + ", sir."
        return True, summary

    def open_clock_app(self) -> tuple[bool, str]:
        """Opens native Windows Clock / Alarms app."""
        try:
            os.system("start ms-clock:")
            audit_logger.log("open_clock_app", PermissionLevel.NORMAL_CONTROL, "SUCCESS", "ms-clock:")
            return True, "Opened Windows Clock, sir."
        except Exception as e:
            return False, f"Could not launch Windows Clock: {e}"

    # -------------------------------------------------------------
    # Internal Asynchronous Workers
    # -------------------------------------------------------------
    def _alarm_worker(self, item_id: str, target_dt: datetime.datetime, display_time: str, label: str):
        target_timestamp = target_dt.timestamp()
        while time.time() < target_timestamp:
            with self.lock:
                if item_id not in self.active_items:
                    return  # Cancelled by user
            time.sleep(0.5)

        with self.lock:
            self.active_items.pop(item_id, None)

        alert_text = f"Sir, it is {display_time}. Your {label.lower()} is ringing."

        # 1. Deliver native Windows 10/11 Toast Notification banner in Action Center
        self.send_windows_toast(f"R-CHER {label}", alert_text)

        # 2. Play audible chime & speak
        self._play_alert_sound()
        voice_output.speak(alert_text)
        audit_logger.log("alarm_triggered", PermissionLevel.NORMAL_CONTROL, "SUCCESS", display_time, alert_text)

    def _timer_worker(self, item_id: str, target_dt: datetime.datetime, display_str: str, label: str):
        target_timestamp = target_dt.timestamp()
        while time.time() < target_timestamp:
            with self.lock:
                if item_id not in self.active_items:
                    return  # Cancelled by user
            time.sleep(0.5)

        with self.lock:
            self.active_items.pop(item_id, None)

        alert_text = f"Sir, your {display_str} timer is up."

        # 1. Deliver native Windows Toast Notification banner in Action Center
        self.send_windows_toast(f"R-CHER {label}", alert_text)

        # 2. Play audible chime & speak
        self._play_alert_sound()
        voice_output.speak(alert_text)
        audit_logger.log("timer_triggered", PermissionLevel.NORMAL_CONTROL, "SUCCESS", display_str, alert_text)

    def _play_alert_sound(self):
        """Plays distinctive audible chime."""
        try:
            if winsound:
                for _ in range(3):
                    winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
                    time.sleep(0.15)
        except Exception:
            pass

alarm_engine = AlarmEngine()
