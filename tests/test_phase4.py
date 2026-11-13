"""
Unit and Integration Tests for JARVIS Phase 4 Modules:
Persistent Memory, User Preferences, Activity History, and Contextual Reference Resolution.
"""
import os
import time
import datetime
import pytest
from jarvis.memory.memory_manager import memory_manager
from jarvis.core.planner import planner
from jarvis.core.brain import brain
from jarvis.config.settings import DATA_DIR, WORKSPACE_DIR
from jarvis.memory.db import init_db

@pytest.fixture(scope="module", autouse=True)
def setup_phase4():
    init_db()

def test_preference_crud():
    # Set
    memory_manager.set_preference("preferred_editor", "VS Code Insiders")
    assert memory_manager.get_preference("preferred_editor") == "VS Code Insiders"

    # List
    prefs = memory_manager.list_preferences()
    assert "preferred_editor" in prefs
    assert prefs["preferred_editor"] == "VS Code Insiders"

    # Delete
    assert memory_manager.delete_preference("preferred_editor") is True
    assert memory_manager.get_preference("preferred_editor") is None

def test_activity_history():
    # Record events
    memory_manager.record_activity("project_open", "FoodZone", str(WORKSPACE_DIR / "FoodZone"))
    memory_manager.record_activity("website_visit", "Pomofocus", "https://pomofocus.io")
    memory_manager.record_activity("file_read", "Q3_Report.pdf", "/fake/path/Q3_Report.pdf")

    # Verify retrieval
    last_proj = memory_manager.get_last_opened_project()
    assert last_proj is not None
    assert last_proj["entity_name"] == "FoodZone"

    last_site = memory_manager.get_last_visited_website()
    assert last_site is not None
    assert last_site["entity_path"] == "https://pomofocus.io"

    last_doc = memory_manager.get_last_read_document()
    assert last_doc is not None
    assert last_doc["entity_name"] == "Q3_Report.pdf"

def test_contextual_resolution_that_project():
    memory_manager.record_activity("project_open", "FoodZone", str(WORKSPACE_DIR / "FoodZone"))
    
    plan = planner.decompose("JARVIS, open that project in VS Code")
    assert len(plan) == 1
    assert plan[0]["action"] == "open_project_in_vscode"
    assert plan[0]["target"] == "FoodZone"

def test_contextual_resolution_same_website():
    memory_manager.record_activity("website_visit", "Pomofocus", "https://pomofocus.io")

    plan = planner.decompose("JARVIS, open the same website again")
    assert len(plan) == 1
    assert plan[0]["action"] == "browser_open_url"
    assert plan[0]["target"] == "https://pomofocus.io"

def test_contextual_document_from_yesterday():
    # Create a test document and backdate its timestamp to yesterday
    test_file = DATA_DIR / "yesterday_notes.txt"
    with open(test_file, "w") as f:
        f.write("Important notes from yesterday: finalized Phase 4 architecture specifications.")

    yesterday = time.time() - 86400  # 24 hours ago
    os.utime(test_file, (yesterday, yesterday))

    # Test resolution
    resolved = memory_manager.resolve_contextual_reference("open the document I was working on yesterday")
    assert resolved is not None
    assert resolved["type"] == "document"
    assert "yesterday_notes.txt" in resolved["path"]

    # Test brain execution
    reply = brain.process_instruction("JARVIS, open the document I was working on yesterday")
    assert "yesterday_notes.txt" in reply.lower() or "notes" in reply.lower() or "architecture" in reply.lower()

    # Clean up
    if test_file.exists():
        test_file.unlink()

def test_brain_remember_preference():
    reply = brain.process_instruction("JARVIS, remember that my preferred pomodoro website is https://pomofocus.io")
    assert "preferred pomodoro website" in reply.lower() or "noted" in reply.lower()
    assert memory_manager.get_preference("preferred_pomodoro_website") == "https://pomofocus.io"
