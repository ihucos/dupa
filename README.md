# dupa

A lazily-grown taxonomy of knowledge. Every node is a directory with its own
`article.md`; empty nodes grow child topics and articles on first access, using
OpenRouter.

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
| `TAXONOMY_ROOT` | `<repo>/taxonomy` | Root directory of the taxonomy. |
| `TAXONOMY_HOST_URL` | `http://localhost` | Sent as OpenRouter's `HTTP-Referer`. |
| `PORT` | `5000` | Port for `taxonomy-serve`. |
| `MAX_CATEGORIES` / `MAX_ARTICLES` / `MAX_DEPTH` | `14` / `30` / `6` | Growth limits. |
| `CATEGORY_TEMPERATURE` / `TITLES_TEMPERATURE` / `ARTICLE_TEMPERATURE` | `0.4` / `0.5` / `0.7` | Generation temperatures. |

## Tests

```sh
uv run python test_mcp_server.py        # summary only
uv run python test_mcp_server.py -v     # every check
```

No network or API key is needed: `tests/fake_openrouter.py` stands in for
OpenRouter.

## Layout

| Path | Purpose |
|---|---|
| `taxonomy/` | The taxonomy data: directories and `article.md` files. |
| `dupa/taxonomy.py` | Shared tree logic, prompts, and OpenRouter access. |
| `dupa/serve.py` | Flask browser (`taxonomy-serve`). |
| `dupa/mcp_server.py` | MCP server (`taxonomy-mcp`). |
| `prompts/`, `templates/`, `assets/` | Prompt templates and web UI files. |
| `tests/` | Test doubles (fake OpenRouter, `sitecustomize` hook). |
| `.gen_articles.py` | Standalone utility that prefills articles with the DeepSeek API (`DEEPSEEK_API_KEY`); not part of the package. |

## Running without uv

After `uv sync`, the scripts work from the project environment directly:

```sh
.venv/bin/taxonomy-serve
.venv/bin/taxonomy-mcp
```

Any other environment works too, as long as the dependencies from
`pyproject.toml` are installed and the command is run from the repository root
(so `taxonomy/`, `prompts/`, `templates/`, and `assets/` resolve).
