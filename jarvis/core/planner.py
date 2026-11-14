"""
JARVIS / R-CHER Cognitive Task Planner.
Powered entirely by LLM dynamic reasoning and agentic decomposition.
Zero hardcoded regex tollbooths.
"""
from jarvis.core.llm_provider import llm_manager

class Planner:
    def decompose(self, instruction: str) -> list[dict]:
        """
        Decomposes natural language instruction into an executable plan of action dictionaries.
        The LLM is the SOLE COGNITIVE LAYER: It reasons over instructions dynamically,
        understands multi-turn conversation context, and maps intents to tool actions or self-evolution.
        """
        text = instruction.strip()
        if not text:
            return []

        # =============================================================
        # PRIMARY COGNITIVE REASONING LAYER: LLM ALWAYS DECIDES
        # =============================================================
        try:
            llm_plan = llm_manager.decompose_instruction(text)
            if isinstance(llm_plan, list):
                return llm_plan
        except Exception as e:
            print(f"[Planner Cognitive Engine Offline: {e}]")

        # =============================================================
        # MINIMAL OFFLINE EMERGENCY FALLBACK (Only if LLM is unreachable)
        # =============================================================
        return self._minimal_offline_fallback(text)

    def _minimal_offline_fallback(self, instruction: str) -> list[dict]:
        """
        Barebones emergency offline fallback when no internet/model is reachable.
        Only covers basic system actions (volume, mute, emergency app launch).
        """
        text = instruction.lower().strip()
        plan = []

        if "mute" in text and "unmute" not in text:
            return [{"action": "audio_mute", "label": "Mute audio (offline)"}]
        if "unmute" in text:
            return [{"action": "audio_unmute", "label": "Unmute audio (offline)"}]
        if "volume up" in text:
            return [{"action": "audio_set_volume", "target": 70, "label": "Set volume to 70% (offline)"}]
        if "volume down" in text:
            return [{"action": "audio_set_volume", "target": 30, "label": "Set volume to 30% (offline)"}]
        if text.startswith("play ") or text.startswith("listen to "):
            target = text.replace("play ", "").replace("listen to ", "").strip()
            return [{"action": "play_media", "target": target, "platform": "auto", "label": f"Play '{target}' (offline)"}]
        if any(w in text for w in ("pause music", "pause song")):
            return [{"action": "media_control", "command": "pause", "label": "Pause media (offline)"}]
        if any(w in text for w in ("resume music", "resume song")):
            return [{"action": "media_control", "command": "resume", "label": "Resume media (offline)"}]

        # If offline and unable to plan, hand over to self-solve / local execution
        return plan

planner = Planner()
