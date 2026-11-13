"""
Unit and Integration Tests for JARVIS Phase 3 Modules:
File Intelligence, PDF/DOCX Parsing, Extractive Summarization,
Project Discovery, and Directory Creation.
"""
import os
import shutil
from pathlib import Path
import pytest
import pymupdf
import docx
from jarvis.engines.file_engine import file_engine
from jarvis.core.verifier import verifier
from jarvis.core.brain import brain
from jarvis.config.settings import DATA_DIR, WORKSPACE_DIR
from jarvis.memory.db import init_db

TEST_FILES_DIR = DATA_DIR / "test_docs"

@pytest.fixture(scope="module", autouse=True)
def setup_test_files():
    init_db()
    TEST_FILES_DIR.mkdir(exist_ok=True)

    # 1. Create a sample project report PDF
    pdf_path = TEST_FILES_DIR / "Q3_Project_Report.pdf"
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text(
        (50, 72),
        "QUARTERLY PROJECT REPORT — AUTONOMOUS DESKTOP SYSTEMS\n\n"
        "Executive Summary: The JARVIS desktop assistant was successfully deployed on Windows 11.\n"
        "Key Findings: Multi-step automation reduced task latency by 74 percent across all benchmarks.\n"
        "Audio engine and browser controllers verified 100 percent operational reliability.\n"
        "Conclusion: The project architecture is fully sound and ready for enterprise workflow execution.",
        fontsize=12
    )
    doc.save(str(pdf_path))
    doc.close()

    # 2. Create a sample Word DOCX file
    docx_path = TEST_FILES_DIR / "Architecture_Notes.docx"
    wdoc = docx.Document()
    wdoc.add_heading("JARVIS Architectural Specifications", 0)
    wdoc.add_paragraph("The cognitive core implements an autonomous ReAct loop.")
    wdoc.add_paragraph("Key Objective: Enable seamless natural conversation and multi-application coordination.")
    wdoc.save(str(docx_path))

    # 3. Create a sample FoodZone project folder in workspace
    foodzone_dir = WORKSPACE_DIR / "FoodZone"
    foodzone_dir.mkdir(exist_ok=True)
    with open(foodzone_dir / "app.py", "w") as f:
        f.write("# FoodZone main application entry point\n")

    yield

    # Teardown
    if TEST_FILES_DIR.exists():
        shutil.rmtree(TEST_FILES_DIR, ignore_errors=True)

def test_pdf_reading_and_summarization():
    pdf_path = str(TEST_FILES_DIR / "Q3_Project_Report.pdf")
    doc_data = file_engine.read_document(pdf_path)
    assert doc_data["ext"] == ".pdf"
    assert "QUARTERLY PROJECT REPORT" in doc_data["text"]

    summary_data = file_engine.summarize_document(pdf_path)
    assert len(summary_data["summary"]) > 0
    assert "JARVIS" in summary_data["summary"] or "latency" in summary_data["summary"]
    assert summary_data["filename"] == "Q3_Project_Report.pdf"

def test_docx_reading():
    docx_path = str(TEST_FILES_DIR / "Architecture_Notes.docx")
    doc_data = file_engine.read_document(docx_path)
    assert doc_data["ext"] == ".docx"
    assert "Architectural Specifications" in doc_data["text"]
    assert "cognitive core" in doc_data["text"]

def test_find_project_files():
    # Search for all python files in the workspace
    py_files = file_engine.find_files_in_project(str(WORKSPACE_DIR), extension=".py")
    assert len(py_files) >= 5
    filenames = [os.path.basename(f) for f in py_files]
    assert "main.py" in filenames or "brain.py" in filenames

def test_project_discovery():
    match = file_engine.find_project_directory("FoodZone")
    assert match is not None
    assert "foodzone" in match.lower()

def test_directory_creation():
    target_dir = file_engine.create_directory("AI Research", parent_path=str(WORKSPACE_DIR))
    assert verifier.verify_directory_created(target_dir) is True
    assert os.path.exists(target_dir)

def test_brain_find_latest_pdf_and_summarize():
    reply = brain.process_instruction("Find my latest PDF and summarize it")
    assert "report" in reply.lower() or "summary" in reply.lower() or "pdf" in reply.lower()

def test_brain_open_foodzone_in_vscode():
    reply = brain.process_instruction("Open my FoodZone project in VS Code")
    assert "foodzone" in reply.lower()
    assert "vs code" in reply.lower() or "code" in reply.lower()

def test_brain_find_all_python_files():
    reply = brain.process_instruction("Find all Python files in my project")
    assert "python files" in reply.lower() or "found" in reply.lower()

def test_brain_create_folder():
    reply = brain.process_instruction("Create a new folder named AI Research in my Documents")
    assert "ai research" in reply.lower() or "created" in reply.lower()
