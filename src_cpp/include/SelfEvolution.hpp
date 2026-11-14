#ifndef RCHER_SELF_EVOLUTION_HPP
#define RCHER_SELF_EVOLUTION_HPP

#include <windows.h>
#include <string>
#include <vector>

namespace RCher {

struct EvolutionResult {
    bool success;
    std::string message;
    std::string output;
};

class SelfEvolution {
private:
    std::wstring rootDir_;
    std::wstring extensionsDir_;

    SelfEvolution();
    ~SelfEvolution();

    bool isPathInsideRoot(const std::wstring& targetPath);

public:
    static SelfEvolution& getInstance();

    // Codebase inspection & mutation strictly locked to 'Scratch se' root
    bool readCodeFile(const std::wstring& relativePath, std::string& outContent);
    bool writeCodeFile(const std::wstring& relativePath, const std::string& content);
    bool editCodeFile(const std::wstring& relativePath, const std::string& targetBlock, const std::string& replacementBlock);

    // Native execution of custom-synthesized scripts
    EvolutionResult executeScript(const std::wstring& relativePath, const std::vector<std::string>& args = {});

    // Agentic Self-Evolution Loop:
    // If a task cannot be performed, writes a custom script inside 'extensions/', runs it, and returns the result.
    EvolutionResult autonomouslySolveTask(const std::string& taskDescription);
};

} // namespace RCher

#endif // RCHER_SELF_EVOLUTION_HPP
