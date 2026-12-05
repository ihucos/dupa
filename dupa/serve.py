"""Minimal browse server for ./taxonomy.

Every node is a directory. Each node has its own article.md, and may also have
child directories (subtopics) that grow lazily. Browsing happens through a
lazy-loading jsTree; clicking a node opens its article in a modal, while the
tree arrow expands its children.

Empty nodes grow child nodes on first expansion, and empty article.md files are
generated (streamed from OpenRouter) and cached on disk. Legacy loose .md
article nodes are no longer part of the tree model.

Run it from the project environment:

    export OPENROUTER_API_KEY=...
    uv run taxonomy-serve       # http://127.0.0.1:5000
    uv run python -m dupa.serve # equivalent
"""
import html
import json
import os
import re
import sys
import urllib.parse

from flask import Flask, Response, abort, redirect, render_template, request

from dupa.taxonomy import (
    ROOT,
    article_path,
    ensure_article_stream,
    ensure_tree_node,
    visible_dirs,
)

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = int(os.environ.get("PORT", "5000"))

# Pages live in templates/ and static assets in assets/. Prompt rendering and
# all lazy generation now live in the shared dupa/taxonomy.py module.
app = Flask(
    __name__,
    template_folder=os.path.join(BASE, "templates"),
    static_folder=os.path.join(BASE, "assets"),
)

# --------------------------------------------------------------------- views
def safe_join(rel):
    """Resolve a relative URL path inside ROOT, or None.

    Both sides are realpath'd: ROOT itself may sit under a symlinked directory
    (on macOS /tmp is a link to /private/tmp), and comparing a resolved path
    against an unresolved root would reject every request.
    """
    rel = rel.strip("/")
    root = os.path.realpath(ROOT)
    abspath = os.path.realpath(os.path.join(root, rel))
    if abspath != root and not abspath.startswith(root + os.sep):
        return None
    return abspath


def _dir_node(rel, name):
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


@app.route("/api/tree")
def api_tree():
    """JSON listing of one node's child directories, in jsTree's lazy-load shape.

    Query: ?path=relative/path (empty/omitted = root). Empty nodes grow child
    concept directories on first access, matching the tree view.
    """
    rel = (request.args.get("path") or "").strip("/")
    abspath = safe_join(rel)
    if abspath is None or not os.path.isdir(abspath):
        abort(404)
    ensure_tree_node(abspath, rel, request.host_url)

    dirs = sorted(visible_dirs(abspath), key=str.lower)
    nodes = [_dir_node(rel, d) for d in dirs]
    return app.response_class(json.dumps(nodes), mimetype="application/json")


@app.route("/")
def tree_view():
    return render_template("tree.html")


def crumbs(segments):
    """Breadcrumb HTML for a list of path segments."""
    if not segments:
        return ""
    links = ['<a href="/">taxonomy</a>']
    trail = []
    for segment in segments:
        trail.append(html.escape(segment))
        links.append(f'<a href="/{"/".join(trail)}/">{html.escape(segment)}</a>')
    return " / ".join(links)


@app.route("/<path:rel>")
def browse(rel):
    """Serve a node's article, streaming Markdown rendered to HTML.

    Both "/Some/Node" and "/Some/Node/" resolve to the same article, so a
    link is valid whether or not it carries a trailing slash.
    """
    rel = rel.strip("/")
    if not rel:
        return redirect("/", code=302)
    abspath = safe_join(rel)
    if abspath is None or not os.path.isdir(abspath):
        abort(404)

    if request.args.get("raw"):
        path = article_path(abspath)
        if not os.path.isfile(path):
            return Response("", mimetype="text/markdown; charset=utf-8")
        with open(path, encoding="utf-8") as f:
            return Response(f.read(), mimetype="text/markdown; charset=utf-8")
    return stream_article(abspath, rel)


