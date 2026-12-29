# codeagen

A minimal coding agent harness written from scratch in Python: an LLM loop wired to shell, file, git, and web-search tools, with skill discovery, todo tracking, and terminal context injection.

![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

> **Warning:** `bash` executes real shell commands with your user permissions and there is no sandbox or permission prompt yet. Run `codeagen` in a repository or directory where the model is allowed to modify files and run commands. Commit or back up your work before starting a session.

## Features

- **Tool-calling agent loop** — sends user messages to an LLM, executes returned tool calls, feeds results back, and repeats until the model stops calling tools.
- **Eight built-in tools** — shell commands, file read/write/exact-replace, git status, web search with source URLs, todo lists, and skill loading.
- **Late context injection** — appends a lightweight `<env>` / `<todos>` / `<system-reminder>` block to each request without mutating message history, so the earlier prompt prefix stays prompt-cache friendly.
- **Git change tracking** — hashes working-tree changes on each turn and tells the model which files changed since the last turn so it re-reads them before editing.
- **Todo-driven progress** — the model keeps a single `in_progress` plan item whose label drives the spinner; the current plan is re-injected every turn.
- **Skill discovery** — reads `SKILL.md` files with YAML frontmatter from project and user skill directories and exposes them through a `read_skill` tool.
- **Rich terminal UI** — markdown rendering, collapsible-style tool panels, live spinners, and per-turn token usage summaries.

## Project layout

All source files live in the top-level `codeagen/` directory (flat layout, absolute imports, no relative imports).

| File | Responsibility |
| --- | --- |
| `agent.py` | CLI entry point (`main()`), optional target-directory argument, and the outer/inner agent loops |
| `llm.py` | OpenAI client, system prompt assembly, and chat completion calls with usage accounting |
| `tools.py` | Tool implementations (`bash`, file tools, `git_status`, `web_search`), JSON schemas, and safe dispatch |
| `context.py` | Builds the per-turn late-injection block (time, branch, todos, changed files) |
| `todo.py` | In-memory todo list, single-`in_progress` validation, schema, and spinner label |
| `skills.py` | Scans skill directories, parses `SKILL.md` frontmatter, and reads skill bodies |
| `config.py` | Loads `.env` / environment variables (`BASE_URL`, `API_KEY`, `MODEL`) with validation |
| `ui.py` | Terminal rendering and token accounting via Rich |

## How a turn works

1. `ui.ask()` reads user input. `Ctrl-D` or `Ctrl-C` at the prompt exits cleanly and prints total token usage.
2. The user message is appended to `messages`.
3. An inner loop calls `reminder()` to build an injection message (current time, git branch, `<todos>`, and files modified since the previous turn).
4. `call_llm(messages + [injection])` sends the request. The injection is not stored in `messages` — only the model's reply is appended.
5. Any `tool_calls` are executed via `execute()`, and each result is appended as a `tool` message. Tool exceptions are caught and returned to the model as error strings so it can retry.
6. When the model responds with no tool calls, control returns to `ui.ask()`.

## Requirements

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (or an isolated Python 3.11+ virtual environment)
- An OpenAI-compatible API key
- Git (used for `git_status` and late context injection; works outside a git repo with reduced context)

## Installation and usage

### Option 1: Install as a CLI (`codeagen`)

From the repository root:

```bash
git clone https://github.com/mehul-anand/codeagen.git
cd codeagen
uv tool install .
```

`uv tool install .` installs an isolated `codeagen` executable (usually in `~/.local/bin`; run `uv tool update-shell` if that directory is not on your `PATH`). Because `codeagen` installs flat top-level modules, always install it into its own isolated environment (`uv tool install`) rather than into a shared Python environment. If you edit the source and reinstall locally, use `uv tool install --force --no-cache .` so uv rebuilds instead of reusing its cached wheel.

Configure credentials for the installed CLI:

```bash
mkdir -p ~/.config/codeagen
cp .env.example ~/.config/codeagen/.env
# Edit ~/.config/codeagen/.env and set API_KEY
```

Run from anywhere:

```bash
cd /path/to/your/project
codeagen              # start in the current directory
codeagen .            # same thing (explicit path)
codeagen /path/to/other/project
```

### Option 2: Run from source

```bash
git clone https://github.com/mehul-anand/codeagen.git
cd codeagen
uv sync
cp .env.example .env
# Edit .env and set API_KEY
```

Then run from inside the inner `codeagen/` package directory:

```bash
cd codeagen
uv run agent.py
```

You can also pass an optional starting directory:

```bash
uv run agent.py /path/to/your/project
```

## Configuration

`config.py` reads environment variables first, then `.env` files (loaded with `python-dotenv`, without overriding existing environment variables):

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `API_KEY` | Yes | — | API key for the chat completions and web search endpoints |
| `BASE_URL` | No | `https://api.openai.com/v1` | OpenAI-compatible API base URL |
| `MODEL` | No | `gpt-6-luna` | Model name used for both chat completions and web search |

Lookup order for `.env`:

1. Standard `load_dotenv()` search (walks up from `config.py`, which finds the repo `.env` when running from source).
2. `.env` next to the package directory (`config.py`'s parent directory).
3. `~/.config/codeagen/.env` (recommended location for `uv tool install`).

If `API_KEY` is still missing after loading, the program exits immediately with a one-line error instead of a traceback.

### Provider compatibility

- Chat calls use Chat Completions (`client.chat.completions.create`) with `reasoning_effort="none"`. If your provider/model rejects `reasoning_effort`, remove that parameter in `llm.py`.
- `web_search` uses the OpenAI **Responses API** (`client.responses.create` with the `web_search` tool and `tool_choice="required"`), not a custom search API. On non-OpenAI base URLs that lack Responses API `web_search`, `web_search` will return an error string to the model while the other tools continue to work.

## Tools

| Tool | Arguments | Notes |
| --- | --- | --- |
| `bash` | `command` | Runs via `shell=True` with combined stdout/stderr; killed after 60s timeout |
| `read_file` | `path` | Reads full file contents as text |
| `write_file` | `path`, `content` | Creates or overwrites a file |
| `str_replace` | `path`, `old_str`, `new_str`, `allow_multi_edit` | Exact string replacement; fails if `old_str` appears multiple times unless `allow_multi_edit=true` |
| `git_status` | — | Runs `git status --short --branch` from the repository root |
| `web_search` | `query` | Read-only web search returning a text answer plus deduplicated source URLs |
| `write_todos` | `todos` | Replaces the full plan list; rejects more than one `in_progress` item |
| `read_skill` | `name` | Returns the full `SKILL.md` content for a discovered skill |

## Skills

`skills.py` scans two directories for `<skill-name>/SKILL.md` files:

- `<current-working-directory>/.agents/skills/` (project-local skills)
- `~/.agents/skills/` (user-level skills)

Each `SKILL.md` needs YAML frontmatter with `name` and `description`:

```markdown
---
name: my-skill
description: When to use this skill and what it does.
---

Step-by-step instructions the model reads via read_skill.
```

Discovered skills are listed by name and description in the system prompt. When a task matches a skill, the model calls `read_skill` to load the full instructions and treats them as a contract. The skill list is scanned once at startup.

## Roadmap

- [x] Environment and basic wiring
- [x] Basic agent tools
- [x] Agent UI
- [x] Persistent agent loop
- [x] Skill discovery
- [x] Todos
- [ ] Prompts
- [ ] More tools
- [ ] UI/UX improvements
- [ ] Agent loop guard (detect repeated tool errors / no-progress loops; ask user for input or switch strategy instead of spinning)
- [ ] Sandbox and permissions
- [ ] Compaction
- [ ] Subagents

## License

[MIT](LICENSE)
