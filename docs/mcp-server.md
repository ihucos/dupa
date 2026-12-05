# Taxonomy MCP server

An [MCP](https://modelcontextprotocol.io) server for browsing and lazily
growing the taxonomy in `./taxonomy`. It exposes exactly two tools:

| Tool | Arguments | Purpose |
|---|---|---|
| `list_children` | `path: string = ""` | List a node's direct child paths, growing them if needed. Returns `list[str]`. |
| `read_article` | `path: string` | Read a node's Markdown article, generating it if needed. Returns `str`. |

The server is implemented in [`dupa/mcp_server.py`](../dupa/mcp_server.py).
Both it and the Flask viewer in [`dupa/serve.py`](../dupa/serve.py) use the
shared logic in [`dupa/taxonomy.py`](../dupa/taxonomy.py), so prompts, naming
rules, model settings, lazy child growth, and article generation are identical
in both interfaces.

## Run

```sh
uv sync          # once, to create .venv and install dependencies
uv run taxonomy-mcp
```

`taxonomy-mcp` (and `uv run python -m dupa`) start the server over stdio from
the project environment. The server writes MCP protocol messages to stdout; it
prints nothing else.

Environment:

| Variable | Default | Meaning |
|---|---|---|
| `TAXONOMY_ROOT` | `<repo>/taxonomy` | Root directory of the taxonomy. |
| `TAXONOMY_HOST_URL` | `http://localhost` | Sent as OpenRouter's `HTTP-Referer`. |
| `OPENROUTER_API_KEY` | — | Required when generation runs. |
| `OPENROUTER_MODEL` | `deepseek/deepseek-v4.1-flash` | Model used for generation. |
| `OPENROUTER_API_URL` | OpenRouter chat completions | API endpoint. |
| `OPENROUTER_TIMEOUT` | `600` | Request timeout in seconds. |
| `OPENROUTER_RETRIES` | `2` | Retries for transient failures. |
| `MAX_CATEGORIES` / `MAX_ARTICLES` / `MAX_DEPTH` | `14` / `30` / `6` | Same limits as `serve`. |
| `CATEGORY_TEMPERATURE` / `TITLES_TEMPERATURE` / `ARTICLE_TEMPERATURE` | `0.4` / `0.5` / `0.7` | Same generation temperatures as `serve`. |

Client configuration (stdio):

```json
{
  "mcpServers": {
    "taxonomy": {
      "command": "/absolute/path/to/.venv/bin/taxonomy-mcp",
      "timeout": 600,
      "env": {
        "TAXONOMY_ROOT": "/absolute/path/to/taxonomy",
        "TAXONOMY_HOST_URL": "http://localhost"
      }
    }
  }
}
```

Set `timeout` above the client's default because a first visit to an empty
node may make two model calls, and a first article read streams a full article.

## Paths

A node is a directory. Its article is `<node>/article.md`.

- Root is `""` (also accepted as `"/"`).
- Other paths are relative to the taxonomy root, use `/` separators, and have
  no leading or trailing slash:
  `Computing and Information/Programming Languages`
- Paths are case-sensitive.
- Paths are the strings returned by `list_children`.
- Absolute paths, `.`/`..` segments, NUL bytes, and symlinks escaping the root
  are rejected.

Articles are generated lazily. `read_article` generates the article on first
access and caches it in `article.md`.

## Lazy generation

Both tools use the same paths through [`dupa/taxonomy.py`](../dupa/taxonomy.py) as the web
viewer:

- `list_children(path)` on a non-root node:
  1. creates an empty `article.md` stub if it is missing;
  2. if the node has no child directories, calls the category and title
     generators and creates those child folders;
  3. then returns the direct children, including any just created.
- `read_article(path)`:
  1. returns the cached `article.md` if it has content;
  2. otherwise streams a new article from OpenRouter, writes it atomically to
     `article.md`, and returns it.

Generation failures in `list_children` are swallowed, exactly as in the web
tree: the tool returns whatever already exists. Generation failures in
`read_article` are reported as an MCP tool error because there is no article to
return.

The taxonomy root has no article. `read_article("")` is rejected; use
`list_children()` to browse from the root.

## Search strategy for agents

The server's `instructions` and each tool's description tell agents to be
economical: every `list_children` / `read_article` call can trigger a slow
model generation, so agents should work like a binary/depth-first search —
descend along the single most promising branch and stop as soon as the answer
is in hand — instead of breadth-first exploration or listing siblings "just in
case".

## `list_children`

Input schema:

```json
{
  "type": "object",
  "properties": {
    "path": {"type": "string", "default": ""}
  }
}
```

Returns a list of taxonomy-relative child paths:

```json
[
  "Computing and Information/Machine Learning",
  "Computing and Information/Programming Languages"
]
```

- Each element is a path string, usable with `list_children` and
  `read_article`.
- Children are sorted case-insensitively.
- Hidden directories are omitted.
- Calling with no argument, `""`, or `"/"` lists the top-level domains.

## `read_article`

Input schema:

```json
{
  "type": "object",
  "properties": {
    "path": {"type": "string"}
  },
  "required": ["path"]
}
```

Returns the article as Markdown text:

```markdown
# Programming Languages

Programming languages are formal systems...
```

If generation fails, the tool returns an MCP tool error (`isError: true`)
containing the failure reason.

## Errors

The server raises user-readable MCP tool errors for:

- non-string or malformed paths;
- leading `/`, `..`, empty segments, or NUL bytes;
- paths outside `TAXONOMY_ROOT` (including via symlinks);
- paths that are not directories;
- reading or generating an article that cannot be produced;
- filesystem listing failures.

Example:

```text
invalid path '../etc': empty, '.' and '..' path segments are not allowed
node not found: 'Computing and Information/Nope'
```

## Behaviour guarantees

- **Same generation logic as the web viewer.** Both import `dupa/taxonomy.py`.
- **Lazy child growth.** `list_children` may create child directories.
- **Lazy article generation.** `read_article` may write `article.md`.
- **Atomic article writes.** Articles are written to a temporary file and
  renamed into place, as in the web viewer.
- **No absolute paths exposed.** Results use taxonomy-relative paths only.
- **Two tools only.** No resources, prompts, pagination, search, or explicit
  write tools.

## Tests

```sh
uv sync --group dev
uv run pytest
```

No network or API key is needed: `tests/fake_llm.py` stands in for OpenRouter
and every test builds its taxonomy in a temporary directory. The MCP tests use
the server object directly, covering tool schemas, root/child listings, lazy
child growth, article generation and caching, generation failures, path
validation, and symlink escapes. A parity test asserts that `list_children`
returns the same children as the web tree's `/api/tree`.

## Quick manual check

With a running MCP client, the normal flow is:

```text
list_children()
  -> Arts and Culture, Computing and Information, ...

list_children("Computing and Information")
  -> grows the node if empty, then returns ["Computing and Information/...", ...]

read_article("Computing and Information")
  -> generates and returns # Computing and Information ...
```
