#include "../include/MemoryEngine.hpp"
#include <iostream>
#include <sstream>

namespace Jarvis {

MemoryEngine::MemoryEngine() : db_(nullptr) {
    InitializeCriticalSection(&cs_);
}

MemoryEngine::~MemoryEngine() {
    close();
    DeleteCriticalSection(&cs_);
}

MemoryEngine& MemoryEngine::getInstance() {
    static MemoryEngine instance;
    return instance;
}

void MemoryEngine::close() {
    MutexLock lock(cs_);
    if (db_) {
        sqlite3_close_v2(db_);
        db_ = nullptr;
    }
}

bool MemoryEngine::initialize(const std::string& dbPath) {
    MutexLock lock(cs_);
    if (db_) {
        sqlite3_close_v2(db_);
        db_ = nullptr;
    }

    dbPath_ = dbPath;
    int rc = sqlite3_open_v2(dbPath.c_str(), &db_, SQLITE_OPEN_READWRITE | SQLITE_OPEN_CREATE, nullptr);
    if (rc != SQLITE_OK || !db_) {
        return false;
    }

    // High performance PRAGMAs
    sqlite3_exec(db_, "PRAGMA journal_mode=WAL;", nullptr, nullptr, nullptr);
    sqlite3_exec(db_, "PRAGMA synchronous=NORMAL;", nullptr, nullptr, nullptr);
    sqlite3_exec(db_, "PRAGMA busy_timeout=5000;", nullptr, nullptr, nullptr);

    // Initialize core tables matching Python schema
    const char* schema = 
        "CREATE TABLE IF NOT EXISTS preferences ("
        "  key TEXT PRIMARY KEY,"
        "  value TEXT NOT NULL,"
        "  updated_at DATETIME DEFAULT CURRENT_TIMESTAMP"
        ");"
        "CREATE TABLE IF NOT EXISTS conversations ("
        "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "  timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,"
        "  role TEXT NOT NULL,"
        "  message TEXT NOT NULL"
        ");"
        "CREATE TABLE IF NOT EXISTS audit_log ("
        "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "  timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,"
        "  action TEXT NOT NULL,"
        "  level INTEGER NOT NULL,"
        "  target TEXT,"
        "  status TEXT NOT NULL,"
        "  details TEXT"
        ");"
        "CREATE TABLE IF NOT EXISTS task_history ("
        "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "  timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,"
        "  instruction TEXT NOT NULL,"
        "  plan_json TEXT,"
        "  status TEXT NOT NULL,"
        "  duration_ms INTEGER,"
        "  verification_note TEXT"
        ");";

    char* errmsg = nullptr;
    rc = sqlite3_exec(db_, schema, nullptr, nullptr, &errmsg);
    if (rc != SQLITE_OK) {
        if (errmsg) sqlite3_free(errmsg);
        return false;
    }

    return true;
}

bool MemoryEngine::setPreference(const std::string& key, const std::string& value) {
    MutexLock lock(cs_);
    if (!db_) return false;

    const char* sql = "INSERT INTO preferences (key, value, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP) "
                      "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=CURRENT_TIMESTAMP;";
    sqlite3_stmt* stmt = nullptr;
    if (sqlite3_prepare_v2(db_, sql, -1, &stmt, nullptr) != SQLITE_OK) return false;

    sqlite3_bind_text(stmt, 1, key.c_str(), -1, nullptr);
    sqlite3_bind_text(stmt, 2, value.c_str(), -1, nullptr);

    int rc = sqlite3_step(stmt);
    sqlite3_finalize(stmt);
    return (rc == SQLITE_DONE);
}

std::string MemoryEngine::getPreference(const std::string& key, const std::string& defaultValue) {
    MutexLock lock(cs_);
    if (!db_) return defaultValue;

    const char* sql = "SELECT value FROM preferences WHERE key = ? LIMIT 1;";
    sqlite3_stmt* stmt = nullptr;
    if (sqlite3_prepare_v2(db_, sql, -1, &stmt, nullptr) != SQLITE_OK) return defaultValue;

    sqlite3_bind_text(stmt, 1, key.c_str(), -1, nullptr);

    std::string result = defaultValue;
    if (sqlite3_step(stmt) == SQLITE_ROW) {
        const unsigned char* val = sqlite3_column_text(stmt, 0);
        if (val) result = reinterpret_cast<const char*>(val);
    }
    sqlite3_finalize(stmt);
    return result;
}

std::vector<PreferenceItem> MemoryEngine::getAllPreferences() {
    MutexLock lock(cs_);
    std::vector<PreferenceItem> list;
    if (!db_) return list;

    const char* sql = "SELECT key, value, updated_at FROM preferences ORDER BY key ASC;";
    sqlite3_stmt* stmt = nullptr;
    if (sqlite3_prepare_v2(db_, sql, -1, &stmt, nullptr) != SQLITE_OK) return list;

    while (sqlite3_step(stmt) == SQLITE_ROW) {
        PreferenceItem item;
        const unsigned char* k = sqlite3_column_text(stmt, 0);
        const unsigned char* v = sqlite3_column_text(stmt, 1);
        const unsigned char* u = sqlite3_column_text(stmt, 2);
        item.key = k ? reinterpret_cast<const char*>(k) : "";
        item.value = v ? reinterpret_cast<const char*>(v) : "";
        item.updatedAt = u ? reinterpret_cast<const char*>(u) : "";
        list.push_back(item);
    }
    sqlite3_finalize(stmt);
    return list;
}

bool MemoryEngine::deletePreference(const std::string& key) {
    MutexLock lock(cs_);
    if (!db_) return false;

    const char* sql = "DELETE FROM preferences WHERE key = ?;";
    sqlite3_stmt* stmt = nullptr;
    if (sqlite3_prepare_v2(db_, sql, -1, &stmt, nullptr) != SQLITE_OK) return false;

    sqlite3_bind_text(stmt, 1, key.c_str(), -1, nullptr);
    int rc = sqlite3_step(stmt);
    sqlite3_finalize(stmt);
    return (rc == SQLITE_DONE);
}

bool MemoryEngine::addConversationMessage(const std::string& role, const std::string& message) {
    MutexLock lock(cs_);
    if (!db_) return false;

    const char* sql = "INSERT INTO conversations (role, message) VALUES (?, ?);";
    sqlite3_stmt* stmt = nullptr;
    if (sqlite3_prepare_v2(db_, sql, -1, &stmt, nullptr) != SQLITE_OK) return false;

    sqlite3_bind_text(stmt, 1, role.c_str(), -1, nullptr);
    sqlite3_bind_text(stmt, 2, message.c_str(), -1, nullptr);

    int rc = sqlite3_step(stmt);
    sqlite3_finalize(stmt);
    return (rc == SQLITE_DONE);
}

std::vector<ConversationMessage> MemoryEngine::getRecentConversations(int limit) {
    MutexLock lock(cs_);
    std::vector<ConversationMessage> list;
    if (!db_) return list;

    const char* sql = "SELECT id, timestamp, role, message FROM conversations ORDER BY id DESC LIMIT ?;";
    sqlite3_stmt* stmt = nullptr;
    if (sqlite3_prepare_v2(db_, sql, -1, &stmt, nullptr) != SQLITE_OK) return list;

    sqlite3_bind_int(stmt, 1, limit);

    while (sqlite3_step(stmt) == SQLITE_ROW) {
        ConversationMessage msg;
        msg.id = sqlite3_column_int(stmt, 0);
        const unsigned char* ts = sqlite3_column_text(stmt, 1);
        const unsigned char* r = sqlite3_column_text(stmt, 2);
        const unsigned char* m = sqlite3_column_text(stmt, 3);
        msg.timestamp = ts ? reinterpret_cast<const char*>(ts) : "";
        msg.role = r ? reinterpret_cast<const char*>(r) : "";
        msg.message = m ? reinterpret_cast<const char*>(m) : "";
        list.push_back(msg);
    }
    sqlite3_finalize(stmt);
    return list;
}

bool MemoryEngine::clearConversations() {
    MutexLock lock(cs_);
    if (!db_) return false;

    char* errmsg = nullptr;
    int rc = sqlite3_exec(db_, "DELETE FROM conversations;", nullptr, nullptr, &errmsg);
    if (errmsg) sqlite3_free(errmsg);
    return (rc == SQLITE_OK);
}

bool MemoryEngine::logAudit(const std::string& action, int level, const std::string& target,
                           const std::string& status, const std::string& details) {
    MutexLock lock(cs_);
    if (!db_) return false;

    const char* sql = "INSERT INTO audit_log (action, level, target, status, details) VALUES (?, ?, ?, ?, ?);";
    sqlite3_stmt* stmt = nullptr;
    if (sqlite3_prepare_v2(db_, sql, -1, &stmt, nullptr) != SQLITE_OK) return false;

    sqlite3_bind_text(stmt, 1, action.c_str(), -1, nullptr);
    sqlite3_bind_int(stmt, 2, level);
    sqlite3_bind_text(stmt, 3, target.c_str(), -1, nullptr);
    sqlite3_bind_text(stmt, 4, status.c_str(), -1, nullptr);
    sqlite3_bind_text(stmt, 5, details.c_str(), -1, nullptr);

    int rc = sqlite3_step(stmt);
    sqlite3_finalize(stmt);
    return (rc == SQLITE_DONE);
}

std::vector<AuditLogEntry> MemoryEngine::getAuditLogs(int limit) {
    MutexLock lock(cs_);
    std::vector<AuditLogEntry> list;
    if (!db_) return list;

    const char* sql = "SELECT id, timestamp, action, level, target, status, details FROM audit_log ORDER BY id DESC LIMIT ?;";
    sqlite3_stmt* stmt = nullptr;
    if (sqlite3_prepare_v2(db_, sql, -1, &stmt, nullptr) != SQLITE_OK) return list;

    sqlite3_bind_int(stmt, 1, limit);

    while (sqlite3_step(stmt) == SQLITE_ROW) {
        AuditLogEntry entry;
        entry.id = sqlite3_column_int(stmt, 0);
        const unsigned char* ts = sqlite3_column_text(stmt, 1);
        const unsigned char* act = sqlite3_column_text(stmt, 2);
        entry.level = sqlite3_column_int(stmt, 3);
        const unsigned char* tgt = sqlite3_column_text(stmt, 4);
        const unsigned char* st = sqlite3_column_text(stmt, 5);
        const unsigned char* dt = sqlite3_column_text(stmt, 6);

        entry.timestamp = ts ? reinterpret_cast<const char*>(ts) : "";
        entry.action = act ? reinterpret_cast<const char*>(act) : "";
        entry.target = tgt ? reinterpret_cast<const char*>(tgt) : "";
        entry.status = st ? reinterpret_cast<const char*>(st) : "";
        entry.details = dt ? reinterpret_cast<const char*>(dt) : "";
        list.push_back(entry);
    }
    sqlite3_finalize(stmt);
    return list;
}

int MemoryEngine::logTask(const std::string& instruction, const std::string& planJson,
                         const std::string& status, int durationMs, const std::string& note) {
    MutexLock lock(cs_);
    if (!db_) return -1;

    const char* sql = "INSERT INTO task_history (instruction, plan_json, status, duration_ms, verification_note) "
                      "VALUES (?, ?, ?, ?, ?);";
    sqlite3_stmt* stmt = nullptr;
    if (sqlite3_prepare_v2(db_, sql, -1, &stmt, nullptr) != SQLITE_OK) return -1;

    sqlite3_bind_text(stmt, 1, instruction.c_str(), -1, nullptr);
    sqlite3_bind_text(stmt, 2, planJson.c_str(), -1, nullptr);
    sqlite3_bind_text(stmt, 3, status.c_str(), -1, nullptr);
    sqlite3_bind_int(stmt, 4, durationMs);
    sqlite3_bind_text(stmt, 5, note.c_str(), -1, nullptr);

    int rc = sqlite3_step(stmt);
    sqlite3_finalize(stmt);

    if (rc == SQLITE_DONE) {
        return static_cast<int>(sqlite3_last_insert_rowid(db_));
    }
    return -1;
}

bool MemoryEngine::updateTaskStatus(int taskId, const std::string& status, int durationMs, const std::string& note) {
    MutexLock lock(cs_);
    if (!db_) return false;

    const char* sql = "UPDATE task_history SET status = ?, duration_ms = ?, verification_note = ? WHERE id = ?;";
    sqlite3_stmt* stmt = nullptr;
    if (sqlite3_prepare_v2(db_, sql, -1, &stmt, nullptr) != SQLITE_OK) return false;

    sqlite3_bind_text(stmt, 1, status.c_str(), -1, nullptr);
    sqlite3_bind_int(stmt, 2, durationMs);
    sqlite3_bind_text(stmt, 3, note.c_str(), -1, nullptr);
    sqlite3_bind_int(stmt, 4, taskId);

    int rc = sqlite3_step(stmt);
    sqlite3_finalize(stmt);
    return (rc == SQLITE_DONE);
}

int MemoryEngine::getTableCount(const std::string& tableName) {
    MutexLock lock(cs_);
    if (!db_) return 0;

    std::string sql = "SELECT COUNT(*) FROM " + tableName + ";";
    sqlite3_stmt* stmt = nullptr;
    if (sqlite3_prepare_v2(db_, sql.c_str(), -1, &stmt, nullptr) != SQLITE_OK) return 0;

    int count = 0;
    if (sqlite3_step(stmt) == SQLITE_ROW) {
        count = sqlite3_column_int(stmt, 0);
    }
    sqlite3_finalize(stmt);
    return count;
}

} // namespace Jarvis
