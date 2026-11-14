#ifndef RCHER_BRAIN_HPP
#define RCHER_BRAIN_HPP

#include <string>
#include <vector>
#include "json.hpp"

namespace RCher {

struct PlanStep {
    std::string action;
    std::string target;
    std::string platform;
    std::string message;
    std::string recipient;
    std::string subject;
    std::string body;
    int volume;
    bool newTab;
    std::string label;
};

class Brain {
private:
    std::string groqApiKey_;
    std::string groqModel_;

    Brain();
    ~Brain();

public:
    static Brain& getInstance();

    void setGroqApiKey(const std::string& key);
    std::string getGroqApiKey() const;

    // Fast Deterministic Local Planner (0.01ms latency, 100% offline)
    std::vector<PlanStep> planLocal(const std::string& userInstruction);

    // LLM Inference via Native WinINet HTTPS
    std::string queryLlm(const std::string& prompt, const std::string& systemPrompt = "");

    // Execution Dispatcher (Zero Python, Pure C++ Actuation)
    std::string executePlan(const std::vector<PlanStep>& plan);
    std::string processInstruction(const std::string& userInstruction);
};

} // namespace RCher

#endif // RCHER_BRAIN_HPP
