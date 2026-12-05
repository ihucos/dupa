"""MCP server for the taxonomy in ./taxonomy.

The taxonomy is a tree of directories. Every node is a directory and its
article is <node>/article.md. Both this server and the Flask viewer
(`dupa/serve.py`) use the same lazy-generation logic from `dupa/taxonomy.py`:
opening a node's children grows missing child directories, and reading an
article generates it on first access.

Tools:
    list_children(path="")  List the paths of a node's direct children.
    read_article(path)      Read a node's Markdown article as a string.

Run over stdio (the default) from the project environment:

    uv run taxonomy-mcp         # or: uv run python -m dupa

Point it at another taxonomy with TAXONOMY_ROOT=/path/to/taxonomy. Set
TAXONOMY_HOST_URL for the OpenRouter HTTP-Referer header (default:
http://localhost).
"""
from __future__ import annotations

import os
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from dupa import taxonomy

ROOT = Path(taxonomy.ROOT).resolve()
HOST_URL = os.environ.get("TAXONOMY_HOST_URL", "http://localhost")

server = MCPServer(
    "taxonomy",
    version="0.1.0",
    instructions=(
        "Browse a taxonomy of knowledge. Start with list_children() at the "
        "root, then pass a returned path to list_children() to go deeper, or "
        "to read_article() to read that node's article. Like the web viewer, "
        "both tools grow missing content lazily: list_children() may create "
        "child nodes, and read_article() may generate the article on first "
        "access. Generation can take a while."
    ),
)


def _normalise(path: str) -> str:
    """Validate a taxonomy path and return it in canonical form.

    Root is "" (also accepted as "/"). Other paths are relative, use "/"
    separators, and have no leading or trailing slash. Absolute paths and
    "."/".." segments are rejected outright; the resolved-path check below is
    a second line of defence against symlinks escaping the taxonomy root.
    """
    if not isinstance(path, str):
        raise ToolError("path must be a string")

    path = path.strip()
    if path in ("", "/"):
        return ""

    if "\x00" in path:
        raise ToolError("path must not contain NUL bytes")
    if path.startswith("/"):
        raise ToolError(
            f"invalid path {path!r}: use a taxonomy-relative path without a "
            "leading slash"
        )

    path = path.rstrip("/")
    parts = path.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ToolError(
            f"invalid path {path!r}: empty, '.' and '..' path segments are "
            "not allowed"
        )
    return "/".join(parts)


def _node(path: str) -> tuple[str, Path]:
    """Resolve a taxonomy path to an existing node directory."""
    rel = _normalise(path)
    node = (ROOT / rel).resolve() if rel else ROOT

    if node != ROOT and ROOT not in node.parents:
        raise ToolError(f"invalid path {path!r}: outside the taxonomy")
    if not node.is_dir():
        raise ToolError(f"node not found: {path!r}")

    return rel, node


def _article(node: Path) -> Path | None:
    """Return a node's article path if it is a regular file inside the root."""
    article = Path(taxonomy.article_path(str(node))).resolve()
    if article != ROOT and ROOT not in article.parents:
        return None  # symlink pointing outside the taxonomy
    return article if article.is_file() else None


@server.tool()
def list_children(path: str = "") -> list[str]:
    """List the direct children of a taxonomy node, growing them if needed.

    Args:
        path: Taxonomy-relative node path. Omit or pass "" for the root, e.g.
            "Computing and Information/Programming Languages".

    Like the web viewer, an empty non-root node gets generated child
    directories on first access. This can take a while. Returns a
    case-insensitively sorted list of taxonomy-relative child paths, each
    usable with list_children() or read_article().
    """
    rel, node = _node(path)

    # Same lazy-loading policy as the web tree: ensure article stub + children.
    taxonomy.ensure_tree_node(str(node), rel, HOST_URL)

    children = []
    try:
        names = [
            name
            for name in os.listdir(node)
            if not name.startswith(".")
            and (node / name).is_dir()
        ]
    except OSError as exc:
        raise ToolError(f"cannot list node {path!r}: {exc.strerror}") from exc

    for name in sorted(names, key=str.casefold):
        child = (node / name).resolve()
        if child != ROOT and ROOT not in child.parents:
            continue  # symlink pointing outside the taxonomy
        children.append(f"{rel}/{name}" if rel else name)

    return children


@server.tool()
def read_article(path: str) -> str:
    """Read the Markdown article for a taxonomy node, generating it if needed.

    Args:
        path: Taxonomy-relative node path, e.g.
            "Humanities/Philosophy/Epistemology". Use list_children() to
            discover paths.

    Like the web viewer, a missing or empty article is generated on first
    access and cached in article.md. This can take a while. Returns the article
    as Markdown.
    """
    rel, node = _node(path)
    if not rel:
        raise ToolError("the taxonomy root has no article; use list_children()")

    try:
        text = taxonomy.ensure_article(str(node), rel, HOST_URL)
    except Exception as exc:
        raise ToolError(f"article generation failed for {rel!r}: {exc}") from exc

    text = text.lstrip("\ufeff")
    if not text.strip():
        return f"The article for {rel!r} is empty (not generated yet)."
    return text


def main() -> None:
    """Run the server over stdio (the default transport)."""
    server.run()


if __name__ == "__main__":
    main()
