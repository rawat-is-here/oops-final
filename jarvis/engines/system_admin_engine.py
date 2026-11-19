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

    def execute(self, script: str, timeout_sec: int = 15, cwd: Optional[str] = None, as_json: bool = False) -> tuple[bool, str | dict | list]:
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

        # 2. Determine execution directory (defaults to workspace root)
        from jarvis.config.settings import WORKSPACE_DIR
        work_dir = Path(cwd).resolve() if (cwd and Path(cwd).exists()) else Path(WORKSPACE_DIR).resolve()

        # 3. Wrap script with error handling and optional JSON conversion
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
                cwd=str(work_dir),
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
    def toggle_transparency(self, enable: bool) -> tuple[bool, str]:
        """Toggles Windows Acrylic / Mica transparency effects in the shell."""
        val = 1 if enable else 0
        script = f"Set-ItemProperty -Path '{self._REG_PATH}' -Name EnableTransparency -Value {val} -Type DWord"
        ok, msg = self._sandbox.execute(script)
        verb = "enabled" if enable else "disabled"
        if ok:
            return True, f"Windows transparency effects have been {verb}, sir."
        return False, f"Failed to toggle transparency: {msg}"

    def set_wallpaper(self, image_path: str) -> tuple[bool, str]:
        """Sets the Windows desktop wallpaper to the specified local image file."""
        import ctypes
        from pathlib import Path
        p = Path(image_path).resolve()
        if not p.exists():
            return False, f"Wallpaper image file '{image_path}' not found."
        try:
            # SPI_SETDESKWALLPAPER = 20, SPIF_UPDATEINIFILE = 1, SPIF_SENDCHANGE = 2
            res = ctypes.windll.user32.SystemParametersInfoW(20, 0, str(p), 1 | 2)
            if res:
                return True, f"Updated desktop wallpaper to '{p.name}', sir."
            return False, "Failed to apply wallpaper via Windows SystemParametersInfo."
        except Exception as e:
            return False, f"Error setting wallpaper: {e}"

    def toggle_taskbar_autohide(self, enable: bool) -> tuple[bool, str]:
        """Toggles taskbar auto-hide on or off."""
        # ABM_SETSTATE = 10, ABS_AUTOHIDE = 1, ABS_ALWAYSONTOP = 2
        ps = (
            "$p = 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\StuckRects3'; "
            "$v = (Get-ItemProperty -Path $p).Settings; "
            f"$v[8] = {'0x03' if enable else '0x02'}; "
            "Set-ItemProperty -Path $p -Name Settings -Value $v; "
            "Stop-Process -Name explorer -Force"
        )
        ok, _ = self._sandbox.execute(ps, timeout_sec=8)
        verb = "enabled" if enable else "disabled"
        return (True, f"Taskbar auto-hide has been {verb}, sir.") if ok else (False, "Failed to toggle taskbar auto-hide.")


# ============================================================================
# 5. POWER & SESSION CONTROLLER (Lock, Sleep, Shutdown, Power Plans)
# ============================================================================

class PowerSessionController(SystemAdminBase):
    """Controls workstation locking, sleep, power schemes, and scheduled reboots."""

    def __init__(self, sandbox: PowerShellSandbox):
        self._sandbox = sandbox

    def get_subsystem_name(self) -> str:
        return "PowerSessionController"

    def get_battery_status(self) -> dict:
        """Queries battery charge percentage, charging state, and estimated runtime."""
        import psutil
        try:
            b = psutil.sensors_battery()
            if not b:
                return {"available": False, "status": "Desktop PC (no battery detected)"}
            plugged = b.power_plugged
            pct = round(b.percent, 1)
            secs = b.secsleft
            time_str = "Unlimited (Charging)" if plugged else (
                f"{int(secs // 3600)}h {int((secs % 3600) // 60)}m" if secs > 0 else "Estimating..."
            )
            state_text = "Plugged in (Charging)" if plugged else "On Battery (Discharging)"
            return {
                "available": True,
                "percent": pct,
                "plugged_in": plugged,
                "time_remaining": time_str,
                "state_summary": f"Battery is at {pct}% - {state_text}, remaining time: {time_str}"
            }
        except Exception as e:
            return {"available": False, "error": str(e)}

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


