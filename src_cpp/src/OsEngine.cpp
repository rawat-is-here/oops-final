#include "../include/OsEngine.hpp"
#include <tlhelp32.h>
#include <psapi.h>
#include <algorithm>
#include <cwctype>

namespace Jarvis {

OsEngine& OsEngine::getInstance() {
    static OsEngine instance;
    return instance;
}

std::wstring toLower(const std::wstring& s) {
    std::wstring out = s;
    std::transform(out.begin(), out.end(), out.begin(), [](wchar_t c) { return std::towlower(c); });
    return out;
}

std::wstring OsEngine::getProcessNameByPid(DWORD pid) {
    std::wstring name = L"";
    HANDLE hProcess = OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, FALSE, pid);
    if (hProcess) {
        wchar_t buf[MAX_PATH];
        if (GetModuleBaseNameW(hProcess, NULL, buf, MAX_PATH)) {
            name = buf;
        }
        CloseHandle(hProcess);
    }
    return name;
}

struct EnumContext {
    std::vector<WindowInfo>* pWindows;
    OsEngine* pEngine;
};

static BOOL CALLBACK EnumWindowsCallback(HWND hwnd, LPARAM lParam) {
    EnumContext* ctx = reinterpret_cast<EnumContext*>(lParam);
    if (!IsWindow(hwnd) || !IsWindowVisible(hwnd)) {
        return TRUE;
    }

    wchar_t titleBuf[512];
    int len = GetWindowTextW(hwnd, titleBuf, 512);
    if (len > 0) {
        DWORD pid = 0;
        GetWindowThreadProcessId(hwnd, &pid);
        std::wstring procName = ctx->pEngine->listWindows().empty() ? L"" : ctx->pEngine->getProcessNameByPid(pid);

        WindowInfo info;
        info.hwnd = hwnd;
        info.title = titleBuf;
        info.pid = pid;
        info.processName = procName;
        ctx->pWindows->push_back(info);
    }
    return TRUE;
}

std::vector<WindowInfo> OsEngine::listWindows() {
    std::vector<WindowInfo> windows;
    EnumContext ctx;
    ctx.pWindows = &windows;
    ctx.pEngine = this;

    EnumWindows(EnumWindowsCallback, reinterpret_cast<LPARAM>(&ctx));

    // Fill in process names efficiently
    for (auto& w : windows) {
        if (w.processName.empty() && w.pid > 0) {
            w.processName = getProcessNameByPid(w.pid);
        }
    }
    return windows;
}

bool OsEngine::findWindow(const std::wstring& query, WindowInfo& outWin) {
    std::wstring qLower = toLower(query);
    auto windows = listWindows();
    for (const auto& w : windows) {
        if (toLower(w.title).find(qLower) != std::wstring::npos ||
            toLower(w.processName).find(qLower) != std::wstring::npos) {
            outWin = w;
            return true;
        }
    }
    return false;
}

bool OsEngine::bringToForeground(HWND hwnd) {
    if (!hwnd || !IsWindow(hwnd)) return false;
    ShowWindow(hwnd, SW_RESTORE);
    BringWindowToTop(hwnd);
    SetForegroundWindow(hwnd);
    return true;
}

bool OsEngine::minimizeWindow(HWND hwnd) {
    if (!hwnd || !IsWindow(hwnd)) return false;
    ShowWindow(hwnd, SW_MINIMIZE);
    return true;
}

bool OsEngine::maximizeWindow(HWND hwnd) {
    if (!hwnd || !IsWindow(hwnd)) return false;
    ShowWindow(hwnd, SW_MAXIMIZE);
    return true;
}

bool OsEngine::closeWindow(HWND hwnd) {
    if (!hwnd || !IsWindow(hwnd)) return false;
    PostMessage(hwnd, WM_CLOSE, 0, 0);
    return true;
}

bool OsEngine::launchApp(const std::wstring& appName, const std::wstring& args) {
    std::wstring low = toLower(appName);

    // Spotify UWP / Desktop
    if (low.find(L"spotify") != std::wstring::npos) {
        HINSTANCE hInst = ShellExecuteW(NULL, L"open", L"explorer.exe", L"shell:AppsFolder\\SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify", NULL, SW_SHOWNORMAL);
        if ((INT_PTR)hInst > 32) return true;
        hInst = ShellExecuteW(NULL, L"open", L"spotify:", NULL, NULL, SW_SHOWNORMAL);
        return ((INT_PTR)hInst > 32);
    }

    // WhatsApp UWP / Desktop
    if (low.find(L"whatsapp") != std::wstring::npos) {
        HINSTANCE hInst = ShellExecuteW(NULL, L"open", L"whatsapp:", NULL, NULL, SW_SHOWNORMAL);
        if ((INT_PTR)hInst > 32) return true;
        hInst = ShellExecuteW(NULL, L"open", L"explorer.exe", L"shell:AppsFolder\\5319275A.WhatsAppDesktop_cv1g1gvanyjgm!App", NULL, SW_SHOWNORMAL);
        return ((INT_PTR)hInst > 32);
    }

    // Direct URL or file
    HINSTANCE hRes = ShellExecuteW(NULL, L"open", appName.c_str(), args.empty() ? NULL : args.c_str(), NULL, SW_SHOWNORMAL);
    return ((INT_PTR)hRes > 32);
}

std::vector<ProcessInfo> OsEngine::getProcesses() {
    std::vector<ProcessInfo> list;
    HANDLE hSnap = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    if (hSnap != INVALID_HANDLE_VALUE) {
        PROCESSENTRY32W pe;
        pe.dwSize = sizeof(PROCESSENTRY32W);
        if (Process32FirstW(hSnap, &pe)) {
            do {
                ProcessInfo p;
                p.pid = pe.th32ProcessID;
                p.processName = pe.szExeFile;
                list.push_back(p);
            } while (Process32NextW(hSnap, &pe));
        }
        CloseHandle(hSnap);
    }
    return list;
}

} // namespace Jarvis
