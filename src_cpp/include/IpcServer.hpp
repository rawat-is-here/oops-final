#ifndef RCHER_IPC_SERVER_HPP
#define RCHER_IPC_SERVER_HPP

#include <windows.h>
#include <winsock2.h>
#include <string>

namespace RCher {

class IpcServer {
private:
    SOCKET listenSocket_;
    int port_;
    bool isRunning_;
    HANDLE threadHandle_;

    IpcServer();
    ~IpcServer();

    static DWORD WINAPI workerThread(LPVOID lpParam);

public:
    static IpcServer& getInstance();

    bool start(int port = 8765);
    void stop();
    bool isRunning() const { return isRunning_; }
};

} // namespace RCher

#endif // RCHER_IPC_SERVER_HPP
