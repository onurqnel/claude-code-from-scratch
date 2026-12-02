[![progress-banner](https://backend.codecrafters.io/progress/claude-code/045c15ec-9b0b-4dbb-9d2c-c3ed45b16f86)](https://app.codecrafters.io/users/onurqnel?r=2qF)

# Claude Code, built from scratch in Python

My implementation of the CodeCrafters
["Build Your own Claude Code"](https://codecrafters.io/challenges/claude-code)
challenge.

The goal of this project is to build one myself, capable of reading and editing files, running commands, and iterating until a task is done, without using an agent framework.

## Why I'm building it

AI agents that act on a codebase are quickly becoming part of everyday development. I wanted to understand what is actually happening inside them: how a model "reads" a file, how a JSON schema turns into a real action, and how an agent decides it is finished. Building the core loop by hand is the most direct way to find out.

## Progress

The challenge is split into stages. Checked items are done.

- [x] Communicate with the LLM
- [x] Advertise the read tool
- [x] Execute the read tool
- [ ] Implement the agent loop
- [ ] Implement the write tool
- [ ] Implement the bash tool
- [ ] Skills (advertise, invoke, arguments, stacking, bundled scripts,
      model-selected skills, subagents)
- [ ] Language Server Protocol (LSP tool, finding implementations and callers,
      keeping analysis current, repairing edits with diagnostics)

## What I'm learning along the way

- Talking to LLMs over a REST API
- How tool calling works under the hood: JSON schema in, `tool_calls` out,
  arguments arriving as a JSON *string* that has to be decoded
- The agent loop: let the model think, act, and observe the result, then repeat
- Executing file edits and system commands safely
- Managing conversation history and the context window
- Later stages: Model Context Protocol, LSP servers for better code
  understanding, and structuring a growing codebase so new features don't
  cause regressions