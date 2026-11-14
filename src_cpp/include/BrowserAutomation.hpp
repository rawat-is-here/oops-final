#ifndef JARVIS_BROWSER_AUTOMATION_HPP
#define JARVIS_BROWSER_AUTOMATION_HPP

#include <windows.h>
#include <string>
#include <vector>

namespace Jarvis {

struct BrowserTabInfo {
    std::string id;
    std::string title;
    std::string url;
    std::string webSocketDebuggerUrl;
};

class BrowserAutomation {
private:
    int cdpPort_;
    std::wstring chromePath_;
    std::wstring userDataDir_;

    BrowserAutomation();
    ~BrowserAutomation();

public:
    static BrowserAutomation& getInstance();

    // Chrome Lifecycle & CDP Port Management
    std::wstring locateChrome();
    bool isChromeCdpRunning();
    bool launchChromeCdp(bool headless = false);

    // Direct HTTP Request to CDP JSON Endpoints
    std::string httpGet(const std::string& host, int port, const std::string& path);
    std::string httpPost(const std::string& host, int port, const std::string& path, const std::string& body);

    // High-Level Browser Automation
    std::vector<BrowserTabInfo> listTabs();
    bool openUrl(const std::string& url, bool newTab = false);
    bool searchGoogle(const std::string& query);
    bool openYouTube(const std::string& searchOrSong = "");
    bool openSpotifyWeb(const std::string& track = "");
    bool closeTab(const std::string& tabId);

    // Fallback Shell Protocol Handlers
    bool openUrlDefaultBrowser(const std::wstring& url);
};

} // namespace Jarvis

#endif // JARVIS_BROWSER_AUTOMATION_HPP
