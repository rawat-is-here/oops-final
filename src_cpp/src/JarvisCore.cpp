#include "../include/JarvisCore.hpp"
#include "../include/AudioEngine.hpp"
#include "../include/OsEngine.hpp"
#include "../include/InputEngine.hpp"
#include "../include/MemoryEngine.hpp"
#include "../include/SpeechSynthesizer.hpp"
#include "../include/BrowserAutomation.hpp"
#include "../include/HudWindow.hpp"
#include "../include/SelfEvolution.hpp"
#include <cstring>

// Audio Implementations
int jarvis_audio_get_volume() {
    return Jarvis::AudioEngine::getInstance().getMasterVolume();
}

int jarvis_audio_set_volume(int level) {
    return Jarvis::AudioEngine::getInstance().setMasterVolume(level) ? 1 : 0;
}

int jarvis_audio_is_muted() {
    return Jarvis::AudioEngine::getInstance().isMuted() ? 1 : 0;
}

int jarvis_audio_mute() {
    return Jarvis::AudioEngine::getInstance().mute() ? 1 : 0;
}

int jarvis_audio_unmute() {
    return Jarvis::AudioEngine::getInstance().unmute() ? 1 : 0;
}

int jarvis_audio_toggle_mute() {
    return Jarvis::AudioEngine::getInstance().toggleMute() ? 1 : 0;
}

// OS Implementations
int jarvis_os_list_windows_count() {
    return static_cast<int>(Jarvis::OsEngine::getInstance().listWindows().size());
}

int jarvis_os_focus_window(const wchar_t* title_query) {
    if (!title_query) return 0;
    Jarvis::WindowInfo win;
    if (Jarvis::OsEngine::getInstance().findWindow(title_query, win)) {
        return Jarvis::OsEngine::getInstance().bringToForeground(win.hwnd) ? 1 : 0;
    }
    return 0;
}

int jarvis_os_minimize_window(const wchar_t* title_query) {
    if (!title_query) return 0;
    Jarvis::WindowInfo win;
    if (Jarvis::OsEngine::getInstance().findWindow(title_query, win)) {
        return Jarvis::OsEngine::getInstance().minimizeWindow(win.hwnd) ? 1 : 0;
    }
    return 0;
}

int jarvis_os_maximize_window(const wchar_t* title_query) {
    if (!title_query) return 0;
    Jarvis::WindowInfo win;
    if (Jarvis::OsEngine::getInstance().findWindow(title_query, win)) {
        return Jarvis::OsEngine::getInstance().maximizeWindow(win.hwnd) ? 1 : 0;
    }
    return 0;
}

int jarvis_os_close_window(const wchar_t* title_query) {
    if (!title_query) return 0;
    Jarvis::WindowInfo win;
    if (Jarvis::OsEngine::getInstance().findWindow(title_query, win)) {
        return Jarvis::OsEngine::getInstance().closeWindow(win.hwnd) ? 1 : 0;
    }
    return 0;
}

int jarvis_os_launch_app(const wchar_t* app_name) {
    if (!app_name) return 0;
    return Jarvis::OsEngine::getInstance().launchApp(app_name) ? 1 : 0;
}

// Input Implementations
void jarvis_input_send_key(int vk_code) {
    Jarvis::InputEngine::getInstance().sendKey(static_cast<WORD>(vk_code));
}

void jarvis_input_send_hotkey(int mod_key, int vk_code) {
    Jarvis::InputEngine::getInstance().sendHotkey(static_cast<WORD>(mod_key), static_cast<WORD>(vk_code));
}

void jarvis_input_type_text(const wchar_t* text) {
    if (!text) return;
    Jarvis::InputEngine::getInstance().typeText(text);
}

void jarvis_input_send_media_key(int media_vk) {
    Jarvis::InputEngine::getInstance().sendMediaKey(static_cast<DWORD>(media_vk));
}

// Memory & SQLite Implementations (Phase 2)
int jarvis_memory_init(const char* db_path) {
    if (!db_path) return 0;
    return Jarvis::MemoryEngine::getInstance().initialize(db_path) ? 1 : 0;
}

int jarvis_memory_set_preference(const char* key, const char* value) {
    if (!key || !value) return 0;
    return Jarvis::MemoryEngine::getInstance().setPreference(key, value) ? 1 : 0;
}

int jarvis_memory_get_preference(const char* key, char* out_buf, int out_len) {
    if (!key || !out_buf || out_len <= 0) return 0;
    std::string val = Jarvis::MemoryEngine::getInstance().getPreference(key, "");
    if (val.empty()) {
        out_buf[0] = '\0';
        return 0;
    }
    strncpy(out_buf, val.c_str(), out_len - 1);
    out_buf[out_len - 1] = '\0';
    return 1;
}

int jarvis_memory_add_conversation(const char* role, const char* message) {
    if (!role || !message) return 0;
    return Jarvis::MemoryEngine::getInstance().addConversationMessage(role, message) ? 1 : 0;
}

