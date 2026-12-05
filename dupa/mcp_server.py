"""MCP server for the taxonomy.

The taxonomy is a tree of directories. Every node is a directory and its
article is ``<node>/article.md``. Both this server and the Flask viewer use the
same :class:`dupa.taxonomy.Taxonomy` core, so lazy growth and generation behave
identically in both interfaces.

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

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from dupa import __version__
from dupa.errors import InvalidPath, NodeNotFound, TaxonomyError
from dupa.taxonomy import Taxonomy


def create_server(taxonomy: Taxonomy | None = None) -> MCPServer:
    """Build an MCP server around a taxonomy instance."""
    taxonomy = taxonomy or Taxonomy()
    host_url = taxonomy.config.host_url

    server = MCPServer(
        "taxonomy",
        version=__version__,
        instructions=(
            "Browse a taxonomy of knowledge with two tools: list_children() and "
            "read_article(). Start with list_children() at the root, then pass a "
            "returned path to list_children() to go deeper, or to "
            "read_article() to read that node's article.\n\n"
            "Be economical with calls. Every call can trigger a slow model "
            "generation, so do not breadth-first explore or list many siblings "
            "'just in case'. Work like a binary/depth-first search: go straight "
            "down the single most promising branch, reading a sibling's article "
            "or listing its children only when it plausibly leads to the answer. "
            "Aim for the shortest descent that answers the question, and stop as "
            "soon as you have what you need.\n\n"
            "Like the web viewer, both tools grow missing content lazily: "
            "list_children() may create child nodes, and read_article() may "
            "generate the article on first access. Generation can take a while."
        ),
    )

    def resolve(path: str):
        try:
            return taxonomy.resolve(path)
        except (InvalidPath, NodeNotFound) as exc:
            raise ToolError(str(exc)) from exc

    @server.tool()
    def list_children(path: str = "") -> list[str]:
        """List the direct children of a taxonomy node, growing them if needed.

        Args:
            path: Taxonomy-relative node path. Omit or pass "" for the root,
                e.g. "Computing and Information/Programming Languages".

        Like the web viewer, an empty non-root node gets generated child
        directories on first access. This can take a while. Returns a
        case-insensitively sorted list of taxonomy-relative child paths, each
        usable with list_children() or read_article().

        Be economical: each call can trigger a slow generation. Descend along
        the single most promising branch rather than listing many nodes "just
        in case" (binary/depth-first search, not breadth-first).
        """
        node = resolve(path)
        taxonomy.ensure_tree_node(node, host_url)

        try:
            names = taxonomy.child_names(node)
        except TaxonomyError as exc:
            raise ToolError(str(exc)) from exc

        rel = node.rel
        return [
            f"{rel}/{name}" if rel else name for name in sorted(names, key=str.casefold)
        ]

    @server.tool()
    def read_article(path: str) -> str:
        """Read the Markdown article for a taxonomy node, generating it if needed.

        Args:
            path: Taxonomy-relative node path, e.g.
                "Humanities/Philosophy/Epistemology". Use list_children() to
                discover paths.

        Like the web viewer, a missing or empty article is generated on first
        access and cached in article.md. This can take a while. Returns the
        article as Markdown.

        Be economical: each call can trigger a slow generation. Read only the
        article on the branch that plausibly answers the question, and stop as
        soon as you have what you need rather than reading many nodes.
        """
        node = resolve(path)
        if not node.rel:
            raise ToolError("the taxonomy root has no article; use list_children()")

        try:
            text = taxonomy.ensure_article(node, host_url)
        except Exception as exc:
            raise ToolError(
                f"article generation failed for {node.rel!r}: {exc}"
            ) from exc

        text = text.lstrip("\ufeff")
        if not text.strip():
            return f"The article for {node.rel!r} is empty (not generated yet)."
        return text

    return server


def main(taxonomy: Taxonomy | None = None) -> None:
    """Run the server over stdio (the default transport)."""
    create_server(taxonomy).run()


if __name__ == "__main__":
    main()
