"""
JARVIS System Administration & PowerShell Sandboxing Engine.
Follows C++ Object-Oriented Programming (OOP) Architecture:
  - SystemAdminBase (ABC - Pure Virtual Interface)
  - PowerShellSandbox (Safety-enforced, blacklisted, audited execution container)
  - NetworkSettingsController (Wi-Fi toggle, DNS flush, adapter configuration)
  - PersonalizationController (Dark/Light mode toggle, Windows theme tweaks)
  - PowerSessionController (Lock, sleep, shutdown/restart scheduling, power plans)
  - WindowsServiceManager (Safe service lifecycle control with protected process guard)
  - SystemAdminEngine (Facade exposing unified administration and sandboxed execution)
"""
from __future__ import annotations

import os
import re
import json
import time
import subprocess
from abc import ABC, abstractmethod
from typing import Optional, Any
from pathlib import Path

from jarvis.config.security_policy import security_manager, PermissionLevel
from jarvis.memory.audit_logger import audit_logger


# ============================================================================
# 1. ABSTRACT BASE CLASS: SystemAdminBase (C++ Pure Virtual Interface)
# ============================================================================

class SystemAdminBase(ABC):
    """
    Abstract interface for all system administration subsystems.
    Mirrors a C++ pure virtual interface.
    """
    @abstractmethod
    def get_subsystem_name(self) -> str:
        """Pure virtual: return the human-readable name of this subsystem."""
        ...


# ============================================================================
# 2. POWERSHELL SANDBOX CONTAINER
# ============================================================================

class PowerShellSandbox(SystemAdminBase):
    """
    Sandboxed PowerShell execution container.
    Features:
      - Execution Policy bypass within isolated subprocess boundaries (-NoProfile -NonInteractive).
      - Strict Threat Blacklist: blocks destructive operations (disk format, system deletion,
        security tamper, credential theft, bootloader manipulation).
      - Non-blocking execution with strict timeout enforcement.
      - Structured output parsing (JSON / raw text).
      - Audit trail logging via audit_logger.
    """
    # Catastrophic / Malicious command patterns that are strictly prohibited in the sandbox
    _DANGEROUS_PATTERNS = frozenset({
        r"\bformat\s+[a-zA-Z]:",
        r"\bformat-volume\b",
        r"\brmdir\s+/s\s+/q\s+c:\\?",
        r"\bdel\s+/f\s+/s\s+/q\s+c:\\?",
        r"\bremove-item\s+.*-recurse\s+c:\\?(?:windows|programdata)?\b",
        r"\bset-mppreference\s+.*-disablerealtimemonitoring\s+\$true\b",
        r"\bstop-service\s+.*(?:windefend|securitycenter|mpssvc|wuauserv)\b",
        r"\bbcdedit\b",
        r"\bmimikatz\b",
        r"\bvssadmin\s+delete\s+shadows\b",
        r"\bdiskpart\b",
        r"\bclear-disk\b",
        r"\binitialize-disk\b",
    })

    def get_subsystem_name(self) -> str:
        return "PowerShellSandbox"

    def is_safe_command(self, script: str) -> tuple[bool, str]:
        """Validates command against the safety blacklist."""
        clean = script.strip().lower()
        for pat in self._DANGEROUS_PATTERNS:
            if re.search(pat, clean, re.I):
                return False, f"Blocked unsafe command pattern '{pat}' under security policy."
        return True, "Command passed security sandbox validation."

    def execute(self, script: str, timeout_sec: int = 10, as_json: bool = False) -> tuple[bool, str | dict | list]:
        """
        Executes a PowerShell script within the sandbox container.
        Returns: (success: bool, result: str | parsed_json)
        """
        security_manager.check_permission("powershell_sandbox_execute", PermissionLevel.MODIFICATION, target=script)

        # 1. Sandbox Safety Check
        safe, reason = self.is_safe_command(script)
        if not safe:
            audit_logger.log("powershell_sandbox", PermissionLevel.HIGH_RISK, "BLOCKED", script, reason)
            return False, reason

        # 2. Wrap script with error handling and optional JSON conversion
        wrapped_script = script.strip()
        if as_json and not wrapped_script.endswith("ConvertTo-Json"):
            wrapped_script = f"& {{ {wrapped_script} }} | ConvertTo-Json -Depth 3 -Compress"

        cmd = [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-ExecutionPolicy", "Bypass",
            "-Command", wrapped_script
        ]

        t0 = time.time()
        try:
            res = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout_sec
            )
            elapsed = round(time.time() - t0, 3)

            stdout = res.stdout.strip()
            stderr = res.stderr.strip()

            if res.returncode == 0:
                audit_logger.log("powershell_sandbox", PermissionLevel.MODIFICATION, "SUCCESS", script, f"Took {elapsed}s")
                if as_json and stdout:
                    try:
                        parsed = json.loads(stdout)
                        return True, parsed
                    except json.JSONDecodeError:
                        return True, stdout
                return True, stdout or "Command executed successfully with no output."
            else:
                err_msg = stderr or stdout or f"Exited with code {res.returncode}"
                audit_logger.log("powershell_sandbox", PermissionLevel.MODIFICATION, "FAILED", script, err_msg)
                return False, f"PowerShell Error: {err_msg}"

        except subprocess.TimeoutExpired:
            audit_logger.log("powershell_sandbox", PermissionLevel.MODIFICATION, "TIMEOUT", script, f"Exceeded {timeout_sec}s")
            return False, f"Execution timed out after {timeout_sec} seconds."
        except Exception as e:
            audit_logger.log("powershell_sandbox", PermissionLevel.MODIFICATION, "ERROR", script, str(e))
            return False, f"Sandbox error: {e}"


