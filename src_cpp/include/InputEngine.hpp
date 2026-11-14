#ifndef JARVIS_INPUT_ENGINE_HPP
#define JARVIS_INPUT_ENGINE_HPP

#include <windows.h>
#include <string>
#include <vector>

namespace Jarvis {

class InputEngine {
public:
    static InputEngine& getInstance();

    void sendKey(WORD vkCode);
    void sendHotkey(WORD modKey, WORD vkCode);
    void typeText(const std::wstring& text, bool fastPaste = true);

    void moveMouse(int x, int y);
    void clickMouse(bool left = true);
    void sendMediaKey(DWORD mediaKey);

private:
    InputEngine() = default;
    ~InputEngine() = default;

    bool setClipboardText(const std::wstring& text);
};

} // namespace Jarvis

#endif // JARVIS_INPUT_ENGINE_HPP
