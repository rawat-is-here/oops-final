"""
JARVIS Conversation Session & Context Manager:
Maintains multi-turn conversational context across runs,
persists human-readable and structured logs inside the "Conversations" directory,
and feeds conversational memory into the LLM reasoning core.
"""
import os
import json
import datetime
from pathlib import Path
from jarvis.config.settings import WORKSPACE_DIR

CONVERSATIONS_DIR = WORKSPACE_DIR / "Conversations"

class ConversationManager:
    def __init__(self):
        CONVERSATIONS_DIR.mkdir(parents=True, exist_ok=True)
        self.session_file = CONVERSATIONS_DIR / "conversation_current.json"
        self.history = []
        self._load_session_context()

    def _get_daily_md_path(self) -> Path:
        today_str = datetime.datetime.now().strftime("%Y-%m-%d")
        return CONVERSATIONS_DIR / f"conversation_{today_str}.md"

    def _load_session_context(self):
        """Load recent turns from current session file so JARVIS retains context on startup."""
        if self.session_file.exists():
            try:
                with open(self.session_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        # Keep up to the last 20 turns
                        self.history = data[-20:]
            except Exception as e:
                print(f"[ConversationManager Load Error] {e}")
                self.history = []

    def record_turn(self, role: str, content: str):
        """
        Record a turn (role: 'user' or 'assistant') in:
        1. In-memory history buffer
        2. Persistent session file: Conversations/conversation_current.json
        3. Human-readable Markdown log: Conversations/conversation_YYYY-MM-DD.md
        """
        if not content or not content.strip():
            return

        role_normalized = "assistant" if role.lower() in ("jarvis", "assistant") else "user"
        turn_data = {
            "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "role": role_normalized,
            "content": content.strip()
        }
        self.history.append(turn_data)
        # Keep maximum 20 turns in memory to avoid token overflow
        if len(self.history) > 20:
            self.history = self.history[-20:]

        # 1. Update JSON session file
        try:
            with open(self.session_file, "w", encoding="utf-8") as f:
                json.dump(self.history, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[ConversationManager JSON Save Error] {e}")

        # 2. Append to daily Markdown log
        try:
            md_path = self._get_daily_md_path()
            speaker = "JARVIS" if role_normalized == "assistant" else "User"
            entry = f"### [{turn_data['timestamp']}] {speaker}\n{turn_data['content']}\n\n"
            with open(md_path, "a", encoding="utf-8") as f:
                f.write(entry)
        except Exception as e:
            print(f"[ConversationManager MD Save Error] {e}")

    def get_context_messages(self, max_turns: int = 10) -> list[dict]:
        """
        Returns recent messages formatted for OpenAI/Groq chat completions API:
        [{"role": "user"|"assistant", "content": "..."}]
        """
        recent = self.history[-max_turns:]
        return [{"role": t["role"], "content": t["content"]} for t in recent]

    def clear_session(self):
        """Reset current active memory session."""
        self.history = []
        if self.session_file.exists():
            try:
                os.remove(self.session_file)
            except Exception:
                pass

conversation_manager = ConversationManager()
