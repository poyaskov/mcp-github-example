"""
A minimal agent: connects to the GitHub MCP server, gets its tool list,
and hands that list to Claude in a standard tool-use loop.

Requires:
    pip install mcp anthropic --break-system-packages

Env vars:
    ANTHROPIC_API_KEY - your Anthropic API key
    GITHUB_TOKEN      - passed through to the MCP server subprocess

Usage:
    python agent.py "List open issues in anthropics/anthropic-sdk-python"
"""

import asyncio
import os
import sys

from anthropic import Anthropic
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

MODEL = "claude-sonnet-4-6"


def mcp_tool_to_anthropic_format(tool) -> dict:
    """Convert an MCP tool definition into the shape Claude's API expects."""
    return {
        "name": tool.name,
        "description": tool.description or "",
        "input_schema": tool.inputSchema,
    }


async def run_agent(user_prompt: str):
    anthropic = Anthropic()

    # Spawn the MCP server as a subprocess and connect over stdio.
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["github_mcp_server.py"],
        env={"GITHUB_TOKEN": os.environ.get("GITHUB_TOKEN", "")},
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # Ask the MCP server what tools it exposes.
            tools_result = await session.list_tools()
            claude_tools = [mcp_tool_to_anthropic_format(t) for t in tools_result.tools]

            messages = [{"role": "user", "content": user_prompt}]

            # Agent loop: keep going until Claude stops asking for tool calls.
            while True:
                response = anthropic.messages.create(
                    model=MODEL,
                    max_tokens=1024,
                    tools=claude_tools,
                    messages=messages,
                )

                messages.append({"role": "assistant", "content": response.content})

                if response.stop_reason != "tool_use":
                    # Model is done - print final text and exit.
                    for block in response.content:
                        if block.type == "text":
                            print(block.text)
                    break

                # Execute every requested tool call via the MCP server.
                tool_results = []
                for block in response.content:
                    if block.type != "tool_use":
                        continue

                    print(f"[agent] calling tool: {block.name}({block.input})")
                    result = await session.call_tool(block.name, block.input)
                    result_text = "\n".join(
                        c.text for c in result.content if hasattr(c, "text")
                    )

                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result_text,
                        }
                    )

                messages.append({"role": "user", "content": tool_results})


if __name__ == "__main__":
    prompt = " ".join(sys.argv[1:]) or "Get repo info for anthropics/anthropic-sdk-python"
    asyncio.run(run_agent(prompt))
