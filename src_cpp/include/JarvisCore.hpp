#ifndef JARVIS_CORE_HPP
#define JARVIS_CORE_HPP

#ifdef __cplusplus
#define JARVIS_EXTERN extern "C"
#else
#define JARVIS_EXTERN
#endif

#ifdef BUILDING_JARVIS_DLL
#define JARVIS_API JARVIS_EXTERN __declspec(dllexport)
#else
#define JARVIS_API JARVIS_EXTERN
#endif

// =========================================================
// Exported C ABI for Python ctypes & Native Integrations
// =========================================================

// Audio Controls
JARVIS_API int  jarvis_audio_get_volume();
JARVIS_API int  jarvis_audio_set_volume(int level);
JARVIS_API int  jarvis_audio_is_muted();
JARVIS_API int  jarvis_audio_mute();
JARVIS_API int  jarvis_audio_unmute();
JARVIS_API int  jarvis_audio_toggle_mute();

// OS & Window Automation
JARVIS_API int  jarvis_os_list_windows_count();
JARVIS_API int  jarvis_os_focus_window(const wchar_t* title_query);
JARVIS_API int  jarvis_os_minimize_window(const wchar_t* title_query);
JARVIS_API int  jarvis_os_maximize_window(const wchar_t* title_query);
JARVIS_API int  jarvis_os_close_window(const wchar_t* title_query);
JARVIS_API int  jarvis_os_launch_app(const wchar_t* app_name);

// Hardware Synthetic Input
JARVIS_API void jarvis_input_send_key(int vk_code);
JARVIS_API void jarvis_input_send_hotkey(int mod_key, int vk_code);
JARVIS_API void jarvis_input_type_text(const wchar_t* text);
JARVIS_API void jarvis_input_send_media_key(int media_vk);

// Phase 2: Memory & SQLite Persistence Engine
JARVIS_API int  jarvis_memory_init(const char* db_path);
JARVIS_API int  jarvis_memory_set_preference(const char* key, const char* value);
JARVIS_API int  jarvis_memory_get_preference(const char* key, char* out_buf, int out_len);
JARVIS_API int  jarvis_memory_add_conversation(const char* role, const char* message);
JARVIS_API int  jarvis_memory_log_audit(const char* action, int level, const char* target, const char* status, const char* details);
JARVIS_API int  jarvis_memory_get_table_count(const char* table_name);

// Phase 3: Offline Speech Perception & TTS Synthesis
JARVIS_API int  jarvis_speech_speak(const wchar_t* text, int async_mode);
JARVIS_API int  jarvis_speech_stop();
JARVIS_API int  jarvis_speech_set_volume(int volume);
JARVIS_API int  jarvis_speech_set_rate(int rate);

// Phase 4: Native Browser Automation & Chrome DevTools Protocol
JARVIS_API int  jarvis_browser_is_cdp_running();
JARVIS_API int  jarvis_browser_launch_cdp(int headless);
JARVIS_API int  jarvis_browser_open_url(const char* url, int new_tab);
JARVIS_API int  jarvis_browser_search(const char* query);
JARVIS_API int  jarvis_browser_youtube(const char* query);
JARVIS_API int  jarvis_browser_spotify(const char* track);
JARVIS_API int  jarvis_browser_list_tabs_count();

// Phase 5: Native Frameless Glass HUD Interface
JARVIS_API int  jarvis_hud_init();
JARVIS_API void jarvis_hud_show();
JARVIS_API void jarvis_hud_hide();
JARVIS_API void jarvis_hud_update(const wchar_t* status, const wchar_t* transcript, const wchar_t* latency);
JARVIS_API void jarvis_hud_pump_events();
JARVIS_API void jarvis_hud_close();

// Agentic Self-Evolution C ABI
JARVIS_API int  jarvis_evolution_solve_task(const char* task_description, char* out_buf, int out_len);
JARVIS_API int  jarvis_evolution_read_file(const wchar_t* rel_path, char* out_buf, int out_len);
JARVIS_API int  jarvis_evolution_write_file(const wchar_t* rel_path, const char* content);
JARVIS_API int  jarvis_evolution_execute_script(const wchar_t* rel_path, char* out_buf, int out_len);

#endif // JARVIS_CORE_HPP
