"""Streaming Markdown-to-HTML rendering used by the web viewer."""

import html
import re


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
        text = re.sub(
            r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', text
        )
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
