#include "../include/SelfEvolution.hpp"
#include "../include/Brain.hpp"
#include "../include/HttpClient.hpp"
#include <iostream>
#include <fstream>
#include <sstream>
#include <algorithm>

namespace RCher {

static std::string toNarrow(const std::wstring& wstr) {
    if (wstr.empty()) return std::string();
    int size = WideCharToMultiByte(CP_UTF8, 0, wstr.c_str(), -1, NULL, 0, NULL, NULL);
    if (size <= 0) return std::string();
    std::string result(size - 1, 0);
    WideCharToMultiByte(CP_UTF8, 0, wstr.c_str(), -1, &result[0], size, NULL, NULL);
    return result;
}

SelfEvolution::SelfEvolution() {
    wchar_t currentDir[MAX_PATH];
    GetCurrentDirectoryW(MAX_PATH, currentDir);
    rootDir_ = currentDir;
    extensionsDir_ = rootDir_ + L"\\extensions";
    CreateDirectoryW(extensionsDir_.c_str(), NULL);
}

SelfEvolution::~SelfEvolution() {}

SelfEvolution& SelfEvolution::getInstance() {
    static SelfEvolution instance;
    return instance;
}

bool SelfEvolution::isPathInsideRoot(const std::wstring& targetPath) {
    wchar_t fullPath[MAX_PATH];
    if (GetFullPathNameW(targetPath.c_str(), MAX_PATH, fullPath, NULL) == 0) {
        return false;
    }

    std::wstring fullStr = fullPath;
    // Case-insensitive prefix check for Windows paths
    std::wstring rootLower = rootDir_;
    std::transform(rootLower.begin(), rootLower.end(), rootLower.begin(), ::tolower);
    std::wstring targetLower = fullStr;
    std::transform(targetLower.begin(), targetLower.end(), targetLower.begin(), ::tolower);

    return (targetLower.rfind(rootLower, 0) == 0);
}

bool SelfEvolution::readCodeFile(const std::wstring& relativePath, std::string& outContent) {
    std::wstring target = rootDir_ + L"\\" + relativePath;
    if (!isPathInsideRoot(target)) return false;

    std::ifstream file(toNarrow(target).c_str());
    if (!file.is_open()) return false;

    std::stringstream buffer;
    buffer << file.rdbuf();
    outContent = buffer.str();
    return true;
}

bool SelfEvolution::writeCodeFile(const std::wstring& relativePath, const std::string& content) {
    std::wstring target = rootDir_ + L"\\" + relativePath;
    if (!isPathInsideRoot(target)) return false;

    // Ensure parent folder exists
    size_t lastSlash = target.find_last_of(L"\\/");
    if (lastSlash != std::wstring::npos) {
        std::wstring parentDir = target.substr(0, lastSlash);
        CreateDirectoryW(parentDir.c_str(), NULL);
    }

    std::ofstream file(toNarrow(target).c_str(), std::ios::out | std::ios::trunc);
    if (!file.is_open()) return false;

    file << content;
    return true;
}

bool SelfEvolution::editCodeFile(const std::wstring& relativePath, const std::string& targetBlock, const std::string& replacementBlock) {
    std::string content;
    if (!readCodeFile(relativePath, content)) return false;

    size_t pos = content.find(targetBlock);
    if (pos == std::string::npos) return false;

    content.replace(pos, targetBlock.length(), replacementBlock);
    return writeCodeFile(relativePath, content);
}

EvolutionResult SelfEvolution::executeScript(const std::wstring& relativePath, const std::vector<std::string>& args) {
    EvolutionResult res = { false, "", "" };
    std::wstring target = rootDir_ + L"\\" + relativePath;
    if (!isPathInsideRoot(target)) {
        res.message = "Security Error: Target script resides outside Scratch se root boundary.";
        return res;
    }

    std::wstring cmd = L"python.exe \"" + target + L"\"";
    for (const auto& a : args) {
        std::wstring wa(a.begin(), a.end());
        cmd += L" \"" + wa + L"\"";
    }

    // Set up pipes for capturing stdout/stderr
    HANDLE hStdOutRead = NULL;
    HANDLE hStdOutWrite = NULL;
    SECURITY_ATTRIBUTES sa = { sizeof(sa), NULL, TRUE };

    if (!CreatePipe(&hStdOutRead, &hStdOutWrite, &sa, 0)) {
        res.message = "Failed to create IPC pipe for script execution.";
        return res;
    }
    SetHandleInformation(hStdOutRead, HANDLE_FLAG_INHERIT, 0);

    STARTUPINFOW si = { sizeof(si) };
    si.dwFlags |= STARTF_USESTDHANDLES | STARTF_USESHOWWINDOW;
    si.hStdOutput = hStdOutWrite;
    si.hStdError = hStdOutWrite;
    si.wShowWindow = SW_HIDE;

    PROCESS_INFORMATION pi = {};
    BOOL created = CreateProcessW(
        NULL,
        &cmd[0],
        NULL,
        NULL,
        TRUE,
        0,
        NULL,
        rootDir_.c_str(),
        &si,
        &pi
    );

    CloseHandle(hStdOutWrite);

    if (!created) {
        CloseHandle(hStdOutRead);
        res.message = "Could not invoke python.exe to run synthesized script.";
        return res;
    }

    // Read output
    char buffer[2048];
    DWORD bytesRead = 0;
    while (ReadFile(hStdOutRead, buffer, sizeof(buffer) - 1, &bytesRead, NULL) && bytesRead > 0) {
        buffer[bytesRead] = '\0';
        res.output.append(buffer, bytesRead);
    }

    WaitForSingleObject(pi.hProcess, 30000); // 30 sec timeout
    DWORD exitCode = 0;
    GetExitCodeProcess(pi.hProcess, &exitCode);

    CloseHandle(pi.hProcess);
    CloseHandle(pi.hThread);
    CloseHandle(hStdOutRead);

    res.success = (exitCode == 0);
    res.message = res.success ? "Script executed with code 0." : ("Script failed with code " + std::to_string(exitCode));
    return res;
}

EvolutionResult SelfEvolution::autonomouslySolveTask(const std::string& taskDescription) {
    EvolutionResult res = { false, "", "" };

    // Ask Brain via WinINet HTTPS LLM to synthesize the required Python script
    std::string sysPrompt = 
        "You are the C++ autonomous self-coding engine for R-CHER.\n"
        "The user requested an action not covered by built-in system routines.\n"
        "Generate a complete, self-contained, robust Python script to accomplish this task on Windows.\n"
        "Rules:\n"
        "1. Output ONLY executable Python code. No markdown fences, no conversational explanations.\n"
        "2. Print the final answer/result directly to stdout via print().\n"
        "3. Handle exceptions cleanly.\n";

    std::string code = Brain::getInstance().queryLlm("Write a standalone script for: " + taskDescription, sysPrompt);

    // Strip markdown fences if returned
    if (code.find("```") != std::string::npos) {
        size_t start = code.find("```");
        size_t nextLine = code.find('\n', start);
        size_t end = code.rfind("```");
        if (nextLine != std::string::npos && end != std::string::npos && end > nextLine) {
            code = code.substr(nextLine + 1, end - nextLine - 1);
        }
    }

    // Sanitize task name for extension script
    std::string safeName = "auto_task.py";
    std::wstring relPath = L"extensions\\" + std::wstring(safeName.begin(), safeName.end());

    if (!writeCodeFile(relPath, code)) {
        res.message = "Failed to write synthesized code into extensions directory.";
        return res;
    }

    // Execute the synthesized extension script
    return executeScript(relPath);
}

} // namespace RCher