# ============================================================================
# 7. BLUETOOTH CONTROLLER (WinRT Radio & Service Integration)
# ============================================================================

class BluetoothController(SystemAdminBase):
    """
    Manages Windows Bluetooth radio hardware states and adapter connections.
    Uses native Windows Runtime (WinRT) Radio APIs via PowerShell, providing
    standard non-admin execution without triggering UAC or access denied errors.
    """
    def __init__(self, sandbox: PowerShellSandbox):
        self._sandbox = sandbox

    def get_subsystem_name(self) -> str:
        return "BluetoothController"

    def get_status(self) -> dict:
        """Queries current Bluetooth radio hardware state (On, Off, or Not Present)."""
        ps = (
            "Add-Type -AssemblyName System.Runtime.WindowsRuntime; "
            "$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | "
            "Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]; "
            "[Windows.Devices.Radios.Radio,Windows.System.Devices,ContentType=WindowsRuntime] | Out-Null; "
            "$op = [Windows.Devices.Radios.Radio]::GetRadiosAsync(); "
            "$t = $asTask.MakeGenericMethod([System.Collections.Generic.IReadOnlyList[Windows.Devices.Radios.Radio]]).Invoke($null, @($op)); "
            "$t.Wait(3000) | Out-Null; "
            "$bt = $t.Result | Where-Object { $_.Kind -eq 'Bluetooth' }; "
            "if ($bt) { Write-Output $bt.State.ToString() } else { Write-Output 'NotFound' }"
        )
        ok, res = self._sandbox.execute(ps, timeout_sec=6)
        if ok and isinstance(res, str):
            clean = res.strip().lower()
            return {"available": clean != "notfound", "state": clean.capitalize(), "on": clean == "on"}
        return {"available": False, "state": "Unknown", "on": False}

    def toggle(self, enable: bool) -> tuple[bool, str]:
        """Toggles Bluetooth radio on or off via Windows Runtime."""
        target_state = "On" if enable else "Off"
        verb = "enabled" if enable else "disabled"
        ps = (
            "Add-Type -AssemblyName System.Runtime.WindowsRuntime; "
            "$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | "
            "Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]; "
            "[Windows.Devices.Radios.Radio,Windows.System.Devices,ContentType=WindowsRuntime] | Out-Null; "
            "$op = [Windows.Devices.Radios.Radio]::GetRadiosAsync(); "
            "$t = $asTask.MakeGenericMethod([System.Collections.Generic.IReadOnlyList[Windows.Devices.Radios.Radio]]).Invoke($null, @($op)); "
            "$t.Wait(3000) | Out-Null; "
            "$bt = $t.Result | Where-Object { $_.Kind -eq 'Bluetooth' }; "
            "if ($bt) { "
            f"  $setOp = $bt.SetStateAsync([Windows.Devices.Radios.RadioState]::{target_state}); "
            "  $setTask = $asTask.MakeGenericMethod([Windows.Devices.Radios.RadioAccessStatus]).Invoke($null, @($setOp)); "
            "  $setTask.Wait(3000) | Out-Null; "
            "  Write-Output ('RESULT:' + $setTask.Result) "
            "} else { Write-Output 'NO_RADIO' }"
        )
        ok, out = self._sandbox.execute(ps, timeout_sec=8)
        if ok and "Allowed" in str(out):
            return True, f"Bluetooth has been {verb}, sir."

        # Fallback: Service toggle
        try:
            svc_cmd = "Start-Service bthserv" if enable else "Stop-Service bthserv -Force"
            ok_s, _ = self._sandbox.execute(svc_cmd, timeout_sec=5)
            if ok_s:
                return True, f"Bluetooth service {verb}, sir."
        except Exception:
            pass

        return False, f"Could not toggle Bluetooth: {out}"


# ============================================================================
# 8. DISPLAY & PROJECTION CONTROLLER
# ============================================================================

