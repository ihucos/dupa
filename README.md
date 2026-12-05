# dupa

A lazily-grown taxonomy of knowledge. Every node is a directory with its own
`article.md`; empty nodes grow child topics and articles on first access, using
OpenRouter.

Every non-root node also ends with an `Other` category: a catch-all that collects
the subtopics the generated main categories leave out, so there is always a way
to go deeper. It is created on first access and filled with its own titles.

## Setup

This is a [uv](https://docs.astral.sh/uv/) project: `pyproject.toml` declares
the dependencies and console scripts, and `uv.lock` pins the full resolution.
Python 3.10+ is required.

```sh
uv sync
```

That creates `.venv/` and installs the `dupa` package plus the `taxonomy-serve`
and `taxonomy-mcp` commands into it. Then set the API key used for generation:

```sh
export OPENROUTER_API_KEY=...
```

`uv run <command>` uses the project environment automatically; there is no need
to activate `.venv`.

## Web browser

```sh
uv run taxonomy-serve          # http://127.0.0.1:5000
```

Equivalent to `uv run python -m dupa.serve`. Set `PORT` to change the port.

## MCP server

```sh
uv run taxonomy-mcp            # stdio
```

Equivalent to `uv run python -m dupa`. See
[docs/mcp-server.md](docs/mcp-server.md) for the tools and client
configuration.

## Environment variables

| Variable | Default | Meaning |
|---|---|---|
| `OPENROUTER_API_KEY` | — | Required when articles or child topics are generated. |
| `OPENROUTER_MODEL` | `deepseek/deepseek-v4.1-flash` | Model used for generation. |
| `OPENROUTER_API_URL` | OpenRouter chat completions | API endpoint. |
| `OPENROUTER_TIMEOUT` | `600` | Request timeout in seconds. |
| `OPENROUTER_RETRIES` | `2` | Retries for transient network/HTTP failures. |
| `TAXONOMY_ROOT` | `<repo>/taxonomy` | Root directory of the taxonomy. |
| `TAXONOMY_HOST_URL` | `http://localhost` | Sent as OpenRouter's `HTTP-Referer`. |
| `PORT` | `5000` | Port for `taxonomy-serve`. |
| `MAX_CATEGORIES` / `MAX_ARTICLES` / `MAX_DEPTH` | `14` / `30` / `6` | Growth limits. |
| `CATEGORY_TEMPERATURE` / `TITLES_TEMPERATURE` / `ARTICLE_TEMPERATURE` | `0.4` / `0.5` / `0.7` | Generation temperatures. |

## Tests

```sh
uv sync --group dev
uv run pytest
uv run ruff check dupa tests
```

No network or API key is needed: `tests/fake_llm.py` stands in for OpenRouter,
and every test builds its own taxonomy in a temporary directory.

## Layout

| Path | Purpose |
|---|---|
| `taxonomy/` | The taxonomy data: directories and `article.md` files. |
| `dupa/config.py` | Environment parsing and runtime configuration. |
| `dupa/taxonomy.py` | `Taxonomy` core: node paths, lazy growth, article generation. |
| `dupa/llm.py` | OpenRouter client behind a small injectable interface. |
| `dupa/naming.py` | Folder-name sanitising and duplicate detection. |
| `dupa/prompts.py` | Prompt template loading and rendering. |
| `dupa/markdown.py` | Streaming Markdown-to-HTML renderer. |
| `dupa/serve.py` | Flask browser (`taxonomy-serve`). |
| `dupa/mcp_server.py` | MCP server (`taxonomy-mcp`). |
| `dupa/prompts/`, `dupa/templates/`, `dupa/assets/` | Packaged prompt templates (including `other_system.txt` for `Other` pages) and web UI files. |
| `tests/` | Pytest suite and fake model. |

## Running without uv

After `uv sync`, the scripts work from the project environment directly:

```sh
.venv/bin/taxonomy-serve
.venv/bin/taxonomy-mcp
```

Any other environment works too, as long as the dependencies from
`pyproject.toml` are installed. Prompts, templates, and static assets are part
of the installed package. The default taxonomy root is resolved from the
checkout; when running from elsewhere, set `TAXONOMY_ROOT`.