# ============================================================================
# 3. NETWORK SETTINGS CONTROLLER
# ============================================================================

class NetworkSettingsController(SystemAdminBase):
    """Controls network adapters, Wi-Fi connections, DNS caches, and ping."""

    def __init__(self, sandbox: PowerShellSandbox):
        self._sandbox = sandbox

    def get_subsystem_name(self) -> str:
        return "NetworkSettingsController"

    def get_wifi_status(self) -> dict:
        """Query current Wi-Fi status, connected SSID, signal, and radio state."""
        try:
            res = subprocess.run(["netsh", "wlan", "show", "interfaces"], capture_output=True, text=True, timeout=5)
            out = res.stdout
            if "State" not in out:
                return {"connected": False, "status": "No Wi-Fi interface detected or radio disabled."}

            ssid_m = re.search(r"^\s*SSID\s*:\s*(.+)$", out, re.M)
            state_m = re.search(r"^\s*State\s*:\s*(.+)$", out, re.M)
            signal_m = re.search(r"^\s*Signal\s*:\s*(\d+)%", out, re.M)
            radio_m = re.search(r"^\s*Radio type\s*:\s*(.+)$", out, re.M)

            state = state_m.group(1).strip() if state_m else "disconnected"
            ssid = ssid_m.group(1).strip() if ssid_m else "N/A"
            signal = int(signal_m.group(1)) if signal_m else 0

            return {
                "connected": state.lower() == "connected",
                "state": state,
                "ssid": ssid,
                "signal_percent": signal,
                "radio": radio_m.group(1).strip() if radio_m else "N/A"
            }
        except Exception as e:
            return {"connected": False, "error": str(e)}

    def toggle_wifi(self, enable: bool) -> tuple[bool, str]:
        """Toggles the Wi-Fi adapter on or off."""
        admin_state = "enabled" if enable else "disabled"
        # Try netsh first (fastest and most reliable)
        try:
            cmd = ["netsh", "interface", "set", "interface", "name=Wi-Fi", f"admin={admin_state}"]
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            if res.returncode == 0:
                verb = "enabled" if enable else "disabled"
                return True, f"Wi-Fi has been successfully {verb}, sir."
        except Exception:
            pass

        # Fallback to PowerShell NetAdapter
        ps_verb = "Enable-NetAdapter" if enable else "Disable-NetAdapter"
        script = f"{ps_verb} -Name *Wi-Fi* -Confirm:$false"
        ok, msg = self._sandbox.execute(script, timeout_sec=8)
        verb = "enabled" if enable else "disabled"
        return (True, f"Wi-Fi adapter {verb}, sir.") if ok else (False, f"Failed to toggle Wi-Fi: {msg}")

    def flush_dns(self) -> tuple[bool, str]:
        """Flushes the Windows DNS client resolver cache."""
        try:
            # Try PowerShell Clear-DnsClientCache first (standard non-elevated user compatible)
            ok, msg = self._sandbox.execute("Clear-DnsClientCache", timeout_sec=10)
            if ok:
                return True, "Successfully flushed the Windows DNS Resolver Cache, sir."
            # Fallback to ipconfig /flushdns
            res = subprocess.run(["ipconfig", "/flushdns"], capture_output=True, text=True, timeout=8)
            if res.returncode == 0:
                return True, "Successfully flushed the Windows DNS Resolver Cache, sir."
            return False, res.stderr or msg or "Failed to flush DNS cache."
        except Exception as e:
            return False, f"DNS flush error: {e}"

    def test_internet_connectivity(self, target_host: str = "8.8.8.8") -> tuple[bool, str]:
        """Tests internet ping and latency to target host."""
        try:
            res = subprocess.run(["ping", "-n", "2", "-w", "1000", target_host], capture_output=True, text=True, timeout=4)
            if res.returncode == 0:
                time_m = re.search(r"Average = (\d+)ms", res.stdout)
                avg_time = f"{time_m.group(1)}ms" if time_m else "<100ms"
                return True, f"Internet is active and responding (Latency: {avg_time}), sir."
            return False, "Internet is currently unreachable (ping failed), sir."
        except Exception as e:
            return False, f"Connection test failed: {e}"


