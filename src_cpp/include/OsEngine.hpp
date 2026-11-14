#ifndef JARVIS_OS_ENGINE_HPP
#define JARVIS_OS_ENGINE_HPP

#include <windows.h>
#include <string>
#include <vector>

namespace Jarvis {

struct WindowInfo {
    HWND hwnd;
    std::wstring title;
    DWORD pid;
    std::wstring processName;
};

struct ProcessInfo {
    DWORD pid;
    std::wstring processName;
};

class OsEngine {
public:
    static OsEngine& getInstance();

    std::vector<WindowInfo> listWindows();
    bool findWindow(const std::wstring& query, WindowInfo& outWin);

    bool bringToForeground(HWND hwnd);
    bool minimizeWindow(HWND hwnd);
    bool maximizeWindow(HWND hwnd);
    bool closeWindow(HWND hwnd);

    bool launchApp(const std::wstring& appName, const std::wstring& args = L"");
    std::vector<ProcessInfo> getProcesses();
    std::wstring getProcessNameByPid(DWORD pid);

private:
    OsEngine() = default;
    ~OsEngine() = default;
};

} // namespace Jarvis

#endif // JARVIS_OS_ENGINE_HPP
