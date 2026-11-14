#include "../include/InputEngine.hpp"
#include <windows.h>

namespace Jarvis {

InputEngine& InputEngine::getInstance() {
    static InputEngine instance;
    return instance;
}

void InputEngine::sendKey(WORD vkCode) {
    INPUT inputs[2] = {};
    inputs[0].type = INPUT_KEYBOARD;
    inputs[0].ki.wVk = vkCode;

    inputs[1].type = INPUT_KEYBOARD;
    inputs[1].ki.wVk = vkCode;
    inputs[1].ki.dwFlags = KEYEVENTF_KEYUP;

    SendInput(2, inputs, sizeof(INPUT));
    Sleep(20);
}

void InputEngine::sendHotkey(WORD modKey, WORD vkCode) {
    INPUT inputs[4] = {};

    inputs[0].type = INPUT_KEYBOARD;
    inputs[0].ki.wVk = modKey;

    inputs[1].type = INPUT_KEYBOARD;
    inputs[1].ki.wVk = vkCode;

    inputs[2].type = INPUT_KEYBOARD;
    inputs[2].ki.wVk = vkCode;
    inputs[2].ki.dwFlags = KEYEVENTF_KEYUP;

    inputs[3].type = INPUT_KEYBOARD;
    inputs[3].ki.wVk = modKey;
    inputs[3].ki.dwFlags = KEYEVENTF_KEYUP;

    SendInput(4, inputs, sizeof(INPUT));
    Sleep(30);
}

bool InputEngine::setClipboardText(const std::wstring& text) {
    if (!OpenClipboard(NULL)) return false;
    EmptyClipboard();

    size_t bytes = (text.length() + 1) * sizeof(wchar_t);
    HGLOBAL hMem = GlobalAlloc(GMEM_MOVEABLE, bytes);
    if (!hMem) {
        CloseClipboard();
        return false;
    }

    memcpy(GlobalLock(hMem), text.c_str(), bytes);
    GlobalUnlock(hMem);

    SetClipboardData(CF_UNICODETEXT, hMem);
    CloseClipboard();
    return true;
}

void InputEngine::typeText(const std::wstring& text, bool fastPaste) {
    if (fastPaste) {
        if (setClipboardText(text)) {
            sendHotkey(VK_CONTROL, 'V');
            return;
        }
    }

    // Fallback: character-by-character Unicode injection
    for (wchar_t ch : text) {
        INPUT inputs[2] = {};
        inputs[0].type = INPUT_KEYBOARD;
        inputs[0].ki.wScan = ch;
        inputs[0].ki.dwFlags = KEYEVENTF_UNICODE;

        inputs[1].type = INPUT_KEYBOARD;
        inputs[1].ki.wScan = ch;
        inputs[1].ki.dwFlags = KEYEVENTF_UNICODE | KEYEVENTF_KEYUP;

        SendInput(2, inputs, sizeof(INPUT));
        Sleep(10);
    }
}

void InputEngine::moveMouse(int x, int y) {
    SetCursorPos(x, y);
}

void InputEngine::clickMouse(bool left) {
    INPUT inputs[2] = {};
    inputs[0].type = INPUT_MOUSE;
    inputs[0].mi.dwFlags = left ? MOUSEEVENTF_LEFTDOWN : MOUSEEVENTF_RIGHTDOWN;

    inputs[1].type = INPUT_MOUSE;
    inputs[1].mi.dwFlags = left ? MOUSEEVENTF_LEFTUP : MOUSEEVENTF_RIGHTUP;

    SendInput(2, inputs, sizeof(INPUT));
}

void InputEngine::sendMediaKey(DWORD mediaKey) {
    keybd_event((BYTE)mediaKey, 0, 0, 0);
    Sleep(40);
    keybd_event((BYTE)mediaKey, 0, KEYEVENTF_KEYUP, 0);
}

} // namespace Jarvis
