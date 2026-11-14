#ifndef JARVIS_HUD_WINDOW_HPP
#define JARVIS_HUD_WINDOW_HPP

#include <windows.h>
#include <string>

namespace Jarvis {

class HudWindow {
private:
    HWND hwnd_;
    HINSTANCE hInstance_;
    bool isRunning_;
    int screenWidth_;
    int screenHeight_;
    int windowWidth_;
    int windowHeight_;
    HFONT hFontTitle_;
    HFONT hFontStatus_;
    HFONT hFontSub_;
    HBRUSH hBgBrush_;
    HPEN hBorderPen_;
    HPEN hAccentPen_;

    std::wstring statusText_;
    std::wstring transcriptText_;
    std::wstring latencyText_;

    HudWindow();
    ~HudWindow();

    static LRESULT CALLBACK WndProc(HWND hwnd, UINT msg, WPARAM wParam, LPARAM lParam);

public:
    static HudWindow& getInstance();

    bool initialize(HINSTANCE hInstance = NULL);
    void show();
    void hide();
    void updateStatus(const std::wstring& status, const std::wstring& transcript = L"", const std::wstring& latency = L"");
    void runMessageLoop(bool nonBlocking = false);
    void close();

    HWND getHwnd() const { return hwnd_; }
};

} // namespace Jarvis

#endif // JARVIS_HUD_WINDOW_HPP