class DisplaySettingsController(SystemAdminBase):
    """
    Controls monitor projection modes (Extend, Duplicate, PC Only, Second Screen Only),
    Night Light, screen brightness, and display metrics.
    """
    def __init__(self, sandbox: PowerShellSandbox):
        self._sandbox = sandbox

    def get_subsystem_name(self) -> str:
        return "DisplaySettingsController"

    def get_display_info(self) -> dict:
        """Queries monitor resolutions, primary screen bounds, and monitor counts."""
        import ctypes
        try:
            w = ctypes.windll.user32.GetSystemMetrics(0) # SM_CXSCREEN
            h = ctypes.windll.user32.GetSystemMetrics(1) # SM_CYSCREEN
            count = ctypes.windll.user32.GetSystemMetrics(80) # SM_CMONITORS
            return {
                "primary_resolution": f"{w}x{h}",
                "monitor_count": max(1, count),
                "summary": f"{count} monitor{'s' if count != 1 else ''} detected (Primary resolution: {w}x{h})"
            }
        except Exception as e:
            return {"primary_resolution": "Unknown", "monitor_count": 1, "error": str(e)}

    def switch_projection(self, mode: str) -> tuple[bool, str]:
        """
        Switches multi-monitor display topology.
        Modes: 'extend', 'duplicate' (clone), 'internal' (pc_only), 'external' (second_only).
        """
        clean_mode = mode.lower().strip()
        switch_flag = "/extend"
        name = "Extend"

        if any(w in clean_mode for w in ("duplicate", "clone", "same")):
            switch_flag = "/clone"
            name = "Duplicate (Mirror)"
        elif any(w in clean_mode for w in ("internal", "pc only", "first", "laptop only", "pc_only")):
            switch_flag = "/internal"
            name = "PC Screen Only"
        elif any(w in clean_mode for w in ("external", "second", "projector only", "second_only")):
            switch_flag = "/external"
            name = "Second Screen Only"
        else:
            switch_flag = "/extend"
            name = "Extend"

        try:
            subprocess.Popen(["displayswitch.exe", switch_flag])
            audit_logger.log("switch_projection", PermissionLevel.NORMAL_CONTROL, "SUCCESS", name)
            return True, f"Display projection mode switched to {name}, sir."
        except Exception as e:
            return False, f"Could not switch display mode: {e}"

    def set_brightness(self, level: int) -> tuple[bool, str]:
        """Sets display brightness (0-100) on laptops and supported monitors via WMI."""
        clamped = max(0, min(100, int(level)))
        ps = (
            f"(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightnessMethods "
            f"-ErrorAction SilentlyContinue).WmiSetBrightness(1, {clamped})"
        )
        ok, _ = self._sandbox.execute(ps, timeout_sec=5)
        if ok:
            return True, f"Screen brightness set to {clamped}%, sir."
        # If desktop monitor without WMI, provide friendly guidance and open display settings
        try:
            os.startfile("ms-settings:display")
            return True, f"Opened Display Settings to adjust brightness to {clamped}%, sir."
        except Exception:
            return False, f"Could not adjust brightness directly on this display."


# ============================================================================
# 9. STORAGE & SYSTEM MAINTENANCE CONTROLLER
# ============================================================================

