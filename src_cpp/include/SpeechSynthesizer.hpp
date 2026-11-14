#ifndef JARVIS_SPEECH_SYNTHESIZER_HPP
#define JARVIS_SPEECH_SYNTHESIZER_HPP

#include <windows.h>
#include <oleauto.h>
#include <string>

namespace Jarvis {

class SpeechSynthesizer {
private:
    IDispatch* pSpVoice_;
    DISPID dispidSpeak_;
    DISPID dispidPause_;
    DISPID dispidResume_;
    DISPID dispidVolume_;
    DISPID dispidRate_;
    bool initialized_;

    SpeechSynthesizer();
    ~SpeechSynthesizer();

public:
    static SpeechSynthesizer& getInstance();

    bool initialize();
    void shutdown();

    bool speak(const std::wstring& text, bool async = true);
    bool pause();
    bool resume();
    bool stop();
    bool setVolume(long volume); // 0 to 100
    bool setRate(long rate);     // -10 to 10
};

} // namespace Jarvis

#endif // JARVIS_SPEECH_SYNTHESIZER_HPP
