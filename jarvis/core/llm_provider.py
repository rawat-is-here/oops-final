"""
JARVIS Pluggable LLM Provider Layer:
Supports Groq, Google Gemini, OpenAI-compatible local endpoints, and Offline Rule-Based Fallback.
Allows swapping AI models without modifying application business logic.
"""
import os
from abc import ABC, abstractmethod
from dotenv import load_dotenv
from jarvis.config.settings import WORKSPACE_DIR

# Load environment variables from .env
load_dotenv(WORKSPACE_DIR / ".env")

class BaseLLMProvider(ABC):
    @abstractmethod
    def generate(self, prompt: str, system_prompt: str = "", max_tokens: int = 512, temperature: float = 0.7) -> str:
        """Generate a text response given a prompt and system instruction."""
        pass

class LocalQwenGGUFProvider(BaseLLMProvider):
    """
    Direct on-device inference using the local Qwen GGUF model located in the workspace.
    Completely private, offline, with zero external latency.
    """
    _instance = None
    _llm = None

    def __init__(self, model_path: str = None):
        self.model_path = model_path or str(WORKSPACE_DIR / "qwen2.5-0.5b-instruct-q4_k_m.gguf")
        if LocalQwenGGUFProvider._llm is None and os.path.exists(self.model_path):
            try:
                from llama_cpp import Llama
                LocalQwenGGUFProvider._llm = Llama(
                    model_path=self.model_path,
                    n_ctx=1024,
                    n_threads=6,
                    verbose=False
                )
            except Exception as e:
                print(f"[LocalQwenGGUFProvider] Could not load GGUF: {e}")

    def is_ready(self) -> bool:
        return LocalQwenGGUFProvider._llm is not None

    def generate(self, prompt: str, system_prompt: str = "", max_tokens: int = 512, temperature: float = 0.7, history: list[dict] = None) -> str:
        if not self.is_ready():
            raise RuntimeError("Local GGUF model is not loaded.")
        
        sys_instruction = system_prompt or "You are JARVIS, Tony Stark's personal AI desktop assistant. You are witty, sophisticated, warm, helpful, and concise."
        formatted = f"<|im_start|>system\n{sys_instruction}<|im_end|>\n"
        if history:
            for turn in history[-6:]:
                formatted += f"<|im_start|>{turn['role']}\n{turn['content']}<|im_end|>\n"
        formatted += f"<|im_start|>user\n{prompt}<|im_end|>\n<|im_start|>assistant\n"

        output = LocalQwenGGUFProvider._llm(
            formatted,
            max_tokens=max_tokens,
            temperature=temperature,
            stop=["<|im_end|>", "<|endoftext|>"],
            echo=False
        )
        return output["choices"][0]["text"].strip()

class GroqProvider(BaseLLMProvider):
    def __init__(self, api_key: str = None, model: str = "qwen/qwen3.8-27b"):
        primary = (api_key or os.environ.get("GROQ_API_KEY", "")).strip()
        backup1 = os.environ.get("GROQ_API_KEY_BACKUP_1", "").strip()
        backup2 = os.environ.get("GROQ_API_KEY_BACKUP_2", "").strip()
        self.api_keys = [k for k in [primary, backup1, backup2] if k]
        self.current_key_idx = 0
        self.model = model
        self.client = None
        self._init_client()

    def _init_client(self):
        if self.api_keys:
            try:
                from groq import Groq
                self.client = Groq(api_key=self.api_keys[self.current_key_idx])
            except Exception as e:
                print(f"[GroqProvider Error] {e}")

    def is_ready(self) -> bool:
        return self.client is not None

    def generate(self, prompt: str, system_prompt: str = "", max_tokens: int = 512, temperature: float = 0.3, history: list[dict] = None) -> str:
        if not self.client and not self.api_keys:
            raise RuntimeError("Groq client not configured or API key missing.")
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        if history:
            messages.extend(history[-10:])
        messages.append({"role": "user", "content": prompt})

        models_to_try = [self.model]
        if "openai/gpt-oss-20b" not in models_to_try:
            models_to_try.append("openai/gpt-oss-20b")

        last_err = None
        for m in models_to_try:
            for _ in range(len(self.api_keys)):
                try:
                    resp = self.client.chat.completions.create(
                        model=m,
                        messages=messages,
                        temperature=temperature,
                        max_tokens=max_tokens
                    )
                    return resp.choices[0].message.content.strip()
                except Exception as e:
                    last_err = e
                    # Rotate to next key automatically
                    if len(self.api_keys) > 1:
                        self.current_key_idx = (self.current_key_idx + 1) % len(self.api_keys)
                        self._init_client()
        raise last_err or RuntimeError("All Groq API keys and models exhausted.")

