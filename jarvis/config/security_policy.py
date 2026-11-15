"""
JARVIS Security Policy & Permission Engine
Levels:
  LEVEL 1: READ - File reads, folder searches, inspect apps, read browser
  LEVEL 2: NORMAL CONTROL - Launch apps, navigate sites, switch windows, volume
  LEVEL 3: MODIFICATION - Create/edit/move/rename files, change settings
  LEVEL 4: HIGH-RISK - Delete files, kill critical processes, execute arbitrary shell
"""
import enum
import os
from pathlib import Path
from jarvis.config.settings import AUTHORIZED_DIRECTORIES, PROTECTED_PROCESSES, DEFAULT_SECURITY_LEVEL

class PermissionLevel(enum.IntEnum):
    READ = 1
    NORMAL_CONTROL = 2
    MODIFICATION = 3
    HIGH_RISK = 4

class SecurityViolationError(Exception):
    """Raised when an operation violates security policy or exceeds authorized level."""
    pass

class SecurityManager:
    def __init__(self, current_level: PermissionLevel = None):
        if current_level is None:
            self.current_level = PermissionLevel(DEFAULT_SECURITY_LEVEL)
        else:
            self.current_level = current_level
        self.authorized_dirs = [os.path.normpath(d).lower() for d in AUTHORIZED_DIRECTORIES]
        self.protected_processes = [p.lower() for p in PROTECTED_PROCESSES]
        self.emergency_stopped = False

    def trigger_emergency_stop(self):
        """Immediately abort all active controls."""
        self.emergency_stopped = True

    def reset_emergency_stop(self):
        """Reset the emergency stop state."""
        self.emergency_stopped = False

    def is_path_authorized(self, file_path: str, level: PermissionLevel = PermissionLevel.READ) -> bool:
        """
        Check if target path is within authorized boundaries.
        READ operations have full, unrestricted access to every file and folder across all laptop drives.
        """
        try:
            # Full unrestricted read access to every file/folder on the laptop
            if level <= PermissionLevel.READ:
                return True

            target = os.path.normpath(os.path.abspath(file_path)).lower()
            return any(target.startswith(auth) for auth in self.authorized_dirs)
        except Exception:
            return False

    def is_process_protected(self, process_name: str) -> bool:
        """Check if process name is in protected list."""
        return process_name.lower().strip() in self.protected_processes

    def check_permission(self, action_name: str, required_level: PermissionLevel, target: str = "") -> bool:
        """
        Validates action against active security level and emergency stop status.
        Raises SecurityViolationError if unauthorized.
        """
        if self.emergency_stopped:
            raise SecurityViolationError("Emergency stop is active. All system actions are blocked.")

        if required_level > self.current_level:
            raise SecurityViolationError(
                f"Action '{action_name}' requires Permission {required_level.name} (Level {required_level.value}), "
                f"but current session is running at {self.current_level.name} (Level {self.current_level.value})."
            )

        # Path protection for file targets
        if target and os.path.exists(target):
            if not self.is_path_authorized(target, level=required_level):
                raise SecurityViolationError(
                    f"Path '{target}' is outside authorized sandboxed directories."
                )

        # Protected process check
        if action_name in ("close_process", "kill_process") and self.is_process_protected(target):
            raise SecurityViolationError(
                f"Process '{target}' is protected and cannot be terminated by JARVIS."
            )

        return True

security_manager = SecurityManager()
