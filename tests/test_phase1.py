"""
Integration and Unit Tests for JARVIS Phase 1 Modules.
Run with: python -m pytest tests/test_phase1.py -v -s
"""
import time
import pytest
from jarvis.config.security_policy import SecurityManager, PermissionLevel, SecurityViolationError
from jarvis.engines.audio_engine import audio_engine
from jarvis.engines.os_engine import os_engine
from jarvis.perception.voice_output import voice_output
from jarvis.core.brain import brain
from jarvis.memory.db import init_db

@pytest.fixture(autouse=True)
def setup_database():
    init_db()

def test_security_policy_enforcement():
    sm = SecurityManager(current_level=PermissionLevel.NORMAL_CONTROL)

    # Level 1 Read action should be permitted
    assert sm.check_permission("read_file", PermissionLevel.READ) is True

    # Level 2 Control action should be permitted
    assert sm.check_permission("launch_app", PermissionLevel.NORMAL_CONTROL) is True

    # Level 4 High Risk action should be BLOCKED under Level 2 session
    with pytest.raises(SecurityViolationError):
        sm.check_permission("delete_system_file", PermissionLevel.HIGH_RISK)

    # Protected process test
    assert sm.is_process_protected("explorer.exe") is True
    assert sm.is_process_protected("python.exe") is True
    with pytest.raises(SecurityViolationError):
        sm.check_permission("close_process", PermissionLevel.NORMAL_CONTROL, target="explorer.exe")

    # Emergency stop test
    sm.trigger_emergency_stop()
    with pytest.raises(SecurityViolationError):
        sm.check_permission("read_file", PermissionLevel.READ)
    sm.reset_emergency_stop()
    assert sm.check_permission("read_file", PermissionLevel.READ) is True

def test_audio_engine_volume_and_mute():
    initial_vol = audio_engine.get_master_volume()
    initial_mute = audio_engine.is_muted()
    assert 0 <= initial_vol <= 100

    try:
        # Test Mute
        assert audio_engine.mute() is True
        assert audio_engine.is_muted() is True

        # Test Unmute
        assert audio_engine.unmute() is True
        assert audio_engine.is_muted() is False

        # Test Volume adjustment & verification
        test_level = 35 if initial_vol != 35 else 40
        assert audio_engine.set_master_volume(test_level) is True
        assert abs(audio_engine.get_master_volume() - test_level) <= 2
    finally:
        # Restore original state
        audio_engine.set_master_volume(initial_vol)
        if initial_mute:
            audio_engine.mute()
        else:
            audio_engine.unmute()

def test_os_engine_window_and_app_control():
    windows = os_engine.list_windows()
    assert isinstance(windows, list)

    # Launch a safe standard app (notepad)
    launched = os_engine.launch_app("notepad")
    assert launched is True
    time.sleep(1.0)

    # Find the launched window
    target_win = os_engine.find_window("notepad")
    assert target_win is not None
    assert "notepad" in target_win["process_name"].lower() or "notepad" in target_win["title"].lower()

    # Test window minimize & foreground
    assert os_engine.minimize_window(target_win["hwnd"]) is True
    time.sleep(0.3)
    assert os_engine.bring_to_foreground(target_win["hwnd"]) is True
    time.sleep(0.3)

    # Test clean close
    assert os_engine.close_window(target_win["hwnd"]) is True
    time.sleep(0.5)

def test_voice_output_interrupt():
    # Speak long text and interrupt immediately
    voice_output.speak("This is an extended monologue that will be interrupted by the test suite.")
    time.sleep(0.1)
    voice_output.stop()
    assert voice_output.is_speaking() is False

def test_brain_understand_plan_execute():
    # Test conversational query
    greeting_reply = brain.process_instruction("Hello JARVIS")
    assert "sir" in greeting_reply.lower() or "desktop" in greeting_reply.lower()

    # Test emergency stop command
    stop_reply = brain.process_instruction("stop whatever you're doing")
    assert "stopped" in stop_reply.lower()

    # Test compound instruction (mute laptop)
    initial_mute = audio_engine.is_muted()
    try:
        reply = brain.process_instruction("mute my laptop")
        assert "muted" in reply.lower()
        assert audio_engine.is_muted() is True
    finally:
        if not initial_mute:
            audio_engine.unmute()