class StorageMaintenanceController(SystemAdminBase):
    """
    Manages disk storage analysis, Recycle Bin cleanup, and temporary cache wiping.
    """
    def __init__(self, sandbox: PowerShellSandbox):
        self._sandbox = sandbox

    def get_subsystem_name(self) -> str:
        return "StorageMaintenanceController"

    def empty_recycle_bin(self) -> tuple[bool, str]:
        """Empties the Windows Recycle Bin natively without dialog prompts."""
        import ctypes
        try:
            # SHERB_NOCONFIRMATION = 0x00000001, SHERB_NOPROGRESSUI = 0x00000002, SHERB_NOSOUND = 0x00000004
            flags = 1 | 2 | 4
            res = ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, flags)
            # 0 = S_OK
            if res == 0:
                audit_logger.log("empty_recycle_bin", PermissionLevel.MODIFICATION, "SUCCESS", "Recycle bin emptied.")
                return True, "The Recycle Bin has been completely emptied, sir."
            return True, "Recycle Bin is already clean, sir."
        except Exception as e:
            return False, f"Could not empty Recycle Bin: {e}"

    def get_storage_analysis(self) -> dict:
        """Analyzes all mounted Windows drives (C:, D:, E: etc.) for total, used, and free space."""
        import psutil
        drives = []
        for part in psutil.disk_partitions(all=False):
            if "cdrom" in part.opts or part.fstype == "":
                continue
            try:
                u = psutil.disk_usage(part.mountpoint)
                drives.append({
                    "drive": part.device,
                    "mount": part.mountpoint,
                    "total_gb": round(u.total / (1024 ** 3), 1),
                    "free_gb": round(u.free / (1024 ** 3), 1),
                    "used_percent": round(u.percent, 1)
                })
            except Exception:
                continue

        summary_parts = [f"{d['drive']} ({d['free_gb']} GB free of {d['total_gb']} GB, {d['used_percent']}% used)" for d in drives]
        return {
            "drives": drives,
            "summary": "Storage status: " + "; ".join(summary_parts) if drives else "No drives detected."
        }

    def clean_temp_files(self) -> tuple[bool, str]:
        """Cleans unlocked temporary files in the user %TEMP% directory."""
        import tempfile
        import shutil
        t_dir = Path(tempfile.gettempdir())
        freed = 0
        cleaned_count = 0
        for item in t_dir.iterdir():
            try:
                if item.is_file():
                    size = item.stat().st_size
                    item.unlink(missing_ok=True)
                    freed += size
                    cleaned_count += 1
                elif item.is_dir():
                    shutil.rmtree(item, ignore_errors=True)
                    cleaned_count += 1
            except Exception:
                continue
        mb = round(freed / (1024 * 1024), 1)
        audit_logger.log("clean_temp_files", PermissionLevel.MODIFICATION, "SUCCESS", f"Cleaned {cleaned_count} items ({mb} MB)")
        return True, f"Cleaned {cleaned_count} temporary files, freeing approximately {mb} MB, sir."


# ============================================================================
# 10. SYSTEM SPECS & TELEMETRY CONTROLLER
# ============================================================================

class SystemSpecsController(SystemAdminBase):
    """Provides high-speed hardware telemetry and system specifications."""

    def __init__(self, sandbox: PowerShellSandbox):
        self._sandbox = sandbox

    def get_subsystem_name(self) -> str:
        return "SystemSpecsController"

    def get_system_overview(self) -> dict:
        """Returns comprehensive system specs: CPU, RAM, OS build, system uptime."""
        import psutil
        import platform
        try:
            boot_t = psutil.boot_time()
            uptime_secs = int(time.time() - boot_t)
            hours = uptime_secs // 3600
            mins = (uptime_secs % 3600) // 60

            vm = psutil.virtual_memory()
            ram_total_gb = round(vm.total / (1024 ** 3), 1)
            ram_avail_gb = round(vm.available / (1024 ** 3), 1)
            cpu_pct = psutil.cpu_percent(interval=0.1)

            os_ver = f"{platform.system()} {platform.release()} (Build {platform.version()})"
            cpu_model = platform.processor() or "Multi-Core Processor"

            return {
                "os": os_ver,
                "cpu_model": cpu_model,
                "cpu_usage_percent": cpu_pct,
                "ram_total_gb": ram_total_gb,
                "ram_available_gb": ram_avail_gb,
                "ram_used_percent": vm.percent,
                "uptime_hours": hours,
                "uptime_minutes": mins,
                "uptime_formatted": f"{hours}h {mins}m",
                "summary": f"OS: {os_ver} | CPU usage: {cpu_pct}% | RAM: {ram_avail_gb} GB free of {ram_total_gb} GB ({vm.percent}% used) | System Uptime: {hours} hours, {mins} minutes"
            }
        except Exception as e:
            return {"error": str(e), "summary": f"Could not retrieve telemetry: {e}"}


# ============================================================================
# 11. WINDOWS SETTINGS DIRECT NAVIGATOR (ms-settings: Deep Links)
# ============================================================================

