#include "../include/BrowserAutomation.hpp"
#include <winsock2.h>
#include <ws2tcpip.h>
#include <shellapi.h>
#include <shlobj.h>
#include <iostream>
#include <sstream>
#include <algorithm>

namespace Jarvis {

BrowserAutomation::BrowserAutomation() : cdpPort_(9222) {
    WSADATA wsa;
    WSAStartup(MAKEWORD(2, 2), &wsa);

    wchar_t localAppData[MAX_PATH];
    if (SUCCEEDED(SHGetFolderPathW(NULL, CSIDL_LOCAL_APPDATA, NULL, 0, localAppData))) {
        userDataDir_ = std::wstring(localAppData) + L"\\Google\\Chrome\\User Data\\JarvisAutomation";
    } else {
        userDataDir_ = L"C:\\Temp\\JarvisChromeProfile";
    }
}

BrowserAutomation::~BrowserAutomation() {
    WSACleanup();
}

BrowserAutomation& BrowserAutomation::getInstance() {
    static BrowserAutomation instance;
    return instance;
}

std::wstring BrowserAutomation::locateChrome() {
    if (!chromePath_.empty() && GetFileAttributesW(chromePath_.c_str()) != INVALID_FILE_ATTRIBUTES) {
        return chromePath_;
    }

    const wchar_t* candidates[] = {
        L"C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
        L"C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe"
    };

    for (const auto* path : candidates) {
        if (GetFileAttributesW(path) != INVALID_FILE_ATTRIBUTES) {
            chromePath_ = path;
            return chromePath_;
        }
    }

    // Try Local AppData
    wchar_t localApp[MAX_PATH];
    if (SUCCEEDED(SHGetFolderPathW(NULL, CSIDL_LOCAL_APPDATA, NULL, 0, localApp))) {
        std::wstring p = std::wstring(localApp) + L"\\Google\\Chrome\\Application\\chrome.exe";
        if (GetFileAttributesW(p.c_str()) != INVALID_FILE_ATTRIBUTES) {
            chromePath_ = p;
            return chromePath_;
        }
    }

    return L"";
}

std::string BrowserAutomation::httpGet(const std::string& host, int port, const std::string& path) {
    SOCKET s = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
    if (s == INVALID_SOCKET) return "";

    sockaddr_in addr = {};
    addr.sin_family = AF_INET;
    addr.sin_port = htons(static_cast<u_short>(port));
    addr.sin_addr.s_addr = inet_addr(host.c_str());

    // Connect with 1 sec timeout
    DWORD timeout = 1000;
    setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, (const char*)&timeout, sizeof(timeout));
    setsockopt(s, SOL_SOCKET, SO_SNDTIMEO, (const char*)&timeout, sizeof(timeout));

    if (connect(s, (sockaddr*)&addr, sizeof(addr)) != 0) {
        closesocket(s);
        return "";
    }

    std::string req = "GET " + path + " HTTP/1.1\r\nHost: " + host + ":" + std::to_string(port) + "\r\nConnection: close\r\n\r\n";
    send(s, req.c_str(), static_cast<int>(req.length()), 0);

    std::string response;
    char buf[4096];
    int bytes = 0;
    while ((bytes = recv(s, buf, sizeof(buf) - 1, 0)) > 0) {
        buf[bytes] = '\0';
        response.append(buf, bytes);
    }
    closesocket(s);

    size_t bodyPos = response.find("\r\n\r\n");
    if (bodyPos != std::string::npos) {
        return response.substr(bodyPos + 4);
    }
    return response;
}

std::string BrowserAutomation::httpPost(const std::string& host, int port, const std::string& path, const std::string& body) {
    SOCKET s = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
    if (s == INVALID_SOCKET) return "";

    sockaddr_in addr = {};
    addr.sin_family = AF_INET;
    addr.sin_port = htons(static_cast<u_short>(port));
    addr.sin_addr.s_addr = inet_addr(host.c_str());

    DWORD timeout = 2000;
    setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, (const char*)&timeout, sizeof(timeout));
    setsockopt(s, SOL_SOCKET, SO_SNDTIMEO, (const char*)&timeout, sizeof(timeout));

    if (connect(s, (sockaddr*)&addr, sizeof(addr)) != 0) {
        closesocket(s);
        return "";
    }

    std::string req = "POST " + path + " HTTP/1.1\r\nHost: " + host + ":" + std::to_string(port) +
                      "\r\nContent-Length: " + std::to_string(body.length()) +
                      "\r\nContent-Type: application/json\r\nConnection: close\r\n\r\n" + body;
    send(s, req.c_str(), static_cast<int>(req.length()), 0);

    std::string response;
    char buf[4096];
    int bytes = 0;
    while ((bytes = recv(s, buf, sizeof(buf) - 1, 0)) > 0) {
        buf[bytes] = '\0';
        response.append(buf, bytes);
    }
    closesocket(s);

    size_t bodyPos = response.find("\r\n\r\n");
    if (bodyPos != std::string::npos) {
        return response.substr(bodyPos + 4);
    }
    return response;
}

bool BrowserAutomation::isChromeCdpRunning() {
    std::string versionJson = httpGet("127.0.0.1", cdpPort_, "/json/version");
    return (!versionJson.empty() && versionJson.find("Browser") != std::string::npos);
}

