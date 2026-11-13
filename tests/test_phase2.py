"""
Unit and Integration Tests for JARVIS Phase 2 Modules:
Browser Automation, Tab Management, Input Engine, Verification, and Compound Planning.
"""
import time
import pytest
from jarvis.engines.browser_engine import browser_engine
from jarvis.engines.input_engine import input_engine
from jarvis.engines.audio_engine import audio_engine
from jarvis.core.planner import planner
from jarvis.core.verifier import verifier
from jarvis.core.brain import brain
from jarvis.memory.db import init_db

@pytest.fixture(scope="module", autouse=True)
def setup_module():
    init_db()
    yield
    # Cleanup browser at end of test session
    browser_engine.close_browser()

def test_planner_decomposition():
    # Scenario A: Study Mode
    study_plan = planner.decompose("JARVIS, I want to study. Open the best Pomodoro website, mute my laptop, close everything unnecessary, and prepare my workspace.")
    assert len(study_plan) >= 3
    actions = [s["action"] for s in study_plan]
    assert "browser_open_url" in actions
    assert "audio_mute" in actions
    assert "close_unnecessary_apps" in actions

    # Acceptance Test 1: Chrome Search
    search_plan = planner.decompose("Open Chrome and search for the best Pomodoro timer")
    assert len(search_plan) == 1
    assert search_plan[0]["action"] == "browser_search"
    assert "pomodoro" in search_plan[0]["target"].lower()

    # Acceptance Test 6: Tab Switch
    tab_plan = planner.decompose("Switch to the second Chrome tab")
    assert len(tab_plan) == 1
    assert tab_plan[0]["action"] == "browser_switch_tab"
    assert tab_plan[0]["target"] == 2

    # Scenario C: Research Mode
    research_plan = planner.decompose("JARVIS, research the best free AI coding tools and compare them.")
    assert len(research_plan) == 1
    assert research_plan[0]["action"] == "browser_research"

def test_browser_navigation_and_tab_management():
    # 1. Open URL
    meta = browser_engine.open_url("https://example.com", new_tab=False)
    assert meta["verified"] is True
    assert "example" in meta["title"].lower() or "example" in meta["url"].lower()

    # 2. Open second tab
    meta2 = browser_engine.open_url("https://httpbin.org/get", new_tab=True)
    assert meta2["verified"] is True

    # 3. List tabs
    tabs = browser_engine.list_tabs()
    assert len(tabs) >= 2
    assert any("example" in t["url"] for t in tabs)

    # 4. Switch tab
    switched = browser_engine.switch_tab(1)
    assert switched is True
    assert verifier.verify_browser_navigation("example") is True

    # 5. Read page content
    content = browser_engine.read_page_content()
    assert len(content) > 0
    assert "example" in content.lower()

    # 6. Close tab
    assert browser_engine.close_tab(2) is True
    tabs_after = browser_engine.list_tabs()
    assert len(tabs_after) == len(tabs) - 1

def test_input_engine():
    # Test typing text and keys without error
    input_engine.type_text("JARVIS test", fast=True)
    input_engine.press_key("shift")
    input_engine.hotkey("ctrl")

def test_compound_study_mode_execution():
    initial_mute = audio_engine.is_muted()
    try:
        reply = brain.process_instruction("JARVIS, I want to study. Open the best Pomodoro website, mute my laptop, close everything unnecessary, and prepare my workspace.")
        assert "study" in reply.lower() or "pomodoro" in reply.lower()
        # Verify mute
        assert audio_engine.is_muted() is True
    finally:
        if not initial_mute:
            audio_engine.unmute()

def test_acceptance_tab_switch_instruction():
    # Make sure at least 2 tabs exist
    browser_engine.open_url("https://example.com", new_tab=False)
    browser_engine.open_url("https://httpbin.org/ip", new_tab=True)

    # Brain execution for: "Switch to the second Chrome tab"
    reply = brain.process_instruction("Switch to the second Chrome tab")
    assert "tab #2" in reply.lower() or "completed" in reply.lower()