class WindowsSettingsNavigator(SystemAdminBase):
    """
    Direct deep-link launcher for Windows 10/11 Settings pages.
    Provides instant 0-click access to native configuration pages.
    """
    _PAGES = {
        "bluetooth": "ms-settings:bluetooth",
        "wifi": "ms-settings:network-wifi",
        "network": "ms-settings:network-status",
        "sound": "ms-settings:sound",
        "audio": "ms-settings:sound",
        "display": "ms-settings:display",
        "screen": "ms-settings:display",
        "power": "ms-settings:powersleep",
        "sleep": "ms-settings:powersleep",
        "battery": "ms-settings:batterysaver",
        "night_light": "ms-settings:nightlight",
        "update": "ms-settings:windowsupdate",
        "windows_update": "ms-settings:windowsupdate",
        "apps": "ms-settings:appsfeatures",
        "installed_apps": "ms-settings:appsfeatures",
        "storage": "ms-settings:storagesense",
        "notifications": "ms-settings:notifications",
        "hotspot": "ms-settings:network-mobilehotspot",
        "mobile_hotspot": "ms-settings:network-mobilehotspot",
        "printers": "ms-settings:printers",
        "vpn": "ms-settings:network-vpn",
        "privacy": "ms-settings:privacy",
        "time": "ms-settings:dateandtime",
        "date": "ms-settings:dateandtime",
        "taskbar": "ms-settings:taskbar",
        "mouse": "ms-settings:mousetouchpad",
        "touchpad": "ms-settings:devices-touchpad",
        "keyboard": "ms-settings:keyboard",
        "personalization": "ms-settings:personalization",
        "background": "ms-settings:personalization-background",
        "colors": "ms-settings:personalization-colors",
    }

    def __init__(self):
        pass

    def get_subsystem_name(self) -> str:
        return "WindowsSettingsNavigator"

    def open_page(self, page_query: str) -> tuple[bool, str]:
        """Matches page query and opens the corresponding Windows Settings page."""
        q = page_query.lower().strip().replace(" ", "_")
        # Direct lookup
        uri = self._PAGES.get(q)
        if not uri:
            for k, u in self._PAGES.items():
                if k in q or q in k:
                    uri = u
                    q = k
                    break
        if not uri:
            uri = "ms-settings:"
            q = "Windows Settings"

        try:
            os.startfile(uri)
            clean_name = q.replace("_", " ").title()
            return True, f"Opened {clean_name} settings page on your screen, sir."
        except Exception as e:
            try:
                subprocess.Popen(["cmd", "/c", "start", "", uri], shell=True)
                return True, f"Opened Windows Settings, sir."
            except Exception as e2:
                return False, f"Could not open Windows Settings page: {e2}"


# ============================================================================
# 12. FACADE: SystemAdminEngine (Unified OOP Entrypoint)
# ============================================================================

