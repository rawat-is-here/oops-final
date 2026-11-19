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
        if self.session_file.exists():
            try:
                with open(self.session_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        self.history = data[-20:]
            except Exception as e:
                print(f"[ConversationManager Load Error] {e}")
                self.history = []

    def record_turn(self, role: str, content: str):
        if not content or not content.strip():
            return

        role_normalized = "assistant" if role.lower() in ("jarvis", "assistant") else "user"
        turn_data = {
            "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "role": role_normalized,
            "content": content.strip()
        }
        self.history.append(turn_data)
        if len(self.history) > 20:
            self.history = self.history[-20:]

        try:
            with open(self.session_file, "w", encoding="utf-8") as f:
                json.dump(self.history, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[ConversationManager Session Write Error] {e}")

        try:
            md_path = self._get_daily_md_path()
            file_exists = md_path.exists()
            with open(md_path, "a", encoding="utf-8") as f:
                if not file_exists:
                    f.write(f"# R-CHER Conversation Log — {datetime.datetime.now().strftime('%Y-%m-%d')}\n\n")
                speaker = "R-CHER" if role_normalized == "assistant" else "User"
                f.write(f"**[{turn_data['timestamp']}] {speaker}:**\n{turn_data['content']}\n\n")
        except Exception as e:
            print(f"[ConversationManager Markdown Write Error] {e}")

    def get_context_messages(self, max_turns: int = 8) -> list[dict]:
        messages = []
        for turn in self.history[-max_turns:]:
            messages.append({
                "role": turn["role"],
                "content": turn["content"]
            })
        return messages

conversation_manager = ConversationManager()
