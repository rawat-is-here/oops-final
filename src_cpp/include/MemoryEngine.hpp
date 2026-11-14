#ifndef JARVIS_MEMORY_ENGINE_HPP
#define JARVIS_MEMORY_ENGINE_HPP

#include "sqlite3.h"
#include <windows.h>
#include <string>
#include <vector>

namespace Jarvis {

struct PreferenceItem {
    std::string key;
    std::string value;
    std::string updatedAt;
};

struct ConversationMessage {
    int id;
    std::string timestamp;
    std::string role;
    std::string message;
};

struct AuditLogEntry {
    int id;
    std::string timestamp;
    std::string action;
    int level;
    std::string target;
    std::string status;
    std::string details;
};

struct TaskHistoryItem {
    int id;
    std::string timestamp;
    std::string instruction;
    std::string planJson;
    std::string status;
    int durationMs;
    std::string verificationNote;
};

class MutexLock {
private:
    CRITICAL_SECTION& cs_;
public:
    explicit MutexLock(CRITICAL_SECTION& cs) : cs_(cs) { EnterCriticalSection(&cs_); }
    ~MutexLock() { LeaveCriticalSection(&cs_); }
};

class MemoryEngine {
private:
    sqlite3* db_;
    std::string dbPath_;
    CRITICAL_SECTION cs_;

    MemoryEngine();
    ~MemoryEngine();

public:
    static MemoryEngine& getInstance();

    bool initialize(const std::string& dbPath);
    void close();

    // Preferences
    bool setPreference(const std::string& key, const std::string& value);
    std::string getPreference(const std::string& key, const std::string& defaultValue = "");
    std::vector<PreferenceItem> getAllPreferences();
    bool deletePreference(const std::string& key);

    // Conversations
    bool addConversationMessage(const std::string& role, const std::string& message);
    std::vector<ConversationMessage> getRecentConversations(int limit = 20);
    bool clearConversations();

    // Audit Logging
    bool logAudit(const std::string& action, int level, const std::string& target,
                  const std::string& status, const std::string& details = "");
    std::vector<AuditLogEntry> getAuditLogs(int limit = 50);

    // Task History
    int logTask(const std::string& instruction, const std::string& planJson,
                const std::string& status, int durationMs = 0, const std::string& note = "");
    bool updateTaskStatus(int taskId, const std::string& status, int durationMs = 0, const std::string& note = "");

    // Telemetry & Benchmark
    int getTableCount(const std::string& tableName);
};

} // namespace Jarvis

#endif // JARVIS_MEMORY_ENGINE_HPP
