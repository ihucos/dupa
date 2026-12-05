from __future__ import annotations

from dupa.markdown import Markdown


def test_inline_markdown() -> None:
    assert Markdown.inline("**bold** and *em* and `code`") == (
        "<strong>bold</strong> and <em>em</em> and <code>code</code>"
    )
    assert Markdown.inline("[site](https://example.com)") == (
        '<a href="https://example.com">site</a>'
    )
    assert Markdown.inline("<script>") == "&lt;script&gt;"


def test_render_blocks() -> None:
    assert Markdown.render_block(["# Title"]) == "<h1>Title</h1>"
    assert Markdown.render_block(["## Subtitle"]) == "<h2>Subtitle</h2>"
    assert Markdown.render_block(["---"]) == "<hr>"
    assert Markdown.render_block(["> quoted"]) == "<blockquote>quoted</blockquote>"
    assert Markdown.render_block(["- one", "- two"]) == (
        "<ul><li>one</li><li>two</li></ul>"
    )
    assert Markdown.render_block(["1. one", "2. two"]) == (
        "<ol><li>one</li><li>two</li></ol>"
    )
    assert Markdown.render_block(["```", "<b>", "```"]) == (
        '<pre class="code"><code>&lt;b&gt;</code></pre>'
    )


def test_stream_flushes_complete_blocks() -> None:
    chunks = ["# Title\n", "\n", "Hello ", "world\n"]
    assert list(Markdown.stream(chunks)) == [
        "<h1>Title</h1>",
        "<p>Hello world</p>",
    ]


def test_stream_waits_for_closing_fence() -> None:
    chunks = ["```\n", "code\n", "```\n"]
    assert list(Markdown.stream(chunks)) == [
        '<pre class="code"><code>code</code></pre>'
    ]
