# "Claude Code"- Style Coding Agent.
#
# Big picture:
#   1. Read the user's prompt from the command line (-p "...").
#   2. Send it to an LLM together with a list of tools (Read, Write, Bash) it may use.
#   3. If the model asks for tool calls, run them locally and send the results back.
#   4. Repeat until the model replies with plain text (no tool calls), then print it.
#
# The model never runs anything itself. It only *asks* us to run a tool;
# this program (the "harness") does the actual work and reports back.

from openai import OpenAI   # OpenRouter speaks the OpenAI Chat Completions API, so the OpenAI SDK works as the client
import subprocess           # runs shell commands for the Bash tool
import argparse             # parses command-line flags (-p)
import json                 # tool-call arguments arrive as a JSON string
import yaml                 # parses the YAML frontmatter at the top of each SKILL.md
import sys                  # sys.stderr, for progress logs
import os                   # environment variables, paths, directory listing

# Configuration comes from environment variables, so secrets never live in the code.
# os.getenv(name, default) returns the default when the variable is not set.
API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")
MODEL = os.getenv("OPENROUTER_MODEL", default="anthropic/claude-haiku-5.5")

# TODO 2: Write a substitute_args(body, args) function. It should replace the placeholders and return the new text.
#   Example: body = "Deploy to $0 in $1. Full: $ARGUMENTS", args = ["staging", "eu-west"]
#            returns -> "Deploy to staging in eu-west. Full: staging eu-west"
#   Start with $ARGUMENTS only: all arguments, separated by a single space.
#
# TODO 3: Add $N and $ARGUMENTS[N] support to the same function (both become args[N]).
#   Careful: "$ARGUMENTS[0]" also contains "$ARGUMENTS", and "$10" also contains "$1".
#
# TODO 4: If args[N] doesn't exist (no arguments given, or N is too large), substitute an empty string "".