class Markdown:
    """Streaming Markdown-to-HTML rendering.

    Markdown is rendered one block at a time so a byte stream (e.g. a model
    response) can be turned into HTML incrementally: each block is flushed as
    soon as it can no longer grow.
    """

    FENCE = "```"

    _HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
    _HR = re.compile(r"^\s*([-*_])\1{2,}\s*$")
    _QUOTE = re.compile(r"^\s*>\s?")
    _ULIST = re.compile(r"^\s*[-*+]\s+")
    _OLIST = re.compile(r"^\s*\d+[.)]\s+")

    # Kinds whose consecutive lines merge into a single block. Every other kind
    # (heading, hr, fence) forms a block of its own.
    _MERGING = {"ul", "ol", "quote", "p"}

    # ---------------------------------------------------------------- inline
    @staticmethod
    def inline(text):
        """Render inline Markdown (code, bold, italic, links) to HTML."""
        text = html.escape(text)
        text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
        text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
        text = re.sub(r"__(.+?)__", r"<strong>\1</strong>", text)
        text = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<em>\1</em>", text)
        text = re.sub(r"(?<!_)_([^_]+?)_(?!_)", r"<em>\1</em>", text)
        text = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
                      r'<a href="\2">\1</a>', text)
        return text

    # ---------------------------------------------------------------- blocks
    @classmethod
    def _is_fence(cls, line):
        return line.strip().startswith(cls.FENCE)

    @classmethod
    def kind(cls, line):
        """Classify a line as the start of a block type."""
        if cls._HEADING.match(line):
            return "heading"
        if cls._HR.match(line):
            return "hr"
        if line.strip().startswith(cls.FENCE):
            return "fence"
        if cls._QUOTE.match(line):
            return "quote"
        if cls._ULIST.match(line):
            return "ul"
        if cls._OLIST.match(line):
            return "ol"
        return "p"

    @classmethod
    def render_block(cls, lines):
        """Render one logical block (a list of raw Markdown lines) to HTML."""
        if not lines:
            return ""
        first = lines[0]

        if cls._is_fence(first):
            body = [ln for ln in lines[1:] if not cls._is_fence(ln)]
            code = html.escape("\n".join(body))
            return f'<pre class="code"><code>{code}</code></pre>'

        heading = cls._HEADING.match(first)
        if heading:
            level = len(heading.group(1))
            return f"<h{level}>{cls.inline(heading.group(2).strip())}</h{level}>"

        if cls._HR.match(first):
            return "<hr>"

        if any(cls._ULIST.match(ln) or cls._OLIST.match(ln) for ln in lines):
            ordered = bool(cls._OLIST.match(first))
            return cls._render_list(lines, ordered=ordered)

        if cls._QUOTE.match(first):
            text = " ".join(cls._QUOTE.sub("", ln).strip() for ln in lines)
            return f"<blockquote>{cls.inline(text)}</blockquote>"

        text = " ".join(ln.strip() for ln in lines if ln.strip())
        return f"<p>{cls.inline(text)}</p>"

    @classmethod
    def _render_list(cls, lines, ordered):
        """Render bullet or numbered list lines, folding continuation lines."""
        marker = cls._OLIST if ordered else cls._ULIST
        items = []
        for line in lines:
            if marker.match(line):
                items.append(marker.sub("", line).strip())
            elif items:  # continuation of the previous item
                items[-1] += " " + line.strip()
        entries = "".join(f"<li>{cls.inline(item)}</li>" for item in items)
        tag = "ol" if ordered else "ul"
        return f"<{tag}>{entries}</{tag}>"

    # -------------------------------------------------------------- streaming
    @classmethod
    def stream(cls, gen):
        """Turn a stream of Markdown text chunks into HTML blocks.

        Complete lines are buffered into the current block; a blank line or a
        change of block type flushes it. A fenced code block is flushed only
        once its closing fence arrives. Any trailing partial line is flushed at
        end of stream.
        """
        buffer = ""
        block = []
        for chunk in gen:
            buffer += chunk
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                yield from cls._feed(line, block)
        if buffer.strip():  # unterminated final line
            yield from cls._feed(buffer, block)
        if block:
            yield cls.render_block(block)

    @classmethod
    def _feed(cls, line, block):
        """Add one complete line to `block`, yielding any block it completes.

        Blank lines and type changes close the current block; a fenced code
        block is closed only by its closing fence.
        """
        if not block:
            if line.strip():
                block.append(line)
            return
        current = cls.kind(block[0])
        if current == "fence":
            block.append(line)
            if cls._is_fence(line):
                yield cls.render_block(block)
                block.clear()
            return
        kind = cls.kind(line)
        if not line.strip() or kind != current or current not in cls._MERGING:
            yield cls.render_block(block)
            block.clear()
            if line.strip():
                block.append(line)
            return
        block.append(line)


MARKER = "<!--ARTICLE--><!--/ARTICLE-->"


def _page_shell(title, crumbs_html, raw_href):
    """Render the article page, split around the streamed body placeholder."""
    shell = render_template(
        "article.html",
        title=title,
        crumbs_html=crumbs_html,
        article=MARKER,
        raw_href=raw_href,
    )
    return shell.split(MARKER, 1)


def stream_article(abspath, rel):
    """Render an article, streaming Markdown converted to HTML as it arrives.

    With ?fragment=1 only the article HTML fragment is streamed (used by the
    tree-view modal to render progressively); otherwise a full page is returned.
    """
    title = os.path.basename(rel) or "taxonomy"
    host_url = request.host_url  # must be read inside the request context

    if request.args.get("fragment"):
        head, tail = "", ""
    else:
        # Render the page shell, then stream the body between its two halves.
        segments = [p for p in rel.split("/") if p]
        head, tail = _page_shell(
            title,
            crumbs(segments[:-1]),
            urllib.parse.quote(request.path) + "?raw=1",
        )

    def body():
        yield head
        try:
            yield from Markdown.stream(ensure_article_stream(abspath, rel, host_url))
        except Exception as e:  # surface the failure, don't truncate silently
            name = html.escape(type(e).__name__)
            message = html.escape(str(e))
            yield f"<p>[generation failed: {name}: {message}]</p>"
        yield tail

    return Response(
        body(),
        mimetype="text/html; charset=utf-8",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


def main():
    if not os.path.isdir(ROOT):
        sys.exit(f"missing taxonomy directory: {ROOT}")
    app.run(host="127.0.0.1", port=PORT, debug=False, threaded=True)


if __name__ == "__main__":
    main()
