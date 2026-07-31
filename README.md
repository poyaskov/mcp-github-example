# GitHub MCP Server + Agent Example

Two files:

- **`github_mcp_server.py`** — an MCP server that wraps the GitHub REST API and
  exposes three tools: `list_issues`, `create_issue`, `get_repo_info`.
- **`agent.py`** — a small agent that spawns the MCP server as a subprocess,
  asks it what tools are available, and runs a standard Claude tool-use loop:
  send prompt → Claude requests a tool → agent calls it via MCP → feeds the
  result back → repeat until Claude gives a final answer.

## Setup

```bash
pip install mcp anthropic requests --break-system-packages

export ANTHROPIC_API_KEY="sk-ant-..."
export GITHUB_TOKEN="ghp_..."   # personal access token, repo scope
```

## Run

```bash
python agent.py "List open issues in anthropics/anthropic-sdk-python"
python agent.py "Get repo info for torvalds/linux"
python agent.py "Create an issue in my-org/my-repo titled 'Bug: login fails' with body 'Steps to reproduce...'"
```

## How the pieces connect

```
agent.py                          github_mcp_server.py
  │  spawns subprocess, stdio ─────►  FastMCP("github")
  │                                     ├─ list_issues
  │◄──── list_tools() ──────────────── ├─ create_issue
  │                                     └─ get_repo_info
  │
  │  Claude decides to call list_issues(owner="...", repo="...")
  │
  │  session.call_tool("list_issues", {...}) ─────►  runs the function,
  │                                                    hits GitHub API
  │◄──── result text ─────────────────────────────────┘
  │
  │  feeds result back to Claude as a tool_result message
  │  Claude either calls another tool or gives a final text answer
```

## Extending this

- Add more tools to `github_mcp_server.py` (e.g. `create_pull_request`,
  `add_comment`, `search_code`) — the agent picks them up automatically via
  `list_tools()`, no changes needed on the agent side.
- Swap `stdio_client` for an HTTP/SSE-based MCP transport if you want the
  server to run remotely instead of as a local subprocess.
- Add a system prompt to `agent.py` to constrain what the agent should/shouldn't
  do (e.g. "never delete issues", "always confirm before creating one").
