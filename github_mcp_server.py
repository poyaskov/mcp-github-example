"""
Minimal MCP server that exposes a few GitHub operations as tools.

Requires:
    pip install mcp requests --break-system-packages

Env vars:
    GITHUB_TOKEN - a personal access token with repo scope

Run standalone for a quick smoke test:
    python github_mcp_server.py
(it will just idle waiting for a client on stdio - use agent.py to talk to it)
"""

import os
import requests
from mcp.server.fastmcp import FastMCP

GITHUB_API = "https://api.github.com"
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")

HEADERS = {
    "Authorization": f"Bearer {GITHUB_TOKEN}",
    "Accept": "application/vnd.github+json",
}

# The name here ("github") is what shows up to the MCP client.
mcp = FastMCP("github")


@mcp.tool()
def list_issues(owner: str, repo: str, state: str = "open") -> str:
    """
    List issues for a GitHub repository.

    Args:
        owner: repository owner, e.g. "anthropics"
        repo: repository name, e.g. "anthropic-sdk-python"
        state: "open", "closed", or "all"
    """
    url = f"{GITHUB_API}/repos/{owner}/{repo}/issues"
    resp = requests.get(url, headers=HEADERS, params={"state": state}, timeout=30)
    resp.raise_for_status()
    issues = resp.json()

    if not issues:
        return f"No {state} issues found for {owner}/{repo}."

    lines = [f"#{i['number']}: {i['title']} (by {i['user']['login']})" for i in issues]
    return "\n".join(lines)


@mcp.tool()
def create_issue(owner: str, repo: str, title: str, body: str = "") -> str:
    """
    Create a new issue in a GitHub repository.

    Args:
        owner: repository owner
        repo: repository name
        title: issue title
        body: issue description (optional)
    """
    url = f"{GITHUB_API}/repos/{owner}/{repo}/issues"
    resp = requests.post(url, headers=HEADERS, json={"title": title, "body": body}, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    return f"Created issue #{data['number']}: {data['html_url']}"


@mcp.tool()
def get_repo_info(owner: str, repo: str) -> str:
    """
    Get basic metadata about a GitHub repository (stars, forks, description).

    Args:
        owner: repository owner
        repo: repository name
    """
    url = f"{GITHUB_API}/repos/{owner}/{repo}"
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    return (
        f"{data['full_name']}: {data.get('description', 'no description')}\n"
        f"Stars: {data['stargazers_count']} | Forks: {data['forks_count']} | "
        f"Open issues: {data['open_issues_count']}"
    )


if __name__ == "__main__":
    # stdio transport - the agent will spawn this script as a subprocess
    mcp.run(transport="stdio")
