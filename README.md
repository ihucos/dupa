# dupa

A lazily grown taxonomy of knowledge. Every node is a directory in `taxonomy/`
with its own `article.md`. The first time you open an empty node, a model on
OpenRouter generates its subtopics. The first time you read an article, the
model writes it.

```sh
uv sync
export OPENROUTER_API_KEY=...
uv run taxonomy-serve   # web browser at http://127.0.0.1:5000
uv run taxonomy-mcp     # MCP server over stdio
uv run --group dev pytest
```

The MCP server has two tools: `list_children(path="")` and `read_article(path)`.
Paths are relative to the taxonomy root, e.g. `Humanities/Classics`.

Environment: `OPENROUTER_API_KEY` (required to generate content),
`OPENROUTER_MODEL` (default `deepseek/deepseek-v4.1-flash`), `TAXONOMY_ROOT`
(default `./taxonomy`), `PORT` (default `5000`).

All the code is in `dupa/core.py`. `dupa/serve.py`, `dupa/mcp_server.py` and
`dupa/static/index.html` are thin front ends over it.