class SystemAdminEngine:
    """
    Primary OOP Facade for Windows System Administration and PowerShell Sandboxing.
    Owns all specialized controllers (has-a composition).
    """
    def __init__(self):
        self._sandbox = PowerShellSandbox()
        self._network = NetworkSettingsController(self._sandbox)
        self._bluetooth = BluetoothController(self._sandbox)
        self._personalization = PersonalizationController(self._sandbox)
        self._power = PowerSessionController(self._sandbox)
        self._services = WindowsServiceManager(self._sandbox)
        self._display = DisplaySettingsController(self._sandbox)
        self._storage = StorageMaintenanceController(self._sandbox)
        self._specs = SystemSpecsController(self._sandbox)
        self._settings_nav = WindowsSettingsNavigator()

    # ── Sandboxed PowerShell Execution ──────────────────────────────────────
    def run_powershell(self, script: str, timeout_sec: int = 15, cwd: Optional[str] = None, as_json: bool = False) -> tuple[bool, Any]:
        """Executes custom script through the safety sandbox."""
        return self._sandbox.execute(script, timeout_sec=timeout_sec, cwd=cwd, as_json=as_json)

    # ── Setting Toggles ─────────────────────────────────────────────────────
    def toggle_setting(self, setting_name: str, state: Optional[bool] = None) -> tuple[bool, str]:
        """
        Intelligently toggles a named system setting on or off.
        Supports: 'dark_mode', 'wifi', 'bluetooth', 'transparency', 'dns', 'recycle_bin', 'taskbar_autohide'.
        """
        s_low = setting_name.lower().strip()

        # Dark Mode
        if any(w in s_low for w in ("dark mode", "dark theme", "light mode", "theme")):
            cur = self._personalization.get_theme_status()
            target_state = state if state is not None else not cur["dark_mode"]
            return self._personalization.toggle_dark_mode(target_state)

        # Transparency
        if any(w in s_low for w in ("transparency", "acrylic", "blur effect", "transparent")):
            target_state = state if state is not None else True
            return self._personalization.toggle_transparency(target_state)

        # Wi-Fi
        if any(w in s_low for w in ("wifi", "wi-fi", "wireless")):
            cur = self._network.get_wifi_status()
            target_state = state if state is not None else not cur.get("connected", False)
            return self._network.toggle_wifi(target_state)

        # Bluetooth
        if "bluetooth" in s_low or "bt" == s_low:
            cur = self._bluetooth.get_status()
            target_state = state if state is not None else not cur.get("on", False)
            return self._bluetooth.toggle(target_state)

        # DNS Flush
        if any(w in s_low for w in ("dns", "flush dns", "dns cache")):
            return self._network.flush_dns()

        # Recycle Bin Empty
        if any(w in s_low for w in ("recycle bin", "trash", "recycle_bin", "empty trash")):
            return self._storage.empty_recycle_bin()

        # Taskbar Auto-Hide
        if "taskbar" in s_low:
            target_state = state if state is not None else True
            return self._personalization.toggle_taskbar_autohide(target_state)

        return False, f"Unrecognized setting '{setting_name}'. Supported: dark_mode, transparency, wifi, bluetooth, dns, recycle_bin, taskbar."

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

    def get_battery_status(self) -> dict:
        return self._power.get_battery_status()

    def get_wifi_status(self) -> dict:
        return self._network.get_wifi_status()

    def test_internet(self) -> tuple[bool, str]:
        return self._network.test_internet_connectivity()

    def switch_projection(self, mode: str) -> tuple[bool, str]:
        return self._display.switch_projection(mode)

    def set_brightness(self, level: int) -> tuple[bool, str]:
        return self._display.set_brightness(level)

    def get_display_info(self) -> dict:
        return self._display.get_display_info()

    def empty_recycle_bin(self) -> tuple[bool, str]:
        return self._storage.empty_recycle_bin()

    def clean_temp_files(self) -> tuple[bool, str]:
        return self._storage.clean_temp_files()

    def get_storage_analysis(self) -> dict:
        return self._storage.get_storage_analysis()

    def get_system_overview(self) -> dict:
        return self._specs.get_system_overview()

    def set_wallpaper(self, image_path: str) -> tuple[bool, str]:
        return self._personalization.set_wallpaper(image_path)

    def open_settings_page(self, page_name: str) -> tuple[bool, str]:
        return self._settings_nav.open_page(page_name)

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

    # ── Dynamic PowerShell Command Synthesizer ──────────────────────────────
    def synthesize_and_run_powershell(self, task_description: str) -> tuple[bool, str]:
        """
        Dynamically synthesizes a concise, safe PowerShell command via LLM,
        validates it against the sandbox threat blacklist, executes it in PowerShellSandbox,
        and returns the clean human-readable output.
        Includes offline fallback heuristics if the LLM provider is offline.
        """
        task_clean = task_description.strip()
        t_low = task_clean.lower()

        # 1. Check if user provided direct powershell code already
        if any(t_low.startswith(p) for p in ("get-", "set-", "test-", "start-", "stop-", "restart-", "new-", "remove-", "netstat", "ipconfig", "netsh", "ping", "whoami", "systeminfo")):
            cmd = task_clean
        else:
            cmd = ""
            # Try LLM synthesis
            try:
                from jarvis.core.llm_provider import llm_manager
                system_prompt = (
                    "You are a Windows 11 PowerShell administrator and automation expert.\n"
                    "Given a user query or task about the Windows system, hardware, network, processes, or settings, "
                    "generate a concise, safe 1-2 line PowerShell command to inspect or perform it.\n"
                    "STRICT RULES:\n"
                    "1. Output ONLY the raw executable PowerShell code. Do NOT output markdown (no ``` or ```powershell), no quotes, no explanations.\n"
                    "2. Only safe/administrative operations. Never output destructive commands (no disk format, no deleting root, no stopping security tools).\n"
                    "3. Format output cleanly for reading or speech (use Select-Object, Format-Table -AutoSize, or Format-List).\n"
                    "4. Output MUST be directly executable by powershell.exe -Command."
                )
                user_prompt = f"PowerShell command for Windows task: \"{task_clean}\""
                raw = llm_manager.provider.generate(
                    prompt=user_prompt,
                    system_prompt=system_prompt,
                    max_tokens=200,
                    temperature=0.0
                )
                if raw and raw.strip():
                    c = raw.strip()
                    if c.startswith("```"):
                        lines = c.splitlines()
                        c = "\n".join(lines[1:-1] if lines[-1].startswith("```") else lines[1:])
                    cmd = c.strip().strip('"`')
            except Exception as e:
                print(f"[PowerShell Synthesizer LLM Offline: {e}]")

            # Offline heuristics if LLM was unreachable or returned empty
            if not cmd:
                if any(w in t_low for w in ("port", "listening")):
                    cmd = "Get-NetTCPConnection -State Listen | Select-Object -First 8 LocalAddress, LocalPort | Format-Table -AutoSize | Out-String"
                elif any(w in t_low for w in ("connection", "established")):
                    cmd = "Get-NetTCPConnection -State Established | Select-Object -First 8 LocalAddress, LocalPort, RemoteAddress, RemotePort | Format-Table -AutoSize | Out-String"
                elif any(w in t_low for w in ("usb", "flash drive", "pen drive")):
                    cmd = "Get-PnpDevice -PresentOnly -Class USB | Select-Object -First 8 FriendlyName, Status | Format-Table -AutoSize | Out-String"
                elif any(w in t_low for w in ("ip", "ip address", "my ip")):
                    cmd = "(Get-NetIPAddress -AddressFamily IPv4 -InterfaceAlias *Wi-Fi*).IPAddress"
                elif any(w in t_low for w in ("gateway", "router")):
                    cmd = "(Get-NetRoute -DestinationPrefix '0.0.0.0/0').NextHop"
                elif any(w in t_low for w in ("dns",)):
                    cmd = "Get-DnsClientServerAddress -AddressFamily IPv4 | Where-Object ServerAddresses | Select-Object InterfaceAlias, ServerAddresses | Format-Table -AutoSize | Out-String"
                elif any(w in t_low for w in ("process", "ram usage", "top app", "cpu usage")):
                    cmd = "Get-Process | Sort-Object -Descending WorkingSet64 | Select-Object -First 5 ProcessName, Id | Format-Table -AutoSize | Out-String"
                elif any(w in t_low for w in ("uptime", "boot")):
                    cmd = "Get-CimInstance Win32_OperatingSystem | Select-Object LastBootUpTime | Format-List | Out-String"
                elif any(w in t_low for w in ("version", "os build", "windows version")):
                    cmd = "Get-CimInstance Win32_OperatingSystem | Select-Object Caption, Version, BuildNumber, OSArchitecture | Format-List | Out-String"
                elif any(w in t_low for w in ("whoami", "user")):
                    cmd = "whoami"
                elif any(w in t_low for w in ("wifi network", "scan wifi", "available wifi")):
                    cmd = "netsh wlan show networks"
                elif any(w in t_low for w in ("saved wifi", "wifi profile")):
                    cmd = "netsh wlan show profiles"
                else:
                    return False, f"Could not determine a safe PowerShell command for '{task_clean}', sir."

        # Execute synthesized command in sandbox
        ok, out = self.run_powershell(cmd, timeout_sec=15)
        if not ok:
            return False, f"PowerShell execution note: {out}"
        clean_out = str(out).strip()
        if not clean_out:
            return True, f"Command executed successfully with no output, sir."
        return True, clean_out



# Singleton instance
system_admin_engine = SystemAdminEngine()
