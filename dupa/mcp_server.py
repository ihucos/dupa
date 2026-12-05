"""MCP server for the taxonomy over stdio: `uv run taxonomy-mcp`."""

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from dupa import core

server = MCPServer(
    "taxonomy",
    instructions=(
        "Browse a taxonomy of knowledge. Call list_children() for the root, then "
        "pass returned paths to list_children() or read_article(). Every call may "
        "trigger slow generation, so search depth-first: follow only the most "
        "promising branch and stop as soon as you have the answer."
    ),
)


@server.tool()
def list_children(path: str = "") -> list[str]:
    """List a node's child paths ("" is the root). Empty nodes grow children first."""
    try:
        return core.list_children(path)
    except Exception as exc:
        raise ToolError(str(exc)) from exc


@server.tool()
def read_article(path: str) -> str:
    """Read a node's Markdown article, generating it on first read."""
    try:
        return "".join(core.article(path))
    except Exception as exc:
        raise ToolError(str(exc)) from exc


def main():
    server.run()


if __name__ == "__main__":
    main()