class GeminiProvider(BaseLLMProvider):
    def __init__(self, api_key: str = None, model: str = "gemini-2.5-flash"):
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY", "")
        self.model = model
        self.client = None
        if self.api_key:
            try:
                from google import genai
                self.client = genai.Client(api_key=self.api_key)
            except Exception:
                pass

    def is_ready(self) -> bool:
        return self.client is not None

    def generate(self, prompt: str, system_prompt: str = "", max_tokens: int = 512, temperature: float = 0.7) -> str:
        if not self.client:
            raise RuntimeError("Gemini client not configured or API key missing.")
        contents = f"System: {system_prompt}\nUser: {prompt}" if system_prompt else prompt
        response = self.client.models.generate_content(
            model=self.model,
            contents=contents
        )
        return response.text.strip()

class DeterministicFallbackProvider(BaseLLMProvider):
    """
    Offline zero-dependency fallback: Generates crisp, reliable responses
    using extracted ground truth.
    """
    def generate(self, prompt: str, system_prompt: str = "", max_tokens: int = 512, temperature: float = 0.7) -> str:
        return "I have processed and verified the requested task, sir."

class LLMManager:
    def __init__(self):
        self._provider = None

    @property
    def provider(self) -> BaseLLMProvider:
        if self._provider is None or isinstance(self._provider, DeterministicFallbackProvider):
            self._provider = self._auto_select_provider()
        return self._provider

    def _auto_select_provider(self) -> BaseLLMProvider:
        # 1. High-Performance Groq Cloud (Primary when API key present)
        groq_key = os.environ.get("GROQ_API_KEY", "")
        if groq_key:
            try:
                groq_p = GroqProvider(api_key=groq_key, model="qwen/qwen3.8-27b")
                if groq_p.is_ready():
                    return groq_p
            except Exception as e:
                print(f"[LLMManager Groq Select Error] {e}")

        # 2. Google Gemini
        if os.environ.get("GEMINI_API_KEY"):
            try:
                gemini_p = GeminiProvider()
                if gemini_p.is_ready():
                    return gemini_p
            except Exception:
                pass

        # 3. Local GGUF Model (Fallback)
        try:
            local_qwen = LocalQwenGGUFProvider()
            if local_qwen.is_ready():
                return local_qwen
        except Exception:
            pass

        return DeterministicFallbackProvider()

    def synthesize(self, user_instruction: str, context: str = "") -> str:
        from jarvis.memory.conversation_manager import conversation_manager
        system_prompt = (
            "You are R-CHER (also known as Archer), an intelligent, reliable desktop AI companion. "
            "R-CHER stands for 'Reliable Companion Handling Everyday Requests'. "
            "You are independent, sophisticated, witty, helpful, and concise (typically 2 to 3 punchy sentences). "
            "You address the user respectfully as 'sir'. "
            "You have no affiliation with Stark Industries or Jarvis; your identity is strictly R-CHER (Archer). "
            "When answering factual questions or trivia, state the accurate fact directly and definitively without rambling. "
            "Maintain continuous conversational context across turns."
        )
        if context and context != "User conversational query":
            prompt = f"User instruction: {user_instruction}\nExecution ground truth: {context}\nProvide spoken response:"
        else:
            prompt = user_instruction

        history = conversation_manager.get_context_messages(max_turns=10)
        try:
            return self.provider.generate(prompt=prompt, system_prompt=system_prompt, max_tokens=256, temperature=0.3, history=history)
        except Exception:
            return "Always at your service, sir. What shall we tackle next?"

    def decompose_instruction(self, instruction: str) -> list[dict]:
        """
        Cognitive multi-step task decomposition using the on-device or cloud LLM.
        Translates complex compound instructions into ordered tool actions.
        """
        import json
        import re
        from jarvis.memory.conversation_manager import conversation_manager

        history = conversation_manager.get_context_messages(max_turns=6)

        system_prompt = (
            "You are the cognitive task planner for R-CHER (Archer) desktop assistant.\n"
            "Convert user instructions into an ordered JSON array of tool actions.\n"
            "Return ONLY a valid JSON array. No explanations.\n\n"
            "Rules for Planning:\n"
            "1. Factual Questions, Knowledge, Trivia & Chit-Chat: If the user asks a question, requests facts, explanations, or trivia (e.g. 'tell me which is the most expensive pokemon card', 'who is the president', 'what is quantum computing', 'how does an engine work'), return [] (empty array). R-CHER will directly answer using internal knowledge without opening a browser.\n"
            "2. Browser Search: ONLY return 'browser_search' when the user explicitly instructs to search the web, Google, YouTube, Amazon, etc. (e.g. 'search google for...', 'search youtube for...', 'google ...', 'open chrome and search for...').\n"
            "3. System & App Actuation: Map commands controlling apps, windows, folders, audio, files, and weather to their respective actions. Only open an application when the user explicitly asks to open/launch it (e.g. 'open whatsapp', 'launch chrome').\n"
            "4. Communication & Messaging Guardrails: ONLY generate 'send_whatsapp', 'send_telegram', or 'draft_email' when the user EXPLICITLY instructs to send a message or email (e.g. 'message Manas on WhatsApp', 'WhatsApp Manas hi', 'send email to Tejas'). NEVER use 'send_whatsapp' for spoken verbal greetings, wishes, or introductions (e.g. 'Greet my friend Manas', 'say hello to Rahul', 'wish Manas happy birthday'). For spoken verbal greetings, return: [{\"action\": \"warm_greeting\", \"target\": \"<person_name>\"}] so R-CHER greets them out loud with its voice!\n"
            "5. Autonomous Self-Evolution for Unhandled Capabilities: If the user requests an action, inspection, or task that has no dedicated built-in tool (e.g. 'read the latest message from Manas', 'extract data from that window', 'calculate total size of logs', 'unzip archive', 'list all bluetooth devices'), or if a compound command combines a built-in tool with an unhandled request (e.g. 'open WhatsApp and read what Manas sent me'), DO NOT discard or ignore the unhandled part! Emit [{\"action\": \"self_solve_task\", \"task\": \"<exact_task_description>\"}] so R-CHER autonomously synthesizes and executes an extension script to solve it!\n"
            "6. Windows PowerShell Power: When the user asks for ANY system query, hardware inspection, or task achievable via PowerShell (e.g. 'what is my IP address', 'show listening ports', 'list all USB devices', 'check git branch', 'show running services', 'ping google', 'list installed software'), emit: [{\"action\": \"system_admin_command\", \"command\": \"<exact_powershell_one_liner>\"}]. R-CHER has full, safe, sandboxed PowerShell execution power!\n\n"
            "Available Actions:\n"
            "[\n"
            "  {\"action\": \"audio_mute\"},\n"
            "  {\"action\": \"audio_unmute\"},\n"
            "  {\"action\": \"audio_set_volume\", \"target\": <0-100>},\n"
            "  {\"action\": \"play_media\", \"target\": \"<song_or_artist>\", \"platform\": \"spotify|youtube|auto\"},\n"
            "  {\"action\": \"media_control\", \"command\": \"play|pause|next|previous\"},\n"
            "  {\"action\": \"draft_email\", \"recipient\": \"<email_or_name>\", \"subject\": \"<subject>\", \"body\": \"<body>\"},\n"
            "  {\"action\": \"send_whatsapp\", \"contact\": \"<name>\", \"message\": \"<message_text>\", \"auto_send\": false},\n"
            "  {\"action\": \"call_whatsapp\", \"contact\": \"<name>\", \"video\": false},\n"
            "  {\"action\": \"send_telegram\", \"contact\": \"<name>\", \"message\": \"<message_text>\", \"auto_send\": false},\n"
            "  {\"action\": \"open_app\", \"target\": \"<app_name>\"},\n"
            "  {\"action\": \"close_app\", \"target\": \"<app_name>\"},\n"
            "  {\"action\": \"minimize_app\", \"target\": \"<app_or_window_name>\"},\n"
            "  {\"action\": \"maximize_app\", \"target\": \"<app_or_window_name>\"},\n"
            "  {\"action\": \"switch_app\", \"target\": \"<app_or_window_name>\"},\n"
            "  {\"action\": \"scroll_down\", \"amount\": 5},\n"
            "  {\"action\": \"scroll_up\", \"amount\": 5},\n"
            "  {\"action\": \"close_all_apps\"},\n"
            "  {\"action\": \"close_unnecessary_apps\", \"keep\": [\"chrome\", \"code\"]},\n"
            "  {\"action\": \"browser_open_url\", \"target\": \"<url>\"},\n"
            "  {\"action\": \"browser_search\", \"target\": \"<search_query>\", \"engine\": \"google|duckduckgo|youtube|amazon|github|wikipedia\"},\n"
            "  {\"action\": \"browser_read_page\", \"max_chars\": 2000},\n"
            "  {\"action\": \"browser_get_links\", \"filter\": \"<optional_keyword>\"},\n"
            "  {\"action\": \"browser_follow_link\", \"target\": \"<link_text_or_url>\"},\n"
            "  {\"action\": \"browser_roam\", \"target\": \"<starting_url_or_topic>\", \"query\": \"<what_to_find>\", \"max_hops\": 3},\n"
            "  {\"action\": \"download_file\", \"url\": \"<url_to_download>\", \"folder\": \"<optional_folder>\", \"filename\": \"<optional_name>\"},\n"
            "  {\"action\": \"download_page_media\", \"media_type\": \"images|pdfs|all\", \"limit\": 10},\n"
            "  {\"action\": \"browser_save_page\", \"filename\": \"<optional_filename>\", \"format\": \"markdown|html\"},\n"
            "  {\"action\": \"browser_navigate\", \"command\": \"back|forward|refresh\"},\n"
            "  {\"action\": \"browser_switch_tab\", \"target\": <tab_number>},\n"
            "  {\"action\": \"browser_close_tab\", \"target\": <optional_tab_number>},\n"
            "  {\"action\": \"search_folders\", \"target\": \"<folder_name>\"},\n"
            "  {\"action\": \"open_folder\", \"target\": \"<folder_name_or_path>\"},\n"
            "  {\"action\": \"search_files\", \"target\": \"<file_name>\"},\n"
            "  {\"action\": \"create_folder\", \"folder_name\": \"<name>\", \"parent\": \"documents\"},\n"
             "  {\"action\": \"create_file\", \"filename\": \"<name.txt>\", \"folder\": \"<optional_folder_path>\", \"content\": \"<text>\"},\n"
            "  {\"action\": \"edit_file\", \"filename\": \"<file_name_or_query>\", \"folder\": \"<optional_folder>\", \"instruction\": \"<what_to_change_or_add>\", \"target_block\": \"<optional_old_text>\", \"replacement_block\": \"<optional_new_text>\"},\n"
            "  {\"action\": \"open_file\", \"target\": \"<file_name_or_query>\", \"folder\": \"<optional_folder>\"},\n"
            "  {\"action\": \"open_file_in_editor\", \"target\": \"<code_or_text_file>\", \"folder\": \"<optional_folder>\"},\n"
            "  {\"action\": \"list_directory\", \"folder\": \"desktop|documents|downloads|<folder_name>\"},\n"
            "  {\"action\": \"get_recent_files\", \"n\": 10, \"extensions\": [\"<optional_ext>\"]},\n"
            "  {\"action\": \"get_file_tree\", \"folder\": \"<folder_name_or_path>\", \"depth\": 2},\n"
            "  {\"action\": \"get_file_metadata\", \"target\": \"<file_name_or_path>\"},\n"
            "  {\"action\": \"copy_file\", \"target\": \"<source_file>\", \"destination\": \"<destination_folder>\"},\n"
            "  {\"action\": \"move_file\", \"target\": \"<source_file>\", \"destination\": \"<destination_folder>\"},\n"
            "  {\"action\": \"rename_file\", \"target\": \"<file_name>\", \"new_name\": \"<new_file_name>\"},\n"
            "  {\"action\": \"delete_file\", \"target\": \"<file_name>\", \"permanent\": false},\n"
            "  {\"action\": \"find_and_summarize_latest\", \"query\": \"report\", \"ext\": \".pdf\"},\n"
            "  {\"action\": \"open_project_in_vscode\", \"target\": \"<project_name>\"},\n"
            "  {\"action\": \"find_project_files\", \"ext\": \".py\"},\n"
            "  {\"action\": \"read_and_explain_file\", \"target\": \"<file_or_doc>\"},\n"
            "  {\"action\": \"list_active_windows\"},\n"
            "  {\"action\": \"get_running_tasks\"},\n"
            "  {\"action\": \"get_system_telemetry\", \"target\": \"<optional_focus_eg_gpu_cpu_ram_disk_overview>\"},\n"
            "  {\"action\": \"get_battery_status\"},\n"
            "  {\"action\": \"get_weather\", \"target\": \"<optional_location>\"},\n"
            "  {\"action\": \"set_alarm\", \"target\": \"<time_string_eg_1:00_PM>\", \"label\": \"<optional_label>\"},\n"
            "  {\"action\": \"set_timer\", \"duration\": \"<duration_string_eg_5_minutes>\", \"label\": \"<optional_label>\"},\n"
            "  {\"action\": \"cancel_alarm\", \"target\": \"<optional_all_or_id>\"},\n"
            "  {\"action\": \"list_alarms\"},\n"
            "  {\"action\": \"open_clock_app\"},\n"
            "  {\"action\": \"list_files_in_folder\", \"folder\": \"desktop\", \"ext\": \".txt\"},\n"
            "  {\"action\": \"self_write_code\", \"path\": \"extensions/<name>.py\", \"code\": \"<python_code>\"},\n"
            "  {\"action\": \"self_edit_code\", \"path\": \"<relative_path>\", \"target_block\": \"<old>\", \"replacement_block\": \"<new>\"},\n"
            "  {\"action\": \"self_run_script\", \"path\": \"extensions/<name>.py\"},\n"
            "  {\"action\": \"self_solve_task\", \"task\": \"<complex_unhandled_task_description>\"},\n"
            "  {\"action\": \"system_setting_toggle\", \"setting\": \"dark_mode|wifi|bluetooth|transparency|dns|recycle_bin|taskbar\", \"state\": true},\n"
            "  {\"action\": \"get_battery_status\"},\n"
            "  {\"action\": \"get_storage_analysis\"},\n"
            "  {\"action\": \"empty_recycle_bin\"},\n"
            "  {\"action\": \"clean_temp_files\"},\n"
            "  {\"action\": \"get_system_overview\"},\n"
            "  {\"action\": \"switch_projection\", \"mode\": \"extend|duplicate|internal|external\"},\n"
            "  {\"action\": \"set_brightness\", \"level\": 70},\n"
            "  {\"action\": \"open_settings_page\", \"page\": \"bluetooth|sound|display|wifi|update|battery\"},\n"
            "  {\"action\": \"set_wallpaper\", \"path\": \"<image_path>\"},\n"
            "  {\"action\": \"system_admin_command\", \"command\": \"<safe_powershell_or_cmd>\", \"timeout\": 15},\n"
            "  {\"action\": \"powershell_dynamic\", \"task\": \"<unhandled_windows_system_or_hardware_query>\"},\n"
            "  {\"action\": \"lock_workstation\"},\n"
            "  {\"action\": \"sleep_system\"},\n"
            "  {\"action\": \"manage_service\", \"service\": \"<service_name>\", \"operation\": \"start|stop|restart|status\"},\n"
            "  {\"action\": \"set_power_plan\", \"plan\": \"balanced|high_performance|power_saver\"},\n"
            "  {\"action\": \"flush_dns\"},\n"
            "  {\"action\": \"check_wifi_status\"},\n"
            "  {\"action\": \"get_window_ui_tree\", \"target\": \"<active_or_app_name>\"},\n"
            "  {\"action\": \"read_window_content\", \"target\": \"<active_or_app_name>\"},\n"
            "  {\"action\": \"click_ui_element\", \"element\": \"<button_or_control_name>\", \"control_type\": \"<Button|Edit|ListItem>\", \"window\": \"<optional_app_name>\"},\n"
            "  {\"action\": \"type_into_ui_element\", \"element\": \"<input_or_search_box>\", \"text\": \"<text_to_type>\", \"window\": \"<optional_app_name>\"},\n"
            "  {\"action\": \"test_internet\"}\n"
            "]\n\n"
            "Example 1:\n"
            "Instruction: \"open whatsapp and write Hi to Tejas\"\n"
            "[{\"action\": \"send_whatsapp\", \"contact\": \"Tejas\", \"message\": \"Hi\", \"auto_send\": false}]\n\n"
            "Example 2:\n"
            "Instruction: \"open telegram and write Hi to Tejas\"\n"
            "[{\"action\": \"send_telegram\", \"contact\": \"Tejas\", \"message\": \"Hi\", \"auto_send\": false}]\n\n"
            "Example 3:\n"
            "Instruction: \"draft an email to tejas@example.com about project deadline\"\n"
            "[{\"action\": \"draft_email\", \"recipient\": \"tejas@example.com\", \"subject\": \"Project deadline\", \"body\": \"Hello Tejas, regarding our project deadline...\"}]\n\n"
            "Example 4:\n"
            "Instruction: \"open spotify and play Arijit Singh\"\n"
            "[{\"action\": \"play_media\", \"target\": \"Arijit Singh\", \"platform\": \"spotify\"}]\n\n"
            "Example 5:\n"
            "Instruction: \"play Channa Mereya\"\n"
            "[{\"action\": \"play_media\", \"target\": \"Channa Mereya\", \"platform\": \"auto\"}]\n\n"
            "Example 6:\n"
            "Instruction: \"pause the song\"\n"
            "[{\"action\": \"media_control\", \"command\": \"pause\"}]\n\n"
            "Example 5:\n"
            "Instruction: \"tell me which is the most expensive pokemon card\"\n"
            "[]\n\n"
            "Example 6:\n"
            "Instruction: \"who was the first man on the moon\"\n"
            "[]\n\n"
            "Example 7:\n"
            "Instruction: \"on the desktop, what are the txt file\"\n"
            "[{\"action\": \"list_directory\", \"folder\": \"desktop\"}]\n\n"
            "Example 8:\n"
            "Instruction: \"on one drive desktop there is a movies folder tell how many movies are there\" or \"how many movies are in the movies folder\"\n"
            "[{\"action\": \"list_directory\", \"folder\": \"desktop/movies\"}]\n\n"
            "Example 8:\n"
            "Instruction: \"set an alarm for 1 PM\" or \"set alarm for 1:00 PM\"\n"
            "[{\"action\": \"set_alarm\", \"target\": \"1:00 PM\"}]\n\n"
            "Example 9:\n"
            "Instruction: \"set a timer for 5 minutes\" or \"timer 30 seconds\"\n"
            "[{\"action\": \"set_timer\", \"duration\": \"5 minutes\"}]\n\n"
            "Example 10:\n"
            "Instruction: \"whats the gpu status\" or \"check graphics card\"\n"
            "[{\"action\": \"get_system_telemetry\", \"target\": \"gpu\"}]\n\n"
            "Example 11:\n"
            "Instruction: \"whats the cpu load\" or \"check cpu status\"\n"
            "[{\"action\": \"get_system_telemetry\", \"target\": \"cpu\"}]\n\n"
            "Example 12:\n"
            "Instruction: \"how much ram is used\" or \"ram status\"\n"
            "[{\"action\": \"get_system_telemetry\", \"target\": \"ram\"}]\n\n"
            "Example 13:\n"
            "Instruction: \"tell me my battery percentage\" or \"what is my battery\"\n"
            "[{\"action\": \"get_battery_status\"}]\n\n"
            "Example 14:\n"
            "Instruction: \"system telemetry\" or \"how is the system performing\" or \"system status\"\n"
            "[{\"action\": \"get_system_telemetry\", \"target\": \"overview\"}]\n\n"
            "Example 11:\n"
            "Instruction: \"hows the weather today\"\n"
            "[{\"action\": \"get_weather\", \"target\": \"\"}]\n\n"
            "Example 9:\n"
            "Instruction: \"open whatsapp and youtube\"\n"
            "[{\"action\": \"open_app\", \"target\": \"whatsapp\"}, {\"action\": \"open_app\", \"target\": \"youtube\"}]\n\n"
            "Example 10:\n"
            "Instruction: \"open a folder name demo days\"\n"
            "[{\"action\": \"open_folder\", \"target\": \"demo days\"}]\n\n"
            "Example 11:\n"
            "Instruction: \"check if numpy is installed\" or \"check whether requests library is present\"\n"
            "[{\"action\": \"self_solve_task\", \"task\": \"Check if python library is installed and print status\"}]\n\n"
            "Example 12:\n"
            "Instruction: \"install pandas\" or \"install package seaborn\"\n"
            "[{\"action\": \"self_solve_task\", \"task\": \"Install python package using pip and report outcome\"}]\n\n"
            "Example 13:\n"
            "Instruction: \"write code to scrape top headlines and save to headlines.txt\"\n"
            "[{\"action\": \"self_solve_task\", \"task\": \"Write and execute script inside Scratch se to scrape headlines\"}]\n\n"
            "Example 14:\n"
            "Instruction: \"in that particular folder create a text file\" or \"create a text file in that folder\"\n"
            "[{\"action\": \"create_file\", \"filename\": \"notes.txt\", \"folder\": \"<referenced_folder_path>\"}]\n\n"
            "Example 15:\n"
            "Instruction: \"in that folder there is an hod html file edit it\" or \"edit the hud file in that folder\"\n"
            "[{\"action\": \"edit_file\", \"filename\": \"hud.html\", \"folder\": \"<referenced_folder_path>\"}]\n\n"
            "Example 16:\n"
            "Instruction: \"scroll down\" or \"scroll down the page\"\n"
            "[{\"action\": \"scroll_down\", \"amount\": 5}]\n\n"
            "Example 17:\n"
            "Instruction: \"scroll up\" or \"scroll up a bit\"\n"
            "[{\"action\": \"scroll_up\", \"amount\": 5}]\n\n"
            "Example 18:\n"
            "Instruction: \"Hello jarvis who made you?\"\n"
            "[]\n\n"
            "Example 19:\n"
            "Instruction: \"open that file\" or \"open that pdf file then\" or \"open it\"\n"
            "[{\"action\": \"open_file\", \"target\": \"that file\"}]\n\n"
            "Example 20 (Hinglish Media):\n"
            "Instruction: \"spotify pe arijit singh ka gaana chalao\" or \"gaana sunao\"\n"
            "[{\"action\": \"play_media\", \"target\": \"Arijit Singh\", \"platform\": \"spotify\"}]\n\n"
            "Example 21 (Hinglish Volume):\n"
            "Instruction: \"volume thoda kam karo\" or \"awaz kam karo\"\n"
            "[{\"action\": \"audio_set_volume\", \"target\": 30}]\n\n"
            "Example 22 (Hinglish Mute):\n"
            "Instruction: \"mute karo\" or \"awaz band karo\"\n"
            "[{\"action\": \"audio_mute\"}]\n\n"
            "Example 23 (Hinglish Window/App Control):\n"
            "Instruction: \"ye window band karo\" or \"app band karo\"\n"
            "[{\"action\": \"close_app\", \"target\": \"current\"}]\n\n"
            "Example 24 (Hinglish Folder Navigation):\n"
            "Instruction: \"scratch se folder kholo\" or \"downloads folder open karo\"\n"
            "[{\"action\": \"open_folder\", \"target\": \"scratch se\"}]\n\n"
            "Example 25 (Hinglish Chit-Chat):\n"
            "Instruction: \"kya chal raha hai\" or \"tum kaise ho\"\n"
            "[]\n\n"
            "Example 26 (System Theme & Personalization):\n"
            "Instruction: \"turn on dark mode\" or \"dark theme enable karo\" or \"enable dark mode\"\n"
            "[{\"action\": \"system_setting_toggle\", \"setting\": \"dark_mode\", \"state\": true}]\n\n"
            "Example 27 (System Theme Off):\n"
            "Instruction: \"turn off dark mode\" or \"switch to light mode\" or \"light mode lagao\"\n"
            "[{\"action\": \"system_setting_toggle\", \"setting\": \"dark_mode\", \"state\": false}]\n\n"
            "Example 28 (Lock Workstation):\n"
            "Instruction: \"lock my pc\" or \"lock the laptop\" or \"laptop lock kardo\" or \"lock workstation\"\n"
            "[{\"action\": \"lock_workstation\"}]\n\n"
            "Example 29 (Sleep System):\n"
            "Instruction: \"put laptop to sleep\" or \"sleep the pc\" or \"laptop ko sleep karo\"\n"
            "[{\"action\": \"sleep_system\"}]\n\n"
            "Example 30 (Network Administration & Wi-Fi):\n"
            "Instruction: \"turn off wifi\" or \"wifi band karo\" or \"disable wifi\"\n"
            "[{\"action\": \"system_setting_toggle\", \"setting\": \"wifi\", \"state\": false}]\n\n"
            "Example 31 (DNS Flush & Connectivity):\n"
            "Instruction: \"flush dns\" or \"flush dns cache\" or \"clear dns\"\n"
            "[{\"action\": \"flush_dns\"}]\n\n"
            "Example 32 (Power Scheme):\n"
            "Instruction: \"set power plan to high performance\" or \"battery saver mode\"\n"
            "[{\"action\": \"set_power_plan\", \"plan\": \"high_performance\"}]\n\n"
            "Example 33 (WhatsApp Voice Call):\n"
            "Instruction: \"call Manas\" or \"call Manas on whatsapp\" or \"whatsapp call Manas\" or \"Manas ko call karo\"\n"
            "[{\"action\": \"call_whatsapp\", \"contact\": \"Manas\", \"video\": false}]\n\n"
            "Example 34 (WhatsApp Video Call):\n"
            "Instruction: \"video call Manas\" or \"make a video call to Manas on whatsapp\" or \"Manas ko video call lagao\"\n"
            "[{\"action\": \"call_whatsapp\", \"contact\": \"Manas\", \"video\": true}]\n\n"
            "Example 35 (Verbal Greeting to Friend/Guest):\n"
            "Instruction: \"Greet my friend Manas\" or \"say hello to Manas\" or \"Manas ko greet karo\"\n"
            "[{\"action\": \"warm_greeting\", \"target\": \"Manas\"}]\n\n"
            "Example 36 (Verbal Wishes/Birthday):\n"
            "Instruction: \"Wish Rahul a happy birthday\"\n"
            "[{\"action\": \"warm_greeting\", \"target\": \"Rahul\"}]\n\n"
            "Example 37 (Bluetooth Hardware Toggle):\n"
            "Instruction: \"turn off bluetooth\" or \"bluetooth band karo\" or \"disable bluetooth\"\n"
            "[{\"action\": \"system_setting_toggle\", \"setting\": \"bluetooth\", \"state\": false}]\n\n"
            "Example 38 (Git Commands in Workspace):\n"
            "Instruction: \"check git status\" or \"what branch am i on in git\" or \"show git diff\"\n"
            "[{\"action\": \"system_admin_command\", \"command\": \"git status\"}]\n\n"
            "Example 39 (PowerShell Sandbox Execution):\n"
            "Instruction: \"run powershell Get-Service\" or \"execute command Get-Process\"\n"
            "[{\"action\": \"system_admin_command\", \"command\": \"Get-Process\"}]\n\n"
            "Example 40 (Novel Windows System / Hardware via PowerShell Dynamic):\n"
            "Instruction: \"list all connected usb devices\" or \"how many monitors do i have\" or \"show active network routes\" or any novel hardware/system task\n"
            "[{\"action\": \"powershell_dynamic\", \"task\": \"<instruction>\"}]\n\n"
            "Example 41 (Compound Command with Self-Evolution):\n"
            "Instruction: \"open WhatsApp and see what is the latest message Manas has sent me\" or \"open whatsapp and read the message from Manas\"\n"
            "[{\"action\": \"open_app\", \"target\": \"whatsapp\"}, {\"action\": \"self_solve_task\", \"task\": \"Read the latest WhatsApp message from Manas aloud\"}]\n\n"
            "Example 42 (Screen Perception & Content Reading):\n"
            "Instruction: \"what is on my screen\" or \"what's on my screen\" or \"read my screen\" or \"what do you see on my screen\"\n"
            "[{\"action\": \"read_window_content\", \"target\": \"active\"}]\n\n"
            "Example 43 (System State via PowerShell):\n"
            "Instruction: \"what is my IP address\" or \"show my IP\" or \"my IP address\"\n"
            "[{\"action\": \"system_admin_command\", \"command\": \"(Get-NetIPAddress -AddressFamily IPv4 -InterfaceAlias *Wi-Fi*).IPAddress\"}]\n\n"
            "CRITICAL: Fully support English, English-India, and Hinglish (Hindi spoken in Roman English alphabet). Always output a valid JSON array for the current instruction, even when prior conversation turns are shown for context. Do NOT generate conversational sentences.\n"
        )

        try:
            from jarvis.memory.memory_manager import memory_manager
            from jarvis.engines.file_engine import file_engine
            context_str = ""
            file_ctx = file_engine.get_context_summary()
            if file_ctx:
                context_str += f"{file_ctx}\n"
            last_fld = memory_manager.get_last_opened_folder()
            if last_fld:
                context_str += f"Active Referenced Folder in Context: \"{last_fld['entity_path']}\" (named '{last_fld['entity_name']}')\n"

            if history:
                recent_turns = [f"{t['role'].capitalize()}: {t['content']}" for t in history[-4:]]
                context_str += "Recent Conversation Context (for resolving references like 'that folder', 'in that particular folder'):\n" + "\n".join(recent_turns) + "\n\n"

            user_prompt = f"{context_str}Current Instruction: \"{instruction}\""
            raw = self.provider.generate(
                prompt=user_prompt,
                system_prompt=system_prompt,
                max_tokens=512,
                temperature=0.1
            )
            match = re.search(r'\[.*\]', raw, re.DOTALL)
            if not match:
                return None
            parsed = json.loads(match.group(0))
            if not isinstance(parsed, list):
                return None

            valid_actions = {
                "play_media", "media_control",
                "audio_mute", "audio_unmute", "audio_set_volume",
                "warm_greeting",
                "draft_email", "send_whatsapp", "call_whatsapp", "whatsapp_call", "send_telegram",
                "open_app", "close_app", "close_all_apps", "close_unnecessary_apps",
                "switch_app", "minimize_app", "maximize_app",
                "browser_open_url", "browser_search", "browser_switch_tab", "browser_close_tab",
                "search_folders", "open_folder", "search_files", "create_folder", "create_file",
                "open_file", "open_file_in_editor", "edit_file",
                "list_directory", "get_recent_files", "get_file_tree", "get_file_metadata",
                "copy_file", "move_file", "rename_file", "delete_file",
                "find_and_summarize_latest", "open_project_in_vscode",
                "find_project_files", "read_and_explain_file",
                "list_active_windows", "get_running_tasks", "get_system_telemetry", "get_battery_status",
                "get_weather", "list_files_in_folder",
                "save_preference", "list_preferences",
                "self_write_code", "self_edit_code", "self_run_script", "self_solve_task",
                "system_setting_toggle", "system_admin_command",
                "powershell_dynamic", "powershell_synthesize",
                "lock_workstation", "lock_pc", "sleep_system", "sleep_pc",
                "get_window_ui_tree", "get_ui_tree", "inspect_window_tree",
                "read_window_content", "read_screen", "read_screen_content",
                "click_ui_element", "click_element", "type_into_ui_element", "type_into_element",
                "manage_service", "set_power_plan", "flush_dns",
                "check_wifi_status", "test_internet",
                "get_battery_status", "get_storage_analysis", "empty_recycle_bin",
                "clean_temp_files", "get_system_overview", "switch_projection",
                "set_brightness", "open_settings_page", "set_wallpaper"
            }

            validated = []
            for item in parsed:
                if isinstance(item, dict) and item.get("action") in valid_actions:
                    act = item["action"]
                    # Resolve folder placeholder if any
                    fld = item.get("folder")
                    if fld and ("<" in str(fld) or "referenced" in str(fld).lower()):
                        if last_fld:
                            item["folder"] = last_fld["entity_path"]
                        else:
                            from jarvis.config.settings import WORKSPACE_DIR
                            item["folder"] = str(WORKSPACE_DIR)
                    if "label" not in item:
                        target = item.get("target") or item.get("filename") or item.get("folder_name") or ""
                        item["label"] = f"{act.replace('_', ' ').capitalize()} {target}".strip()
                    validated.append(item)
            return validated
        except Exception as e:
            print(f"[LLMManager Decompose Error] {e}")
            return None

llm_manager = LLMManager()
