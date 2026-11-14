#include "../include/IpcServer.hpp"
#include "../include/Brain.hpp"
#include "json.hpp"
#include <iostream>
#include <sstream>

namespace RCher {

IpcServer::IpcServer() : listenSocket_(INVALID_SOCKET), port_(8765), isRunning_(false), threadHandle_(NULL) {
    WSADATA wsa;
    WSAStartup(MAKEWORD(2, 2), &wsa);
}

IpcServer::~IpcServer() {
    stop();
    WSACleanup();
}

IpcServer& IpcServer::getInstance() {
    static IpcServer instance;
    return instance;
}

DWORD WINAPI IpcServer::workerThread(LPVOID lpParam) {
    IpcServer* server = reinterpret_cast<IpcServer*>(lpParam);

    while (server->isRunning_) {
        sockaddr_in clientAddr = {};
        int addrLen = sizeof(clientAddr);
        SOCKET clientSocket = accept(server->listenSocket_, (sockaddr*)&clientAddr, &addrLen);
        if (clientSocket == INVALID_SOCKET) {
            if (!server->isRunning_) break;
            continue;
        }

        // Read HTTP request from JavaScript HUD
        char buffer[4096];
        int bytes = recv(clientSocket, buffer, sizeof(buffer) - 1, 0);
        if (bytes > 0) {
            buffer[bytes] = '\0';
            std::string req(buffer, bytes);

            std::string instruction = "";
            size_t bodyPos = req.find("\r\n\r\n");
            if (bodyPos != std::string::npos) {
                std::string body = req.substr(bodyPos + 4);
                try {
                    auto j = nlohmann::json::parse(body);
                    if (j.contains("instruction")) {
                        instruction = j["instruction"].get<std::string>();
                    }
                } catch (...) {}
            }

            // Execute instruction directly in C++ Brain
            std::string reply = "Standing by, sir.";
            if (!instruction.empty()) {
                reply = Brain::getInstance().processInstruction(instruction);
            }

            nlohmann::json respJson;
            respJson["reply"] = reply;
            respJson["status"] = "OK";
            std::string jsonStr = respJson.dump();

            // Return CORS-enabled JSON HTTP Response to JavaScript frontend
            std::ostringstream ss;
            ss << "HTTP/1.1 200 OK\r\n";
            ss << "Content-Type: application/json\r\n";
            ss << "Access-Control-Allow-Origin: *\r\n";
            ss << "Access-Control-Allow-Headers: Content-Type\r\n";
            ss << "Access-Control-Allow-Methods: POST, GET, OPTIONS\r\n";
            ss << "Content-Length: " << jsonStr.length() << "\r\n";
            ss << "Connection: close\r\n\r\n";
            ss << jsonStr;

            std::string fullResp = ss.str();
            send(clientSocket, fullResp.c_str(), static_cast<int>(fullResp.length()), 0);
        }

        closesocket(clientSocket);
    }
    return 0;
}

bool IpcServer::start(int port) {
    if (isRunning_) return true;
    port_ = port;

    listenSocket_ = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
    if (listenSocket_ == INVALID_SOCKET) return false;

    // Allow address reuse
    int opt = 1;
    setsockopt(listenSocket_, SOL_SOCKET, SO_REUSEADDR, (const char*)&opt, sizeof(opt));

    sockaddr_in serverAddr = {};
    serverAddr.sin_family = AF_INET;
    serverAddr.sin_addr.s_addr = htonl(INADDR_LOOPBACK); // 127.0.0.1
    serverAddr.sin_port = htons(static_cast<u_short>(port_));

    if (bind(listenSocket_, (sockaddr*)&serverAddr, sizeof(serverAddr)) != 0) {
        closesocket(listenSocket_);
        listenSocket_ = INVALID_SOCKET;
        return false;
    }

    if (listen(listenSocket_, 5) != 0) {
        closesocket(listenSocket_);
        listenSocket_ = INVALID_SOCKET;
        return false;
    }

    isRunning_ = true;
    threadHandle_ = CreateThread(NULL, 0, IpcServer::workerThread, this, 0, NULL);
    return (threadHandle_ != NULL);
}

void IpcServer::stop() {
    isRunning_ = false;
    if (listenSocket_ != INVALID_SOCKET) {
        closesocket(listenSocket_);
        listenSocket_ = INVALID_SOCKET;
    }
    if (threadHandle_) {
        WaitForSingleObject(threadHandle_, 500);
        CloseHandle(threadHandle_);
        threadHandle_ = NULL;
    }
}

} // namespace RCher
