#ifndef RCHER_HTTP_CLIENT_HPP
#define RCHER_HTTP_CLIENT_HPP

#include <windows.h>
#include <wininet.h>
#include <string>
#include <vector>

namespace RCher {

struct HttpResponse {
    int statusCode;
    std::string body;
    std::string error;
};

class HttpClient {
public:
    static HttpResponse postHttpsJson(
        const std::wstring& host,
        const std::wstring& path,
        const std::string& jsonPayload,
        const std::vector<std::wstring>& headers = {}
    );
};

} // namespace RCher

#endif // RCHER_HTTP_CLIENT_HPP
