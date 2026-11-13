"""
Test Compound Multi-Command Reasoning Engine.
Verifies JARVIS's ability to understand 6-7 compound commands together,
reason over them into an ordered tool plan, execute, and summarize all actions.
"""
import pytest
from jarvis.core.planner import planner
from jarvis.core.brain import brain

def test_planner_compound_7_commands():
    prompt = (
        "Mute my laptop, open chrome, search for quantum computing, "
        "open whatsapp, open audacity, create a folder named AI Research in my Documents, "
        "and find my latest project report and summarize it"
    )
    plan = planner.decompose(prompt)
    assert len(plan) >= 5, f"Expected at least 5 actions decomposed, got {len(plan)}: {plan}"
    
    actions = [p["action"] for p in plan]
    assert "audio_mute" in actions
    assert "open_app" in actions
    assert any(a in actions for a in ["browser_search", "find_and_summarize_latest", "create_folder"])

def test_brain_multi_step_synthesis():
    test_results = [
        ({"action": "audio_mute"}, True, "laptop muted"),
        ({"action": "open_app", "target": "chrome"}, True, "opened chrome"),
        ({"action": "browser_search", "target": "quantum computing"}, True, "searched Chrome for 'quantum computing'"),
        ({"action": "open_app", "target": "whatsapp"}, True, "opened whatsapp"),
        ({"action": "open_app", "target": "audacity"}, True, "opened audacity"),
        ({"action": "create_folder", "folder_name": "AI Research"}, True, "created directory 'AI Research' in documents"),
        ({"action": "find_and_summarize_latest"}, True, "summarized latest document")
    ]
    summary = brain._synthesize_response(test_results, "instruction")
    assert "laptop muted" in summary
    assert "opened chrome" in summary
    assert "opened whatsapp" in summary
    assert "opened audacity" in summary
    assert "created directory" in summary
    assert "summarized latest document" in summary

def test_weather_queries(monkeypatch):
    plan_nagpur = planner.decompose("Nagpur Weather")
    assert plan_nagpur[0]["action"] == "get_weather"
    assert "nagpur" in plan_nagpur[0]["target"].lower()

    # Mock weather engine to ensure test is deterministic even offline
    from jarvis.engines.weather_engine import weather_engine
    monkeypatch.setattr(
        weather_engine,
        "get_weather",
        lambda loc: {
            "success": True,
            "summary": f"In {loc.capitalize()}, it is currently clear with a temperature of 25°C."
        }
    )
    resp = brain.process_instruction("Nagpur Weather")
    assert "nagpur" in resp.lower()
    assert "25°c" in resp.lower()

def test_list_desktop_files():
    plan = planner.decompose("on the desktop, what are the txt file")
    assert len(plan) == 1
    assert plan[0]["action"] == "list_files_in_folder"
    assert plan[0]["folder"] == "desktop"
    assert plan[0]["ext"] == ".txt"

    resp = brain.process_instruction("on the desktop, what are the txt file")
    assert "desktop" in resp.lower()
    assert ".txt" in resp.lower()

def test_platform_aware_searches():
    yt_plan = planner.decompose("open youtube.com and search for Arijit Singh songs")
    assert len(yt_plan) == 1
    assert yt_plan[0]["action"] == "browser_search"
    assert yt_plan[0]["engine"] == "youtube"
    assert "arijit singh" in yt_plan[0]["target"].lower()

    az_plan = planner.decompose("search amazon for wireless mouse")
    assert len(az_plan) == 1
    assert az_plan[0]["action"] == "browser_search"
    assert az_plan[0]["engine"] == "amazon"
    assert "wireless mouse" in az_plan[0]["target"].lower()

def test_open_folder_actuation_and_coreference(monkeypatch):
    from jarvis.engines.file_engine import file_engine
    monkeypatch.setattr(file_engine, "open_folder", lambda target: (True, f"opened folder '{target}'"))
    
    plan1 = planner.decompose("open a folder name demo days")
    assert len(plan1) == 1
    assert plan1[0]["action"] == "open_folder"
    assert "demo days" in plan1[0]["target"].lower()

    resp = brain.process_instruction("open a folder name demo days")
    assert "demo days" in resp.lower()
    assert "opened folder" in resp.lower()

def test_factual_queries_no_browser_search(monkeypatch):
    from jarvis.core.llm_provider import llm_manager
    monkeypatch.setattr(llm_manager, "synthesize", lambda prompt, ctx="": "The 1999 Charizard is the most expensive Pokémon card.")
    plan = planner.decompose("tell me which is the most expensive pokemon card")
    assert plan == []

    resp = brain.process_instruction("tell me which is the most expensive pokemon card")
    assert "charizard" in resp.lower() or "card" in resp.lower()
    assert "searched google for" not in resp.lower()