def main():
    # Command-line interface: the program is run as `main.py -p "<prompt>"`.
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()   # args.p now holds the prompt string

    # Fail fast with a clear message instead of a confusing auth error from the API later.
    if not API_KEY:
        raise RuntimeError(
            "OPENROUTER_API_KEY is not set."
        )
    # max_retries: the SDK automatically retries failed requests (429 rate limits,
    # 5xx server errors, timeouts) with exponential backoff, up to 8 times.
    client = OpenAI(api_key=API_KEY, base_url=BASE_URL, max_retries=8)

    # --- Skills, level 1 of "progressive disclosure": advertise ---
    # Each skill lives in .claude/skills/<name>/SKILL.md and looks like this:
    #
    #   ---
    #   name: apple
    #   description: What this skill does
    #   ---
    #   The skill's instructions (the "body")...
    #
    # At startup we only tell the model each skill's name + description.
    # The full body stays on disk until the skill is actually used (level 2, below).
    # That keeps the system prompt short no matter how many skills exist.
    skills_dir = ".claude/skills"
    skill_lines = []

    if os.path.exists(skills_dir):
            skill_names = os.listdir(skills_dir)   # one subdirectory per skill
            for name in skill_names:
                skill_path = os.path.join(skills_dir, name, "SKILL.md")
                skill_text = open(skill_path).read()
                # split("---", 2) splits at most twice, giving 3 parts:
                #   [text before the first --- (empty), frontmatter, body]
                # so index 1 is the YAML frontmatter.
                front = skill_text.split("---", 2)[1]
                # YAML text -> dict, e.g. {"name": "apple", "description": "..."}.
                # safe_load only builds plain types (dict, list, str...), unlike yaml.load,
                # which can construct arbitrary Python objects from untrusted files.
                meta = yaml.safe_load(front)
                skill_lines.append(f"- {meta['name']}: {meta['description']}")
    skill_prompt = "You have access to the following skills:\n\n" + "\n".join(skill_lines)

    prompt = args.p
    # --- Skills, level 2: invoke ---
    # A prompt like "/apple staging eu-west" means "run the apple skill".
    # We then replace the prompt with that skill's body, so the model sees the
    # full instructions only when they're actually needed.
    if prompt.startswith("/"):
        # TODO 1: Split the prompt. The first part is skill_name, the rest form the skill_args list.
        #   "/apple staging eu-west" -> skill_name = "apple", skill_args = ["staging", "eu-west"]
        #   Don't crash when the prompt is just "/" (the list of parts is empty).
        # prompt[1:] drops the leading "/". split() with no argument splits on any
        # run of whitespace and never returns empty strings, so "".split() == [].
        skill_name = prompt[1:].split()[0] if prompt[1:].split() else ""
        skill_path = os.path.join(skills_dir, skill_name, "SKILL.md")
        # Unknown skill? Then the prompt goes to the model unchanged.
        if skill_name and os.path.isfile(skill_path):
            # TODO 5: Before sending the body to the model, run it through substitute_args(body, skill_args).
            # Index 2 of split("---", 2) is the body: everything after the closing ---.
            prompt = open(skill_path).read().split("---", 2)[2].strip()

    # The conversation history is the model's only memory. The API is stateless,
    # so every request re-sends the whole list. Message roles:
    #   system    - instructions for the model (here: the list of available skills)
    #   user      - what the human asked
    #   assistant - the model's replies (text and/or tool calls)
    #   tool      - results of the tools we ran on the model's behalf
    conv_history = [{"role": "user", "content": prompt}]
    if skill_lines:
        # The system message goes first, so insert it at index 0.
        conv_history.insert(0, {"role": "system", "content": skill_prompt})

    # Progress log. It goes to stderr so stdout contains only the final answer
    # (whoever runs us, e.g. the CodeCrafters tester, reads stdout).
    print("Haiku generating the response...", file=sys.stderr)

    # Agent loop: ask model -> run requested tools -> repeat until model answers without tool calls (a.k.a final response)
    while True:
        chat = client.chat.completions.create(
            model=MODEL,
            messages=conv_history,
            # Tool definitions. This is all the model knows about each tool:
            # its name, what it does, and a JSON Schema describing its parameters.
            # The schema tells the model which arguments to produce and in what shape.
            # They're sent with every request because the API remembers nothing between calls.
            tools=[
                {
                    "type": "function",
                    "function": {
                        "name": "Read",
                        "description": "Read and return the contents of a file",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "file_path": {
                                    "type": "string",
                                    "description": "The path to the file to read",
                                }
                            },
                            "required": ["file_path"],
                        },
                    },
                },
                {
                    "type": "function",
                    "function": {
                        "name": "Write",
                        "description": "Write content to a file",
                        "parameters": {
                            "type": "object",
                            "required": ["file_path", "content"],
                            "properties": {
                                "file_path": {
                                    "type": "string",
                                    "description": "The path of the file to write to"
                                },
                                "content": {
                                    "type": "string",
                                    "description": "The content to write to the file"
                                }
                            }
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "Bash",
                        "description": "Execute a shell command",
                        "parameters": {
                            "type": "object",
                            "required": ["command"],
                            "properties": {
                                "command": {
                                    "type": "string",
                                    "description": "The command to execute"
                            }
                        }
                        }
                    }

                },
            ],
        )
        # Defensive check: with an empty `choices` list, choices[0] below would crash.
        # (`not chat.choices` alone already covers both None and an empty list.)
        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")

        model_response = chat.choices[0].message
        # Save the assistant turn in history, *including* its tool_calls.
        # The API requires every "tool" message to come after the assistant message
        # that requested it, so this must be appended before the tool results.
        # model_dump() converts the SDK's pydantic object into a plain dict.
        conv_history.append(model_response.model_dump())

        if model_response.tool_calls:
            # The model can request several tools in one turn. Run each one and
            # append one "tool" message per call.
            for tool_call in model_response.tool_calls:
                # Arguments arrive as a JSON *string*, e.g. '{"file_path": "a.txt"}'.
                tool_args = json.loads(tool_call.function.arguments)

                if tool_call.function.name == "Read":
                    # Note: errors (e.g. a missing file) aren't caught here, so they crash
                    # the whole program instead of being reported back to the model.
                    tool_content = open(tool_args["file_path"]).read()
                    # tool_call_id links this result to the exact request it answers.
                    conv_history.append({"role": "tool", "tool_call_id": tool_call.id, "content": tool_content})

                elif tool_call.function.name == "Write":
                    # Mode "w" creates the file, or overwrites it if it already exists.
                    open(tool_args["file_path"], "w").write(tool_args["content"])
                    # Every tool call needs a result, so send a short confirmation.
                    tool_content = "File written"
                    conv_history.append({"role": "tool", "tool_call_id": tool_call.id, "content": tool_content})

                elif tool_call.function.name == "Bash":
                    # shell=True: run the string through the shell, so pipes, && and globs work.
                    # capture_output=True: collect stdout/stderr instead of printing them.
                    # text=True: return str instead of bytes.
                    # Note: no sandbox and no timeout. The model can run any command on this machine.
                    tool_result = subprocess.run(tool_args["command"], shell=True, capture_output=True, text=True)
                    # Include stderr so the model sees error messages and can fix its command.
                    tool_content = tool_result.stdout + tool_result.stderr
                    # Commands like `mkdir` print nothing. Send a placeholder so the
                    # model doesn't get an empty result and wonder what happened.
                    if not tool_content:
                        tool_content = "Command executed successfully"
                    conv_history.append({"role": "tool", "tool_call_id": tool_call.id, "content": tool_content})
        else:
            # No tool calls means the model is done: print its final answer to stdout and stop.
            print(model_response.content)
            break

# Run main() only when this file is executed directly, not when it's imported.
if __name__ == "__main__":
    main()