int jarvis_memory_log_audit(const char* action, int level, const char* target, const char* status, const char* details) {
    if (!action || !status) return 0;
    std::string tgt = target ? target : "";
    std::string dt = details ? details : "";
    return Jarvis::MemoryEngine::getInstance().logAudit(action, level, tgt, status, dt) ? 1 : 0;
}

int jarvis_memory_get_table_count(const char* table_name) {
    if (!table_name) return 0;
    return Jarvis::MemoryEngine::getInstance().getTableCount(table_name);
}

// Phase 3: Speech Synthesizer Implementations
int jarvis_speech_speak(const wchar_t* text, int async_mode) {
    if (!text) return 0;
    return Jarvis::SpeechSynthesizer::getInstance().speak(text, async_mode != 0) ? 1 : 0;
}

int jarvis_speech_stop() {
    return Jarvis::SpeechSynthesizer::getInstance().stop() ? 1 : 0;
}

int jarvis_speech_set_volume(int volume) {
    return Jarvis::SpeechSynthesizer::getInstance().setVolume(volume) ? 1 : 0;
}

int jarvis_speech_set_rate(int rate) {
    return Jarvis::SpeechSynthesizer::getInstance().setRate(rate) ? 1 : 0;
}

// Phase 4: Browser Automation Implementations
int jarvis_browser_is_cdp_running() {
    return Jarvis::BrowserAutomation::getInstance().isChromeCdpRunning() ? 1 : 0;
}

int jarvis_browser_launch_cdp(int headless) {
    return Jarvis::BrowserAutomation::getInstance().launchChromeCdp(headless != 0) ? 1 : 0;
}

int jarvis_browser_open_url(const char* url, int new_tab) {
    if (!url) return 0;
    return Jarvis::BrowserAutomation::getInstance().openUrl(url, new_tab != 0) ? 1 : 0;
}

int jarvis_browser_search(const char* query) {
    if (!query) return 0;
    return Jarvis::BrowserAutomation::getInstance().searchGoogle(query) ? 1 : 0;
}

int jarvis_browser_youtube(const char* query) {
    std::string q = query ? query : "";
    return Jarvis::BrowserAutomation::getInstance().openYouTube(q) ? 1 : 0;
}

int jarvis_browser_spotify(const char* track) {
    std::string t = track ? track : "";
    return Jarvis::BrowserAutomation::getInstance().openSpotifyWeb(t) ? 1 : 0;
}

int jarvis_browser_list_tabs_count() {
    return static_cast<int>(Jarvis::BrowserAutomation::getInstance().listTabs().size());
}

// Phase 5: Native HUD Implementations
int jarvis_hud_init() {
    return Jarvis::HudWindow::getInstance().initialize() ? 1 : 0;
}

void jarvis_hud_show() {
    Jarvis::HudWindow::getInstance().show();
}

void jarvis_hud_hide() {
    Jarvis::HudWindow::getInstance().hide();
}

void jarvis_hud_update(const wchar_t* status, const wchar_t* transcript, const wchar_t* latency) {
    std::wstring st = status ? status : L"";
    std::wstring tr = transcript ? transcript : L"";
    std::wstring lt = latency ? latency : L"";
    Jarvis::HudWindow::getInstance().updateStatus(st, tr, lt);
}

void jarvis_hud_pump_events() {
    Jarvis::HudWindow::getInstance().runMessageLoop(true);
}

void jarvis_hud_close() {
    Jarvis::HudWindow::getInstance().close();
}

// Agentic Self-Evolution Implementation
int jarvis_evolution_solve_task(const char* task_description, char* out_buf, int out_len) {
    if (!task_description || !out_buf || out_len <= 0) return 0;
    RCher::EvolutionResult res = RCher::SelfEvolution::getInstance().autonomouslySolveTask(task_description);
    std::string finalStr = res.success ? res.output : res.message;
    strncpy(out_buf, finalStr.c_str(), out_len - 1);
    out_buf[out_len - 1] = '\0';
    return res.success ? 1 : 0;
}

int jarvis_evolution_read_file(const wchar_t* rel_path, char* out_buf, int out_len) {
    if (!rel_path || !out_buf || out_len <= 0) return 0;
    std::string content;
    if (!RCher::SelfEvolution::getInstance().readCodeFile(rel_path, content)) return 0;
    strncpy(out_buf, content.c_str(), out_len - 1);
    out_buf[out_len - 1] = '\0';
    return 1;
}

int jarvis_evolution_write_file(const wchar_t* rel_path, const char* content) {
    if (!rel_path || !content) return 0;
    return RCher::SelfEvolution::getInstance().writeCodeFile(rel_path, content) ? 1 : 0;
}

int jarvis_evolution_execute_script(const wchar_t* rel_path, char* out_buf, int out_len) {
    if (!rel_path) return -1;
    RCher::EvolutionResult res = RCher::SelfEvolution::getInstance().executeScript(rel_path);
    if (out_buf && out_len > 0) {
        std::string finalStr = res.success ? res.output : res.message;
        strncpy(out_buf, finalStr.c_str(), out_len - 1);
        out_buf[out_len - 1] = '\0';
    }
    return res.success ? 0 : 1;
}
