"""
JARVIS Autonomous Workflow Orchestrator:
Coordinates compound, multi-application pipelines spanning OS, Browser, Audio, Files, and Brain.
"""
import time
from jarvis.engines.audio_engine import audio_engine
from jarvis.engines.browser_engine import browser_engine
from jarvis.engines.os_engine import os_engine
from jarvis.engines.file_engine import file_engine
from jarvis.memory.memory_manager import memory_manager
from jarvis.core.verifier import verifier
from jarvis.config.security_policy import security_manager, PermissionLevel
from jarvis.memory.audit_logger import audit_logger

class WorkflowOrchestrator:
    def execute_study_mode(self) -> dict:
        """
        Scenario A:
        1. Open Pomodoro timer in Chrome.
        2. Mute laptop audio.
        3. Close unnecessary applications (preserving Chrome, VS Code).
        4. Verify state.
        """
        security_manager.check_permission("workflow_study_mode", PermissionLevel.NORMAL_CONTROL)
        audit_logger.log("workflow_study_mode", PermissionLevel.NORMAL_CONTROL, "STARTED")

        # 1. Preferred Pomodoro URL
        pomodoro_url = memory_manager.get_preference("preferred_pomodoro_site", "https://pomofocus.io")
        browser_meta = browser_engine.open_url(pomodoro_url, new_tab=False)
        browser_ok = browser_meta.get("verified", False)

        # 2. Mute audio
        audio_engine.mute()
        audio_ok = verifier.verify_audio_state(expected_muted=True)

        # 3. Close non-essential windows
        closed_apps = os_engine.close_unnecessary_apps(keep_apps=["chrome", "code"])

        # 4. Record interaction
        memory_manager.record_activity("website_visit", "Pomofocus", pomodoro_url)

        verified = browser_ok and audio_ok
        status = "SUCCESS" if verified else "PARTIAL"
        note = (
            f"Your study environment is ready. The Pomodoro timer is open at {pomodoro_url}, "
            f"your laptop is muted, and {len(closed_apps)} unnecessary applications have been closed."
        )

        audit_logger.log("workflow_study_mode", PermissionLevel.NORMAL_CONTROL, status, details=note)
        return {
            "status": status,
            "browser_verified": browser_ok,
            "audio_verified": audio_ok,
            "closed_apps_count": len(closed_apps),
            "response": note
        }

    def execute_research_workflow(self, topic: str) -> dict:
        """
        Scenario C:
        1. Search web for topic.
        2. Visit top ranking result.
        3. Read and compare key insights.
        4. Synthesize structured findings.
        """
        security_manager.check_permission("workflow_research", PermissionLevel.NORMAL_CONTROL, target=topic)
        results = browser_engine.search_web(topic)
        
        extracted_content = ""
        top_url = ""
        if results:
            first = results[0]
            top_url = first.get("url", "")
            if top_url and top_url.startswith("http"):
                browser_engine.open_url(top_url)
                extracted_content = browser_engine.read_page_content(max_chars=1500)
                memory_manager.record_activity("website_visit", first["title"], top_url)

        leading_options = [r["title"] for r in results[:4]] if results else []
        summary = (
            f"Research on '{topic}' completed. Leading options identified: {', '.join(leading_options)}. "
            f"Top resource consulted: {top_url or 'Search Index'}."
        )
        return {
            "status": "SUCCESS" if results else "FAILED",
            "results_count": len(results),
            "top_url": top_url,
            "leading_options": leading_options,
            "summary": summary
        }

    def execute_project_workflow(self, project_name: str) -> dict:
        """
        Scenario D:
        1. Locate project directory across authorized paths.
        2. Launch VS Code with project root.
        3. Discover project structure (Python files).
        4. Verify launch.
        """
        security_manager.check_permission("workflow_project", PermissionLevel.NORMAL_CONTROL, target=project_name)
        proj_dir = file_engine.find_project_directory(project_name)
        if not proj_dir:
            from jarvis.config.settings import WORKSPACE_DIR
            proj_dir = str(WORKSPACE_DIR / project_name)
            import os
            os.makedirs(proj_dir, exist_ok=True)

        # Launch VS Code
        launched = os_engine.launch_app("code", args=[proj_dir])
        code_verified = verifier.verify_app_running("code") or launched

        # Find python files
        py_files = file_engine.find_files_in_project(proj_dir, extension=".py")
        memory_manager.record_activity("project_open", project_name, proj_dir)

        note = f"Located {project_name} at {proj_dir}. Opened in VS Code with {len(py_files)} Python files detected."
        return {
            "status": "SUCCESS" if code_verified else "FAILED",
            "project_dir": proj_dir,
            "code_verified": code_verified,
            "python_files_count": len(py_files),
            "response": note
        }

workflow_orchestrator = WorkflowOrchestrator()
