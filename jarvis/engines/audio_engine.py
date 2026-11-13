"""
JARVIS Audio Engine: Windows Core Audio Master Volume & Mute Controller using pycaw.
Includes state verification and security policy enforcement.
"""
from pycaw.pycaw import AudioUtilities
from jarvis.config.security_policy import security_manager, PermissionLevel
from jarvis.memory.audit_logger import audit_logger

class AudioEngine:
    def __init__(self):
        self._volume_interface = None

    def _get_interface(self):
        device = AudioUtilities.GetSpeakers()
        if device is not None:
            return device.EndpointVolume
        return None

    def get_master_volume(self) -> int:
        """Get the master volume as a percentage from 0 to 100."""
        security_manager.check_permission("get_master_volume", PermissionLevel.READ)
        interface = self._get_interface()
        if not interface:
            return 0
        current_scalar = interface.GetMasterVolumeLevelScalar()
        vol_pct = round(current_scalar * 100)
        return vol_pct

    def set_master_volume(self, level: int) -> bool:
        """Set master volume percentage (0-100) with verification."""
        security_manager.check_permission("set_master_volume", PermissionLevel.NORMAL_CONTROL)
        level = max(0, min(100, int(level)))
        scalar = level / 100.0
        
        interface = self._get_interface()
        if not interface:
            return False
        interface.SetMasterVolumeLevelScalar(scalar, None)
        
        # Verification
        actual = self.get_master_volume()
        verified = abs(actual - level) <= 2  # Allow small floating point delta
        
        audit_logger.log(
            action="set_master_volume",
            level=PermissionLevel.NORMAL_CONTROL,
            status="SUCCESS" if verified else "VERIFY_FAILED",
            target=f"{level}%",
            details=f"Target: {level}%, Actual: {actual}%"
        )
        return verified

    def is_muted(self) -> bool:
        """Check if audio output is muted."""
        security_manager.check_permission("get_mute_state", PermissionLevel.READ)
        interface = self._get_interface()
        if not interface:
            return False
        return bool(interface.GetMute())

    def mute(self) -> bool:
        """Mute system master audio with verification."""
        security_manager.check_permission("mute_audio", PermissionLevel.NORMAL_CONTROL)
        interface = self._get_interface()
        if not interface:
            return False
        interface.SetMute(1, None)
        
        # Verification
        verified = self.is_muted()
        audit_logger.log(
            action="mute_audio",
            level=PermissionLevel.NORMAL_CONTROL,
            status="SUCCESS" if verified else "VERIFY_FAILED",
            target="master",
            details=f"Muted: {verified}"
        )
        return verified

    def unmute(self) -> bool:
        """Unmute system master audio with verification."""
        security_manager.check_permission("unmute_audio", PermissionLevel.NORMAL_CONTROL)
        interface = self._get_interface()
        if not interface:
            return False
        interface.SetMute(0, None)
        
        # Verification
        verified = not self.is_muted()
        audit_logger.log(
            action="unmute_audio",
            level=PermissionLevel.NORMAL_CONTROL,
            status="SUCCESS" if verified else "VERIFY_FAILED",
            target="master",
            details=f"Unmuted: {verified}"
        )
        return verified

    def toggle_mute(self) -> bool:
        """Toggle mute state and return new state."""
        if self.is_muted():
            self.unmute()
            return False
        else:
            self.mute()
            return True

audio_engine = AudioEngine()
