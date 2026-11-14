#include "../include/HttpClient.hpp"
#include <iostream>

namespace RCher {

HttpResponse HttpClient::postHttpsJson(
    const std::wstring& host,
    const std::wstring& path,
    const std::string& jsonPayload,
    const std::vector<std::wstring>& customHeaders
) {
    HttpResponse resp = { 0, "", "" };

    HINTERNET hInternet = InternetOpenW(
        L"R-CHER Native Client/1.0",
        INTERNET_OPEN_TYPE_PRECONFIG,
        NULL,
        NULL,
        0
    );

    if (!hInternet) {
        resp.error = "InternetOpenW failed";
        return resp;
    }

    HINTERNET hConnect = InternetConnectW(
        hInternet,
        host.c_str(),
        INTERNET_DEFAULT_HTTPS_PORT,
        NULL,
        NULL,
        INTERNET_SERVICE_HTTP,
        0,
        0
    );

    if (!hConnect) {
        InternetCloseHandle(hInternet);
        resp.error = "InternetConnectW failed";
        return resp;
    }

    DWORD flags = INTERNET_FLAG_SECURE | INTERNET_FLAG_RELOAD | INTERNET_FLAG_DONT_CACHE | INTERNET_FLAG_NO_AUTO_REDIRECT;
    HINTERNET hRequest = HttpOpenRequestW(
        hConnect,
        L"POST",
        path.c_str(),
        NULL,
        NULL,
        NULL,
        flags,
        0
    );

    if (!hRequest) {
        InternetCloseHandle(hConnect);
        InternetCloseHandle(hInternet);
        resp.error = "HttpOpenRequestW failed";
        return resp;
    }

    // Default Content-Type
    std::wstring headersStr = L"Content-Type: application/json\r\n";
    for (const auto& h : customHeaders) {
        headersStr += h + L"\r\n";
    }

    BOOL sent = HttpSendRequestW(
        hRequest,
        headersStr.c_str(),
        static_cast<DWORD>(headersStr.length()),
        (LPVOID)jsonPayload.c_str(),
        static_cast<DWORD>(jsonPayload.length())
    );

    if (!sent) {
        DWORD err = GetLastError();
        InternetCloseHandle(hRequest);
        InternetCloseHandle(hConnect);
        InternetCloseHandle(hInternet);
        resp.error = "HttpSendRequestW failed with code " + std::to_string(err);
        return resp;
    }

    // Query HTTP status code
    DWORD statusCode = 0;
    DWORD statusCodeSize = sizeof(statusCode);
    HttpQueryInfoW(
        hRequest,
        HTTP_QUERY_STATUS_CODE | HTTP_QUERY_FLAG_NUMBER,
        &statusCode,
        &statusCodeSize,
        NULL
    );
    resp.statusCode = static_cast<int>(statusCode);

    // Read response stream
    char buffer[4096];
    DWORD bytesRead = 0;
    while (InternetReadFile(hRequest, buffer, sizeof(buffer) - 1, &bytesRead) && bytesRead > 0) {
        buffer[bytesRead] = '\0';
        resp.body.append(buffer, bytesRead);
    }

    InternetCloseHandle(hRequest);
    InternetCloseHandle(hConnect);
    InternetCloseHandle(hInternet);

    return resp;
}

} // namespace RCher
