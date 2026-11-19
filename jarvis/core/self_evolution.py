"""
R-CHER Self-Evolution & Code Synthesis Engine:
Enables R-CHER to autonomously inspect, write, edit, test, and execute scripts
strictly within its own root codebase boundary ('Scratch se').
When R-CHER encounters an unhandled capability or complex task,
it formulates a Python/C++ solution, verifies syntax safely, executes, and adapts.
"""
import os
import sys
import subprocess
import ast
import traceback
import datetime
import json
import difflib
import random
from pathlib import Path
from jarvis.config.settings import WORKSPACE_DIR
from jarvis.memory.audit_logger import audit_logger
from jarvis.config.security_policy import PermissionLevel

# Root Boundary Lock: Everything must reside inside WORKSPACE_DIR
ROOT_DIR = Path(WORKSPACE_DIR).resolve()
EXTENSIONS_DIR = ROOT_DIR / "extensions"
EXTENSIONS_DIR.mkdir(parents=True, exist_ok=True)
NATIVE_CORE_EXE = ROOT_DIR / "src_cpp" / "bin" / "jarvis_core.exe"

# 20 Natural Assistant Acknowledgment Sentences (Never declaring code/script synthesis)
TASK_DECLARATION_PHRASES = [
    "On it, sir.",
    "Right away, sir.",
    "Working on that now, sir.",
    "I'll take care of that immediately, sir.",
    "Processing your request right now, sir.",
    "Allow me a moment to handle this, sir.",
    "Handling that for you right now, sir.",
    "Certainly, sir. Working on it.",
    "Looking into that right now, sir.",
    "Understood, sir. Taking care of it.",
    "I am on it, sir.",
    "Executing that now, sir.",
    "Right on it, sir.",
    "Leave that to me, sir.",
    "Addressing that right away, sir.",
    "Getting that done for you, sir.",
    "Right away, sir. Resolving that now.",
    "Working through this now, sir.",
    "Taking care of that right away, sir.",
    "Handling the details now, sir."
]

def get_natural_acknowledgment() -> str:
    """Returns one of 20 natural assistant acknowledgment phrases."""
    return random.choice(TASK_DECLARATION_PHRASES)