# ============================================================================
# 4. PERSONALIZATION CONTROLLER (Themes, Dark Mode, Transparency)
# ============================================================================

class PersonalizationController(SystemAdminBase):
    """Controls Windows Dark/Light mode, app themes, and appearance."""

    _REG_PATH = r"HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Themes\Personalize"

    def __init__(self, sandbox: PowerShellSandbox):
        self._sandbox = sandbox

    def get_subsystem_name(self) -> str:
        return "PersonalizationController"

    def get_theme_status(self) -> dict:
        """Queries current Dark/Light theme mode."""
        script = f"Get-ItemProperty -Path '{self._REG_PATH}' | Select-Object AppsUseLightTheme, SystemUsesLightTheme"
        ok, data = self._sandbox.execute(script, as_json=True)
        if ok and isinstance(data, dict):
            apps_light = data.get("AppsUseLightTheme", 1) == 1
            sys_light = data.get("SystemUsesLightTheme", 1) == 1
            return {
                "dark_mode": not apps_light,
                "apps_mode": "Light" if apps_light else "Dark",
                "system_mode": "Light" if sys_light else "Dark"
            }
        return {"dark_mode": False, "apps_mode": "Unknown", "system_mode": "Unknown"}

    def toggle_dark_mode(self, enable_dark: bool) -> tuple[bool, str]:
        """Toggles Windows Dark Mode across applications and the system shell."""
        val = 0 if enable_dark else 1
        script = (
            f"Set-ItemProperty -Path '{self._REG_PATH}' -Name AppsUseLightTheme -Value {val} -Type DWord; "
            f"Set-ItemProperty -Path '{self._REG_PATH}' -Name SystemUsesLightTheme -Value {val} -Type DWord"
        )
        ok, msg = self._sandbox.execute(script)
        mode = "Dark Mode" if enable_dark else "Light Mode"
        if ok:
            return True, f"Switched Windows appearance to {mode}, sir."
        return False, f"Failed to switch theme: {msg}"