bool BrowserAutomation::launchChromeCdp(bool headless) {
    if (isChromeCdpRunning()) return true;

    std::wstring chromeExe = locateChrome();
    if (chromeExe.empty()) return false;

    wchar_t portBuf[16];
    wsprintfW(portBuf, L"%d", cdpPort_);

    std::wstring cmd = L"\"" + chromeExe + L"\" --remote-debugging-port=" + std::wstring(portBuf) +
                       L" --user-data-dir=\"" + userDataDir_ + L"\"" +
                       L" --no-first-run --no-default-browser-check";

    if (headless) {
        cmd += L" --headless=new";
    }

    STARTUPINFOW si = { sizeof(si) };
    PROCESS_INFORMATION pi = {};

    BOOL ok = CreateProcessW(
        NULL,
        &cmd[0],
        NULL,
        NULL,
        FALSE,
        0,
        NULL,
        NULL,
        &si,
        &pi
    );

    if (ok) {
        CloseHandle(pi.hProcess);
        CloseHandle(pi.hThread);

        // Wait up to 3 seconds for port to open
        for (int i = 0; i < 30; ++i) {
            Sleep(100);
            if (isChromeCdpRunning()) return true;
        }
    }
    return false;
}

std::vector<BrowserTabInfo> BrowserAutomation::listTabs() {
    std::vector<BrowserTabInfo> tabs;
    std::string tabsJson = httpGet("127.0.0.1", cdpPort_, "/json/list");
    if (tabsJson.empty()) return tabs;

    // Fast parser for CDP /json/list
    size_t pos = 0;
    while ((pos = tabsJson.find("\"id\":", pos)) != std::string::npos) {
        BrowserTabInfo tab;
        size_t idStart = tabsJson.find("\"", pos + 5) + 1;
        size_t idEnd = tabsJson.find("\"", idStart);
        tab.id = tabsJson.substr(idStart, idEnd - idStart);

        size_t titlePos = tabsJson.find("\"title\":", pos);
        if (titlePos != std::string::npos && titlePos < tabsJson.find("\"id\":", idEnd)) {
            size_t tStart = tabsJson.find("\"", titlePos + 8) + 1;
            size_t tEnd = tabsJson.find("\"", tStart);
            tab.title = tabsJson.substr(tStart, tEnd - tStart);
        }

        size_t urlPos = tabsJson.find("\"url\":", pos);
        if (urlPos != std::string::npos && urlPos < tabsJson.find("\"id\":", idEnd)) {
            size_t uStart = tabsJson.find("\"", urlPos + 6) + 1;
            size_t uEnd = tabsJson.find("\"", uStart);
            tab.url = tabsJson.substr(uStart, uEnd - uStart);
        }

        tabs.push_back(tab);
        pos = idEnd;
    }
    return tabs;
}

bool BrowserAutomation::openUrl(const std::string& url, bool newTab) {
    if (isChromeCdpRunning() || launchChromeCdp(false)) {
        std::string endpoint = newTab ? ("/json/new?" + url) : ("/json/new?" + url);
        std::string res = httpPost("127.0.0.1", cdpPort_, endpoint, "");
        if (!res.empty()) return true;
    }

    // Direct Shell fallback if Chrome CDP not available
    std::wstring wurl(url.begin(), url.end());
    return openUrlDefaultBrowser(wurl);
}

bool BrowserAutomation::openUrlDefaultBrowser(const std::wstring& url) {
    HINSTANCE hInst = ShellExecuteW(NULL, L"open", url.c_str(), NULL, NULL, SW_SHOWNORMAL);
    return reinterpret_cast<intptr_t>(hInst) > 32;
}

static std::string urlEncode(const std::string& value) {
    std::ostringstream escaped;
    escaped.fill('0');
    escaped << std::hex;
    for (char c : value) {
        if (isalnum((unsigned char)c) || c == '-' || c == '_' || c == '.' || c == '~') {
            escaped << c;
        } else if (c == ' ') {
            escaped << '+';
        } else {
            escaped << '%' << (int)(unsigned char)c;
        }
    }
    return escaped.str();
}

bool BrowserAutomation::searchGoogle(const std::string& query) {
    std::string url = "https://www.google.com/search?q=" + urlEncode(query);
    return openUrl(url, true);
}

bool BrowserAutomation::openYouTube(const std::string& searchOrSong) {
    std::string url;
    if (searchOrSong.empty()) {
        url = "https://www.youtube.com";
    } else {
        url = "https://www.youtube.com/results?search_query=" + urlEncode(searchOrSong);
    }
    return openUrl(url, true);
}

bool BrowserAutomation::openSpotifyWeb(const std::string& track) {
    std::string url;
    if (track.empty()) {
        url = "https://open.spotify.com";
    } else {
        url = "https://open.spotify.com/search/" + urlEncode(track);
    }
    return openUrl(url, true);
}

bool BrowserAutomation::closeTab(const std::string& tabId) {
    if (!isChromeCdpRunning()) return false;
    std::string res = httpGet("127.0.0.1", cdpPort_, "/json/close/" + tabId);
    return (!res.empty());
}

} // namespace Jarvis
