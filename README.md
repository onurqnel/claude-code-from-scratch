[![progress-banner](https://backend.codecrafters.io/progress/claude-code/045c15ec-9b0b-4dbb-9d2c-c3ed45b16f86)](https://app.codecrafters.io/users/onurqnel?r=2qF)

# Claude Code, built from scratch in Python

My implementation of the CodeCrafters
["Build Your own Claude Code"](https://codecrafters.io/challenges/claude-code)
challenge.

Claude Code is a terminal-based AI coding assistant: an LLM that understands
code and completes programming tasks by calling tools. The goal of this project
is to build one myself, capable of reading and editing files, running commands,
and iterating until a task is done, without using an agent framework.

## Why I'm building it

AI agents that act on a codebase (Claude Code, Cursor, Copilot's agent mode)
are quickly becoming part of everyday development. I wanted to understand what
is actually happening inside them: how a model "reads" a file, how a JSON
schema turns into a real action, and how an agent decides it is finished.
Building the core loop by hand is the most direct way to find out.

## What it does today

```sh
./your_program.sh -p "Read README.md"
```

1. Sends the prompt to an LLM through the OpenRouter chat completions API
   (using the OpenAI-compatible client).
2. Advertises a `Read` tool to the model as a JSON function schema.
3. If the model asks to call the tool, decodes the JSON arguments, reads the
   requested file and prints its contents. Otherwise it prints the model's
   plain-text reply.

The code is a single file: [app/main.py](app/main.py).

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

## Running it locally

Requirements: [uv](https://docs.astral.sh/uv/), Python 3.14 or newer, and an
[OpenRouter API key](https://openrouter.ai/keys).

```sh
# keep the key in a git-ignored .env file (loaded by your_program.sh)
echo 'OPENROUTER_API_KEY=sk-or-...' > .env

./your_program.sh -p "Read README.md"
```

Optional environment variables:

| Variable | Default |
|---|---|
| `OPENROUTER_BASE_URL` | `https://openrouter.ai/api/v1` |
| `OPENROUTER_MODEL` | `anthropic/claude-haiku-5.5` |

To run the CodeCrafters tests and submit: `codecrafters test` /
`codecrafters submit`. CodeCrafters provides its own API key during those runs.
