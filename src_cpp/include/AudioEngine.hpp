#ifndef JARVIS_AUDIO_ENGINE_HPP
#define JARVIS_AUDIO_ENGINE_HPP

#include <windows.h>
#include <objbase.h>

namespace Jarvis {

class AudioEngine {
public:
    static AudioEngine& getInstance();

    bool init();
    void shutdown();

    int getMasterVolume();
    bool setMasterVolume(int level);
    bool isMuted();
    bool mute();
    bool unmute();
    bool toggleMute();

private:
    AudioEngine();
    ~AudioEngine();

    bool m_initialized;
    void* m_endpointVolume; // IAudioEndpointVolume pointer
};

} // namespace Jarvis

#endif // JARVIS_AUDIO_ENGINE_HPP
