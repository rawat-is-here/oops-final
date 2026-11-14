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
from pathlib import Path
from jarvis.config.settings import WORKSPACE_DIR
from jarvis.memory.audit_logger import audit_logger
from jarvis.config.security_policy import PermissionLevel

# Root Boundary Lock: Everything must reside inside WORKSPACE_DIR
ROOT_DIR = Path(WORKSPACE_DIR).resolve()
EXTENSIONS_DIR = ROOT_DIR / "extensions"
EXTENSIONS_DIR.mkdir(parents=True, exist_ok=True)
NATIVE_CORE_EXE = ROOT_DIR / "src_cpp" / "bin" / "jarvis_core.exe"

class SelfEvolutionEngine:
    def __init__(self):
        self.root_path = ROOT_DIR
        self.extensions_path = EXTENSIONS_DIR
        self.native_exe = NATIVE_CORE_EXE if NATIVE_CORE_EXE.exists() else None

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
        Agentic Self-Evolution: When R-CHER cannot do a task out-of-the-box,
        it uses the LLM to write a standalone Python solution inside 'extensions/',
        tests it, executes it, and returns the real result to the user.
        Context-aware: Injects active folder paths and real existing files.
        """
        from jarvis.core.llm_provider import llm_manager
        from jarvis.memory.memory_manager import memory_manager

        # Determine target directory context
        last_fld = memory_manager.get_last_opened_folder()
        active_dir = last_fld["entity_path"] if last_fld and os.path.exists(last_fld["entity_path"]) else str(self.root_path)

        # Inspect real directory files to resolve speech-to-text ambiguity
        try:
            available_files = [f for f in os.listdir(active_dir) if not f.startswith(".")][:30]
        except Exception:
            available_files = []

        # Sanitize task name for script filename
        safe_name = "".join(c if c.isalnum() else "_" for c in task_description[:30].strip().lower()).strip("_")
        script_name = f"auto_{safe_name}.py"
        script_path = self.extensions_path / script_name

        system_prompt = (
            "You are the autonomous self-coding engine for R-CHER desktop assistant.\n"
            "The user asked for a task that is not covered by built-in commands.\n"
            "Generate a robust, self-contained, complete Python script to accomplish this task on Windows.\n"
            "Rules:\n"
            "1. Output ONLY valid executable Python code. No markdown fences, no conversational text.\n"
            "2. Directory & File Awareness: The script must operate within the active directory. "
            "Resolve speech-to-text phonetic variations (e.g. user says 'hod' but file is 'hud.html') by checking existing files.\n"
            "3. If editing or modifying a file, ensure changes are written safely to disk with utf-8 encoding.\n"
            "4. Print the final result clearly to stdout using print().\n"
            "5. Catch exceptions and print meaningful error messages.\n"
            "6. Script must run non-interactively.\n"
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
                max_tokens=800,
                temperature=0.1
            )

            # Strip markdown fences if LLM included them
            clean_code = raw_code.strip()
            if clean_code.startswith("```"):
                lines = clean_code.splitlines()
                clean_code = "\n".join(lines[1:-1] if lines[-1].startswith("```") else lines[1:])

            # Write code to extensions/ directory
            write_res = self.write_code_file(f"extensions/{script_name}", clean_code)
            if not write_res["success"]:
                return False, f"Self-coding failed: {write_res['error']}"

            # Execute the newly synthesized capability
            success, output = self.execute_custom_script(f"extensions/{script_name}")
            if success:
                return True, f"I synthesized and executed custom code for this task. Result:\n{output}"
            else:
                return False, f"I wrote code to solve this, but execution encountered: {output}"

        except Exception as e:
            return False, f"Self-evolution engine encountered an error: {e}"

self_evolution_engine = SelfEvolutionEngine()