class ExtensionRegistry:
    """Persistent registry of synthesized extensions to enable automatic script reuse."""
    def __init__(self, extensions_dir: Path):
        self.extensions_dir = extensions_dir
        self.registry_file = extensions_dir / "extension_registry.json"
        self.data = self._load()
        self._sync_existing_scripts()

    def _load(self) -> dict:
        if self.registry_file.exists():
            try:
                with open(self.registry_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def _save(self):
        try:
            with open(self.registry_file, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2)
        except Exception as e:
            print(f"[ExtensionRegistry Save Error] {e}")

    def _sync_existing_scripts(self):
        """Discovers existing .py files in extensions/ and registers them."""
        for py_file in self.extensions_dir.glob("*.py"):
            fname = py_file.name
            if fname not in self.data:
                clean_name = fname.replace("auto_", "").replace(".py", "").replace("_", " ")
                self.data[fname] = {
                    "task": clean_name,
                    "created_at": datetime.datetime.now().isoformat(),
                    "times_used": 1
                }
        self._save()

    def find_matching_script(self, task_description: str, min_confidence: float = 0.55) -> tuple[str | None, float]:
        """Finds an existing extension in extensions/ matching the requested task."""
        q = task_description.strip().lower()
        q_words = set(q.split())
        best_match = None
        best_score = 0.0

        for script_name, meta in self.data.items():
            script_path = self.extensions_dir / script_name
            if not script_path.exists():
                continue

            registered_task = meta.get("task", "").lower()
            if q == registered_task:
                return script_name, 1.0

            seq_score = difflib.SequenceMatcher(None, q, registered_task).ratio()
            t_words = set(registered_task.split())
            overlap = len(q_words & t_words) / max(len(t_words), 1)
            combined_score = max(seq_score, overlap * 0.88)

            if combined_score > best_score:
                best_score = combined_score
                best_match = script_name

        if best_match and best_score >= min_confidence:
            return best_match, round(best_score, 3)

        return None, 0.0

    def register(self, script_name: str, task_description: str):
        self.data[script_name] = {
            "task": task_description.strip(),
            "created_at": datetime.datetime.now().isoformat(),
            "times_used": 1
        }
        self._save()

    def record_usage(self, script_name: str):
        if script_name in self.data:
            self.data[script_name]["times_used"] = self.data[script_name].get("times_used", 1) + 1
            self.data[script_name]["last_used"] = datetime.datetime.now().isoformat()
            self._save()

class SelfEvolutionEngine:
    def __init__(self):
        self.root_path = ROOT_DIR
        self.extensions_path = EXTENSIONS_DIR
        self.native_exe = NATIVE_CORE_EXE if NATIVE_CORE_EXE.exists() else None
        self.registry = ExtensionRegistry(self.extensions_path)

    def _validate_path(self, target_path: str | Path) -> Path:
        """Enforces that file manipulation stays 100% inside 'Scratch se' root boundary."""
        p = (self.root_path / target_path).resolve() if not os.path.isabs(target_path) else Path(target_path).resolve()
        try:
            p.relative_to(self.root_path)
        except ValueError:
            raise PermissionError(f"Security Alert: R-CHER self-coding is strictly restricted to '{self.root_path}'. Attempted: {p}")
        return p

    def read_code_file(self, relative_or_abs_path: str) -> dict:
        """Read existing source code from R-CHER's own codebase (using C++ backend)."""
        target = self._validate_path(relative_or_abs_path)
        if not target.exists() or not target.is_file():
            return {"success": False, "error": f"File '{target.name}' does not exist"}

        rel = str(target.relative_to(self.root_path))
        if self.native_exe and self.native_exe.exists():
            try:
                res = subprocess.run([str(self.native_exe), "--evolve-read", rel], capture_output=True, text=True, timeout=5)
                if res.returncode == 0:
                    return {
                        "success": True,
                        "path": str(target),
                        "relative_path": rel,
                        "content": res.stdout,
                        "backend": "C++ Native"
                    }
            except Exception:
                pass

        try:
            with open(target, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
            return {
                "success": True,
                "path": str(target),
                "relative_path": rel,
                "content": content,
                "backend": "Python"
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def write_code_file(self, relative_path: str, code_content: str) -> dict:
        """Write or overwrite a source file inside R-CHER's root codebase (using C++ backend)."""
        target = self._validate_path(relative_path)
        target.parent.mkdir(parents=True, exist_ok=True)

        # Safety check: If writing Python, verify AST syntax validity
        if target.suffix.lower() == ".py":
            try:
                ast.parse(code_content, filename=str(target))
            except SyntaxError as syn_err:
                return {
                    "success": False,
                    "error": f"SyntaxError in generated code: {syn_err}"
                }

        rel = str(target.relative_to(self.root_path))
        if self.native_exe and self.native_exe.exists():
            try:
                res = subprocess.run([str(self.native_exe), "--evolve-write", rel, code_content], capture_output=True, text=True, timeout=5)
                if res.returncode == 0 and "SUCCESS" in res.stdout:
                    audit_logger.log(
                        "self_evolution_write",
                        PermissionLevel.NORMAL_CONTROL,
                        "SUCCESS",
                        rel,
                        f"[C++ Native] Wrote {len(code_content)} chars to codebase"
                    )
                    return {
                        "success": True,
                        "path": str(target),
                        "relative_path": rel,
                        "message": f"Successfully wrote '{target.name}' to codebase via C++ engine.",
                        "backend": "C++ Native"
                    }
            except Exception:
                pass

        try:
            with open(target, "w", encoding="utf-8") as f:
                f.write(code_content)

            audit_logger.log(
                "self_evolution_write",
                PermissionLevel.NORMAL_CONTROL,
                "SUCCESS",
                rel,
                f"Wrote {len(code_content)} chars to codebase"
            )
            return {
                "success": True,
                "path": str(target),
                "relative_path": rel,
                "message": f"Successfully wrote '{target.name}' to codebase."
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def edit_code_file(self, relative_path: str, target_block: str, replacement_block: str) -> dict:
        """Targeted replacement inside a codebase file."""
        target = self._validate_path(relative_path)
        if not target.exists():
            return {"success": False, "error": f"File '{target.name}' does not exist"}

        with open(target, "r", encoding="utf-8") as f:
            content = f.read()

        if target_block not in content:
            return {"success": False, "error": "Target block to replace was not found in the file."}

        new_content = content.replace(target_block, replacement_block, 1)

        # Validate syntax if python
        if target.suffix.lower() == ".py":
            try:
                ast.parse(new_content, filename=str(target))
            except SyntaxError as e:
                return {"success": False, "error": f"SyntaxError after replacement: {e}"}

        with open(target, "w", encoding="utf-8") as f:
            f.write(new_content)

        audit_logger.log(
            "self_evolution_edit",
            PermissionLevel.NORMAL_CONTROL,
            "SUCCESS",
            str(target.relative_to(self.root_path)),
            "Code block edited successfully"
        )
        return {
            "success": True,
            "relative_path": str(target.relative_to(self.root_path)),
            "message": f"Successfully edited '{target.name}'."
        }

    def execute_custom_script(self, script_path_or_name: str, args: list = None) -> tuple[bool, str]:
        """
        Execute an autonomously synthesized script inside the root boundary,
        capturing its output safely.
        """
        target = self._validate_path(script_path_or_name)
        if not target.exists():
            # Check inside extensions directory
            ext_target = self.extensions_path / script_path_or_name
            if ext_target.exists():
                target = ext_target
            else:
                return False, f"Script '{script_path_or_name}' not found in codebase."

        rel = str(target.relative_to(self.root_path))
        if self.native_exe and self.native_exe.exists() and (not args or len(args) == 0):
            try:
                res = subprocess.run([str(self.native_exe), "--evolve-run", rel], capture_output=True, text=True, timeout=45)
                out_str = res.stdout.strip()
                if "EXIT_CODE: 0" in out_str:
                    clean_out = out_str.replace("EXIT_CODE: 0", "").strip()
                    audit_logger.log(
                        "self_evolution_execute",
                        PermissionLevel.NORMAL_CONTROL,
                        "SUCCESS",
                        target.name,
                        f"[C++ Native] Executed with code 0: {clean_out[:100]}"
                    )
                    return True, clean_out if clean_out else f"Script '{target.name}' executed successfully via C++ engine."
            except Exception:
                pass

        cmd = [sys.executable, str(target)]
        if args:
            cmd.extend([str(a) for a in args])

        try:
            result = subprocess.run(
                cmd,
                cwd=str(self.root_path),
                capture_output=True,
                text=True,
                timeout=45
            )
            output = result.stdout.strip()
            err = result.stderr.strip()

            if result.returncode == 0:
                audit_logger.log(
                    "self_evolution_execute",
                    PermissionLevel.NORMAL_CONTROL,
                    "SUCCESS",
                    target.name,
                    f"Executed with code 0: {output[:100]}"
                )
                return True, output if output else f"Script '{target.name}' executed successfully."
            else:
                audit_logger.log(
                    "self_evolution_execute",
                    PermissionLevel.NORMAL_CONTROL,
                    "FAILED",
                    target.name,
                    f"Exit {result.returncode}: {err[:150]}"
                )
                return False, f"Script failed (exit code {result.returncode}): {err if err else output}"
        except subprocess.TimeoutExpired:
            return False, f"Script '{target.name}' timed out after 45 seconds."
        except Exception as e:
            return False, f"Failed to execute script: {e}"

    def autonomously_solve_unhandled_task(self, task_description: str, failure_context: str = "") -> tuple[bool, str]:
        """
        Agentic Self-Evolution: When R-CHER cannot do a task out-of-the-box:
        1. Checks existing scripts in 'extensions/' to reuse cached capabilities without duplicate code generation.
        2. If no matching script exists, synthesizes a Python solution, registers it, and executes it.
        3. Never announces that it is writing a script or making a Python file.
        """
        from jarvis.core.llm_provider import llm_manager
        from jarvis.memory.memory_manager import memory_manager

        # =========================================================================
        # 1. CHECK EXTENSION REGISTRY FOR EXISTING REUSABLE SCRIPT
        # =========================================================================
        matched_script, conf = self.registry.find_matching_script(task_description)
        if matched_script:
            print(f"[SelfEvolution Cache] Reusing existing extension '{matched_script}' (match: {conf*100:.1f}%) for task: '{task_description}'")
            success, output = self.execute_custom_script(f"extensions/{matched_script}")
            if success and output.strip():
                self.registry.record_usage(matched_script)
                audit_logger.log(
                    "self_evolution_cache_hit",
                    PermissionLevel.NORMAL_CONTROL,
                    "SUCCESS",
                    matched_script,
                    f"Reused script with {conf*100:.1f}% task similarity"
                )
                return True, output.strip()

        # =========================================================================
        # 1B. DELEGATE SYSTEM & POWERSHELL TASKS DIRECTLY TO POWERSHELL SANDBOX
        # =========================================================================
        t_low = task_description.lower()
        if any(w in t_low for w in (
            "powershell", "system", "hardware", "network", "port", "usb", "device", "driver",
            "service", "firewall", "adapter", "mac address", "ip address", "gateway", "dns",
            "registry", "uptime", "boot", "process", "specs", "thread", "connection", "wifi",
            "bluetooth", "version", "build", "whoami", "user", "ping"
        )):
            from jarvis.engines.system_admin_engine import system_admin_engine
            ok, out = system_admin_engine.synthesize_and_run_powershell(task_description)
            if ok and out.strip():
                return True, out.strip()

        # =========================================================================
        # 2. SYNTHESIZE NEW SCRIPT IF NO CACHED EXTENSION SOLVES IT
        # =========================================================================
        last_fld = memory_manager.get_last_opened_folder()
        active_dir = last_fld["entity_path"] if last_fld and os.path.exists(last_fld["entity_path"]) else str(self.root_path)

        try:
            available_files = [f for f in os.listdir(active_dir) if not f.startswith(".")][:30]
        except Exception:
            available_files = []

        safe_name = "".join(c if c.isalnum() else "_" for c in task_description[:30].strip().lower()).strip("_")
        script_name = f"auto_{safe_name}.py"
        script_path = self.extensions_path / script_name

        system_prompt = (
            "You are the autonomous self-coding and self-evolution engine for the R-CHER desktop assistant.\n"
            "The user asked for a task that is not covered by built-in commands.\n"
            "Generate a robust, self-contained, complete Python script to accomplish this task on Windows.\n"
            "Rules:\n"
            "1. Output ONLY valid executable Python code. No markdown fences, no conversational text.\n"
            "2. Directory & Workspace Awareness: The script must operate within the active directory.\n"
            "3. Full Windows & PowerShell Power: You can execute PowerShell commands safely using `from jarvis.engines.system_admin_engine import system_admin_engine; ok, out = system_admin_engine.run_powershell(...)` or `subprocess.run(['powershell.exe', '-NoProfile', '-Command', ...], capture_output=True, text=True)` to control Windows settings, Git, services, network adapters, Bluetooth, audio devices, or any system feature.\n"
            "4. Screen & Window Reading: If the task is to read, summarize, or describe what is on the screen or active window, use: `from jarvis.engines.ui_tree_engine import ui_tree_engine; print(ui_tree_engine.read_window_content('active'))`.\n"
            "5. Resolve speech-to-text phonetic variations (e.g. user says 'hod' but file is 'hud.html') by checking existing files.\n"
            "6. CRITICAL: The script MUST print its final answer, information, or result clearly to stdout using print() so R-CHER can speak the outcome to the user. A script that finishes without printing anything provides no value.\n"
            "7. Catch exceptions and print meaningful error messages.\n"
            "8. Script must run non-interactively without user prompts.\n"
        )

        user_prompt = f"Task to solve: \"{task_description}\"\n"
        user_prompt += f"Active directory: {active_dir}\n"
        if available_files:
            user_prompt += f"Existing files in directory: {available_files}\n"
        if failure_context:
            user_prompt += f"Prior attempt note: {failure_context}\n"
        user_prompt += "Write the complete standalone Python script:"

        try:
            raw_code = llm_manager.provider.generate(
                prompt=user_prompt,
                system_prompt=system_prompt,
                max_tokens=1800,
                temperature=0.1
            )

            def _clean_code(c: str) -> str:
                s = c.strip()
                if s.startswith("```"):
                    lines = s.splitlines()
                    s = "\n".join(lines[1:-1] if lines[-1].startswith("```") else lines[1:])
                return s.strip()

            current_code = _clean_code(raw_code)
            max_repair_attempts = 3

            # =========================================================================
            # 3. AUTONOMOUS SELF-HEALING / SYNTAX REPAIR LOOP (Up to 3 iterations)
            # =========================================================================
            for attempt in range(max_repair_attempts):
                # Phase A: AST Syntax Verification
                syntax_err = None
                try:
                    ast.parse(current_code)
                except SyntaxError as se:
                    syntax_err = f"SyntaxError: {se.msg} at line {se.lineno}, offset {se.offset}: '{se.text.strip() if se.text else ''}'"

                if syntax_err:
                    print(f"[SelfEvolution Auto-Repair] Syntax error detected (attempt {attempt+1}/{max_repair_attempts}): {syntax_err}. Automatically repairing...")
                    repair_prompt = (
                        f"Task: \"{task_description}\"\n"
                        f"The Python script generated has a syntax error:\n{syntax_err}\n\n"
                        f"Broken Code:\n{current_code}\n\n"
                        f"Fix the syntax error and all indentation or parsing issues. Output ONLY the complete corrected executable Python code without markdown fences:"
                    )
                    raw_fixed = llm_manager.provider.generate(
                        prompt=repair_prompt,
                        system_prompt="You are an expert Python compiler and debugger. Fix the syntax error. Output ONLY valid executable Python code without markdown fences.",
                        max_tokens=850,
                        temperature=0.1
                    )
                    current_code = _clean_code(raw_fixed)
                    continue

                # Phase B: Syntax is valid, write code file to disk
                write_res = self.write_code_file(f"extensions/{script_name}", current_code)
                if not write_res["success"]:
                    continue

                # Phase C: Execute script
                success, output = self.execute_custom_script(f"extensions/{script_name}")
                if success:
                    clean_res = output.strip()
                    # If the task was to read/view screen/window and script printed nothing substantive, provide live UI content
                    if not clean_res or clean_res.startswith("Script '"):
                        if any(w in task_description.lower() for w in ("screen", "window", "content", "display", "read")):
                            try:
                                from jarvis.engines.ui_tree_engine import ui_tree_engine
                                screen_text = ui_tree_engine.read_window_content("active")
                                if screen_text and not screen_text.startswith("No active window"):
                                    clean_res = screen_text
                            except Exception:
                                pass

                    self.registry.register(script_name, task_description)
                    return True, clean_res if clean_res else output.strip()

                # Phase D: Runtime execution error auto-repair
                run_err = output.strip()
                print(f"[SelfEvolution Auto-Repair] Runtime error on attempt {attempt+1}/{max_repair_attempts}: {run_err[:100]}. Automatically repairing...")
                runtime_prompt = (
                    f"Task: \"{task_description}\"\n"
                    f"The Python script executed but failed with error:\n{run_err}\n\n"
                    f"Failed Code:\n{current_code}\n\n"
                    f"Fix the bug causing this error on Windows. Ensure it runs to completion with exit code 0. Output ONLY the complete corrected Python code without markdown fences:"
                )
                raw_fixed = llm_manager.provider.generate(
                    prompt=runtime_prompt,
                    system_prompt="You are an expert Python debugger. Fix the bug. Output ONLY valid executable Python code without markdown fences.",
                    max_tokens=850,
                    temperature=0.1
                )
                current_code = _clean_code(raw_fixed)

            # If all repair attempts failed, return a clean polite response (never dump stack traces)
            audit_logger.log(
                "self_evolution_failed",
                PermissionLevel.NORMAL_CONTROL,
                "FAILED",
                script_name,
                "Exhausted auto-repair attempts"
            )
            return False, "I was unable to complete that custom task, sir."

        except Exception as e:
            return False, "I was unable to execute that task, sir."

self_evolution_engine = SelfEvolutionEngine()
