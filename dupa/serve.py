"""Minimal browse server for the taxonomy.

Every node is a directory. Each node has its own article.md, and may also have
child directories (subtopics) that grow lazily. Browsing happens through a
lazy-loading jsTree; clicking a node opens its article in a modal, while the
tree arrow expands its children.

Run it from the project environment:

    export OPENROUTER_API_KEY=...
    uv run taxonomy-serve       # http://127.0.0.1:5000
    uv run python -m dupa.serve # equivalent
"""

from __future__ import annotations

import html
import json
import os
import sys
import urllib.parse

from flask import (
    Flask,
    Response,
    abort,
    current_app,
    redirect,
    render_template,
    request,
)

from dupa.config import Config
from dupa.errors import InvalidPath, NodeNotFound
from dupa.markdown import Markdown
from dupa.taxonomy import Node, Taxonomy

MARKER = "<!--ARTICLE--><!--/ARTICLE-->"


def _dir_node(rel: str, name: str) -> dict:
    """jsTree node for a child concept.

    Nodes carry no icon: the disclosure arrow on the left is the only chrome,
    and clicking it expands the node. Clicking the name opens that node's own
    article in the modal (see tree.js), so the article and the children are
    separately reachable.
    """
    node_path = f"{rel}/{name}" if rel else name
    return {
        "id": urllib.parse.quote(node_path, safe="/"),
        "text": name,
        "type": "node",
        "children": True,  # lazily fetched; emptiness is decided by the server
    }


def crumbs(segments: list[str]) -> str:
    """Breadcrumb HTML for a list of path segments."""
    if not segments:
        return ""
    links = ['<a href="/">taxonomy</a>']
    trail = []
    for segment in segments:
        trail.append(html.escape(segment))
        links.append(f'<a href="/{"/".join(trail)}/">{html.escape(segment)}</a>')
    return " / ".join(links)


def _page_shell(title: str, crumbs_html: str, raw_href: str) -> tuple[str, str]:
    """Render the article page, split around the streamed body placeholder."""
    shell = render_template(
        "article.html",
        title=title,
        crumbs_html=crumbs_html,
        article=MARKER,
        raw_href=raw_href,
    )
    head, tail = shell.split(MARKER, 1)
    return head, tail


def stream_article(taxonomy: Taxonomy, node: Node):
    """Render an article, streaming Markdown converted to HTML as it arrives.

    With ?fragment=1 only the article HTML fragment is streamed (used by the
    tree-view modal to render progressively); otherwise a full page is returned.
    """
    if request.args.get("fragment"):
        head, tail = "", ""
    else:
        segments = [part for part in node.rel.split("/") if part]
        head, tail = _page_shell(
            node.name or "taxonomy",
            crumbs(segments[:-1]),
            urllib.parse.quote(request.path) + "?raw=1",
        )
    host_url = request.host_url  # must be read inside the request context

    def body():
        yield head
        try:
            yield from Markdown.stream(taxonomy.ensure_article_stream(node, host_url))
        except Exception as exc:  # surface the failure, don't truncate silently
            current_app.logger.warning(
                "article generation failed for %r: %s", node.rel, exc
            )
            name = html.escape(type(exc).__name__)
            message = html.escape(str(exc))
            yield f"<p>[generation failed: {name}: {message}]</p>"
        yield tail

    return Response(
        body(),
        mimetype="text/html; charset=utf-8",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


def create_app(taxonomy: Taxonomy | None = None) -> Flask:
    """Build the Flask application around a taxonomy instance."""
    taxonomy = taxonomy or Taxonomy()
    app = Flask(
        __name__,
        template_folder=str(taxonomy.config.templates),
        static_folder=str(taxonomy.config.static),
    )
    app.extensions["taxonomy"] = taxonomy

    @app.route("/api/tree")
    def api_tree():
        """JSON listing of one node's child directories, in jsTree's lazy shape.

        Query: ?path=relative/path (empty/omitted = root). Empty nodes grow
        child concept directories on first access, matching the tree view.
        """
        rel = (request.args.get("path") or "").strip("/")
        try:
            node = taxonomy.resolve(rel)
        except (InvalidPath, NodeNotFound):
            abort(404)

        taxonomy.ensure_tree_node(node, request.host_url)

        names = sorted(taxonomy.child_names(node), key=str.lower)
        nodes = [_dir_node(node.rel, name) for name in names]
        return app.response_class(json.dumps(nodes), mimetype="application/json")

    @app.route("/")
    def tree_view():
        return render_template("tree.html")

    @app.route("/<path:rel>")
    def browse(rel: str):
        """Serve a node's article, streaming Markdown rendered to HTML.

        Both "/Some/Node" and "/Some/Node/" resolve to the same article, so a
        link is valid whether or not it carries a trailing slash.
        """
        rel = rel.strip("/")
        if not rel:
            return redirect("/", code=302)
        try:
            node = taxonomy.resolve(rel)
        except (InvalidPath, NodeNotFound):
            abort(404)

        if request.args.get("raw"):
            path = taxonomy.article_path(node)
            if not path.is_file():
                return Response("", mimetype="text/markdown; charset=utf-8")
            return Response(
                path.read_text(encoding="utf-8"),
                mimetype="text/markdown; charset=utf-8",
            )
        return stream_article(taxonomy, node)

    return app


def main() -> None:
    config = Config.from_env()
    if not config.root.is_dir():
        sys.exit(f"missing taxonomy directory: {config.root}")
    port = int(os.environ.get("PORT", "5000"))
    create_app(Taxonomy(config)).run(
        host="127.0.0.1", port=port, debug=False, threaded=True
    )


if __name__ == "__main__":
    main()