# ============================================================================
# 5. POWER & SESSION CONTROLLER (Lock, Sleep, Shutdown, Power Plans)
# ============================================================================

class PowerSessionController(SystemAdminBase):
    """Controls workstation locking, sleep, power schemes, and scheduled reboots."""

    def __init__(self, sandbox: PowerShellSandbox):
        self._sandbox = sandbox

    def get_subsystem_name(self) -> str:
        return "PowerSessionController"

    def lock_workstation(self) -> tuple[bool, str]:
        """Immediately locks the Windows desktop session."""
        try:
            import ctypes
            ctypes.windll.user32.LockWorkStation()
            audit_logger.log("lock_workstation", PermissionLevel.NORMAL_CONTROL, "SUCCESS", "User session locked.")
            return True, "Workstation locked, sir."
        except Exception as e:
            return False, f"Could not lock workstation: {e}"

    def sleep_system(self) -> tuple[bool, str]:
        """Puts the computer into sleep / suspend mode."""
        try:
            subprocess.Popen(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"])
            audit_logger.log("sleep_system", PermissionLevel.NORMAL_CONTROL, "SUCCESS", "System entering sleep mode.")
            return True, "Putting the computer to sleep now, sir."
        except Exception as e:
            return False, f"Could not initiate sleep: {e}"

    def schedule_restart(self, delay_sec: int = 5) -> tuple[bool, str]:
        """Schedules a system restart."""
        try:
            subprocess.run(["shutdown", "/r", "/t", str(delay_sec)], check=True)
            return True, f"Computer will restart in {delay_sec} seconds, sir. Say 'cancel shutdown' if needed."
        except Exception as e:
            return False, f"Failed to schedule restart: {e}"

    def schedule_shutdown(self, delay_sec: int = 15) -> tuple[bool, str]:
        """Schedules a system shutdown."""
        try:
            subprocess.run(["shutdown", "/s", "/t", str(delay_sec)], check=True)
            return True, f"Computer will shut down in {delay_sec} seconds, sir. Say 'cancel shutdown' if needed."
        except Exception as e:
            return False, f"Failed to schedule shutdown: {e}"

    def cancel_shutdown(self) -> tuple[bool, str]:
        """Cancels a pending scheduled shutdown or restart."""
        try:
            res = subprocess.run(["shutdown", "/a"], capture_output=True, text=True)
            if res.returncode == 0:
                return True, "Cancelled pending system shutdown, sir."
            return False, "No active shutdown was pending to cancel."
        except Exception as e:
            return False, f"Error cancelling shutdown: {e}"

    def get_power_schemes(self) -> dict:
        """Lists available Windows power schemes and identifies the active scheme."""
        try:
            res = subprocess.run(["powercfg", "/list"], capture_output=True, text=True, timeout=4)
            lines = res.stdout.splitlines()
            schemes = []
            active = "Balanced"
            for line in lines:
                m = re.search(r"GUID:\s+([a-f0-9\-]+)\s+\((.+?)\)(\s+\*)?", line, re.I)
                if m:
                    guid, name, is_act = m.group(1), m.group(2), bool(m.group(3))
                    schemes.append({"guid": guid, "name": name, "active": is_act})
                    if is_act:
                        active = name
            return {"active_scheme": active, "available": schemes}
        except Exception as e:
            return {"active_scheme": "Unknown", "error": str(e)}

    def set_power_scheme(self, scheme_name_or_guid: str) -> tuple[bool, str]:
        """Sets active power plan (e.g. 'High performance', 'Balanced', 'Power saver')."""
        target = scheme_name_or_guid.strip().lower()
        schemes_data = self.get_power_schemes()
        available = schemes_data.get("available", [])

        target_guid = None
        target_name = scheme_name_or_guid
        for s in available:
            if target in s["name"].lower() or target == s["guid"].lower():
                target_guid = s["guid"]
                target_name = s["name"]
                break

        if not target_guid:
            return False, f"Could not find power plan matching '{scheme_name_or_guid}'. Available: {', '.join(s['name'] for s in available)}"

        try:
            subprocess.run(["powercfg", "/setactive", target_guid], check=True)
            return True, f"Activated power scheme '{target_name}', sir."
        except Exception as e:
            return False, f"Failed to set power scheme: {e}"


# ============================================================================
# 6. WINDOWS SERVICE MANAGER
# ============================================================================

class WindowsServiceManager(SystemAdminBase):
    """Manages Windows services with strict protected service guards."""

    _PROTECTED_SERVICES = frozenset({
        "winlogon", "csrss", "lsass", "rpcss", "dcomlaunch", "bfe",
        "audiosrv", "eventlog", "cryptsvc", "plugplay", "samss"
    })

    def __init__(self, sandbox: PowerShellSandbox):
        self._sandbox = sandbox

    def get_subsystem_name(self) -> str:
        return "WindowsServiceManager"

    def get_service_status(self, service_name: str) -> dict:
        """Queries status of a specific Windows service."""
        clean_name = service_name.strip()
        script = f"Get-Service -Name '{clean_name}' -ErrorAction SilentlyContinue | Select-Object Name, DisplayName, Status, StartType"
        ok, data = self._sandbox.execute(script, as_json=True)
        if ok and isinstance(data, dict):
            status = "Running" if data.get("Status") in (4, "Running") else "Stopped"
            return {
                "name": data.get("Name", clean_name),
                "display_name": data.get("DisplayName", clean_name),
                "status": status,
                "running": status == "Running"
            }
        return {"name": clean_name, "status": "Not Found / Inactive", "running": False}

    def start_service(self, service_name: str) -> tuple[bool, str]:
        """Starts a specified Windows service."""
        clean_name = service_name.strip()
        script = f"Start-Service -Name '{clean_name}' -ErrorAction Stop"
        ok, msg = self._sandbox.execute(script)
        if ok:
            return True, f"Started service '{clean_name}', sir."
        return False, f"Could not start service '{clean_name}': {msg}"

    def stop_service(self, service_name: str) -> tuple[bool, str]:
        """Stops a specified non-protected Windows service."""
        clean_name = service_name.strip().lower()
        if clean_name in self._PROTECTED_SERVICES:
            return False, f"Service '{clean_name}' is a protected Windows core service and cannot be stopped."

        script = f"Stop-Service -Name '{clean_name}' -Force -ErrorAction Stop"
        ok, msg = self._sandbox.execute(script)
        if ok:
            return True, f"Stopped service '{clean_name}', sir."
        return False, f"Could not stop service '{clean_name}': {msg}"

    def restart_service(self, service_name: str) -> tuple[bool, str]:
        """Restarts a specified Windows service."""
        clean_name = service_name.strip().lower()
        if clean_name in self._PROTECTED_SERVICES:
            return False, f"Service '{clean_name}' is a protected Windows core service and cannot be restarted."

        script = f"Restart-Service -Name '{clean_name}' -Force -ErrorAction Stop"
        ok, msg = self._sandbox.execute(script)
        if ok:
            return True, f"Restarted service '{clean_name}', sir."
        return False, f"Could not restart service '{clean_name}': {msg}"

    def toggle_bluetooth(self, enable: bool) -> tuple[bool, str]:
        """Toggles the Bluetooth service (bthserv)."""
        action = self.start_service if enable else self.stop_service
        ok, note = action("bthserv")
        verb = "enabled" if enable else "disabled"
        return (True, f"Bluetooth service {verb}, sir.") if ok else (False, f"Failed to {verb} Bluetooth: {note}")


# ============================================================================
# 7. FACADE: SystemAdminEngine (Unified OOP Entrypoint)
# ============================================================================

class SystemAdminEngine:
    """
    Primary OOP Facade for Windows System Administration and PowerShell Sandboxing.
    Owns all specialized controllers (has-a composition).
    """
    def __init__(self):
        self._sandbox = PowerShellSandbox()
        self._network = NetworkSettingsController(self._sandbox)
        self._personalization = PersonalizationController(self._sandbox)
        self._power = PowerSessionController(self._sandbox)
        self._services = WindowsServiceManager(self._sandbox)

    # ── Sandboxed PowerShell Execution ──────────────────────────────────────
    def run_powershell(self, script: str, timeout_sec: int = 10, as_json: bool = False) -> tuple[bool, Any]:
        """Executes custom script through the safety sandbox."""
        return self._sandbox.execute(script, timeout_sec=timeout_sec, as_json=as_json)

    # ── Setting Toggles ─────────────────────────────────────────────────────
    def toggle_setting(self, setting_name: str, state: Optional[bool] = None) -> tuple[bool, str]:
        """
        Intelligently toggles a named system setting on or off.
        Supports: 'dark_mode', 'wifi', 'bluetooth', 'transparency'.
        If state is None, inverts current state.
        """
        s_low = setting_name.lower().strip()

        # Dark Mode
        if any(w in s_low for w in ("dark mode", "dark theme", "light mode", "theme")):
            cur = self._personalization.get_theme_status()
            target_state = state if state is not None else not cur["dark_mode"]
            return self._personalization.toggle_dark_mode(target_state)

        # Wi-Fi
        if any(w in s_low for w in ("wifi", "wi-fi", "wireless")):
            cur = self._network.get_wifi_status()
            target_state = state if state is not None else not cur.get("connected", False)
            return self._network.toggle_wifi(target_state)

        # Bluetooth
        if "bluetooth" in s_low:
            cur = self._services.get_service_status("bthserv")
            target_state = state if state is not None else not cur.get("running", False)
            return self._services.toggle_bluetooth(target_state)

        # DNS Flush
        if any(w in s_low for w in ("dns", "flush dns", "dns cache")):
            return self._network.flush_dns()

        return False, f"Unrecognized setting '{setting_name}'. Supported: dark_mode, wifi, bluetooth, dns."

    # ── High-Level Action Helpers ───────────────────────────────────────────
    def lock_pc(self) -> tuple[bool, str]:
        return self._power.lock_workstation()

    def sleep_pc(self) -> tuple[bool, str]:
        return self._power.sleep_system()

    def restart_pc(self, delay_sec: int = 5) -> tuple[bool, str]:
        return self._power.schedule_restart(delay_sec)

    def shutdown_pc(self, delay_sec: int = 15) -> tuple[bool, str]:
        return self._power.schedule_shutdown(delay_sec)

    def cancel_shutdown(self) -> tuple[bool, str]:
        return self._power.cancel_shutdown()

    def set_power_plan(self, plan: str) -> tuple[bool, str]:
        return self._power.set_power_scheme(plan)

    def get_wifi_status(self) -> dict:
        return self._network.get_wifi_status()

    def test_internet(self) -> tuple[bool, str]:
        return self._network.test_internet_connectivity()

    def manage_service(self, service_name: str, action: str) -> tuple[bool, str]:
        act = action.lower().strip()
        if act == "start":
            return self._services.start_service(service_name)
        elif act == "stop":
            return self._services.stop_service(service_name)
        elif act == "restart":
            return self._services.restart_service(service_name)
        elif act in ("status", "query"):
            st = self._services.get_service_status(service_name)
            return True, f"Service '{st['display_name']}': {st['status']}"
        return False, f"Unknown service action '{action}'. Use start, stop, restart, or status."


# Singleton instance
system_admin_engine = SystemAdminEngine()
