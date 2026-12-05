#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp>=2.3,<3", "jinja2>=3", "flask"]
# ///
"""Light end-to-end tests for mcp_server.py.

Runs a real MCP client against the real server over stdio, so tool discovery,
argument validation, and result serialisation are exercised as a client sees
them. The taxonomy lives in a temporary directory and model calls are handled
by tests/fake_openrouter.py (installed via tests/sitecustomize.py on the
server's PYTHONPATH), so nothing touches the network or the real taxonomy.

Usage:
    ./test_mcp_server.py          # quiet
    ./test_mcp_server.py -v       # show each check
"""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERBOSE = "-v" in sys.argv or "--verbose" in sys.argv

# tests/sitecustomize.py, put on the server's PYTHONPATH, replaces OpenRouter
# with tests/fake_openrouter.py so no network call happens.
STUB_DIR = HERE / "tests"

_WEB = None  # the `serve` module, loaded lazily on first parity check
failures: list[str] = []
passes = 0


def check(label: str, ok: bool, detail: str = "") -> None:
    global passes
    if ok:
        passes += 1
        if VERBOSE:
            print(f"  ok   {label}")
    else:
        failures.append(f"{label}{': ' + detail if detail else ''}")
        print(f"  FAIL {label}{': ' + detail if detail else ''}")


def section(name: str) -> None:
    if VERBOSE:
        print(name)


def build_tree(root: Path) -> None:
    """A small taxonomy: two domains, one with children, one empty leaf."""
    for path, article in [
        ("Computing", None),
        ("Computing/Programming Languages", "# PL\n\nLanguages.\n"),
        ("Computing/Databases", ""),          # empty stub -> article must be generated
        ("Arts", None),                        # empty node -> children must be generated
    ]:
        node = root / path
        node.mkdir(parents=True, exist_ok=True)
        if article is not None:
            (node / "article.md").write_text(article, encoding="utf-8")


def web_children(root: Path, path: str) -> list[str]:
    """Children as the Flask viewer's /api/tree reports them, unquoted.

    Loaded from the extensionless `serve` script rather than re-implemented, so
    this compares against the real web app.
    """
    global _WEB
    import importlib.machinery
    import importlib.util
    import urllib.parse

    if _WEB is None:
        # taxonomy.ROOT is read at import time, so point this process at the
        # same temporary tree the server is using before loading the web app.
        os.environ["TAXONOMY_ROOT"] = str(root)
        spec = importlib.util.spec_from_loader(
            "serve_under_test",
            importlib.machinery.SourceFileLoader("serve_under_test", str(HERE / "serve")),
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _WEB = module
    module = _WEB
    # taxonomy.ROOT is fixed at import time from TAXONOMY_ROOT; make sure the
    # web app agrees with the MCP server about which tree it is serving.
    assert Path(module.ROOT).resolve() == root.resolve(), module.ROOT
    client = module.app.test_client()
    resp = client.get("/api/tree" + (f"?path={path}" if path else ""))
    return [urllib.parse.unquote(node["id"]) for node in resp.get_json()]


def text_of(result) -> str:
    """The tool's text result.

    For str-returning tools the SDK puts the value in one TextContent block;
    for list-returning tools it emits one block per item, so prefer the
    structured result and fall back to concatenated text blocks.
    """
    structured = getattr(result, "structured_content", None) or {}
    if "result" in structured:
        value = structured["result"]
        return value if isinstance(value, str) else json.dumps(value)
    return "".join(getattr(c, "text", "") for c in (result.content or []))


async def main() -> int:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    workdir = Path(tempfile.mkdtemp(prefix="taxonomy-mcp-test-"))
    root = workdir / "taxonomy"
    build_tree(root)

    env = {
        **os.environ,
        "TAXONOMY_ROOT": str(root),
        "PYTHONPATH": str(STUB_DIR),
        "MAX_CATEGORIES": "1",
        "MAX_ARTICLES": "2",
    }

    server_file = HERE / "mcp_server.py"
    # Use uv when available; otherwise run directly with the current interpreter.
    if shutil.which("uv"):
        cmd, args = "uv", ["run", "--quiet", "--script", str(server_file)]
    else:
        cmd, args = sys.executable, [str(server_file)]

    params = StdioServerParameters(
        command=cmd, args=args, env=env, cwd=str(HERE)
    )
    # The server logs expected tool errors to stderr; keep quiet unless verbose.
    errlog = sys.stderr if VERBOSE else open(os.devnull, "w")

    try:
        async with stdio_client(params, errlog=errlog) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                await run_checks(session, root)
    finally:
        if errlog is not sys.stderr:
            errlog.close()
        shutil.rmtree(workdir, ignore_errors=True)

    in_process_checks()

    print()
    if failures:
        print(f"{len(failures)} failed, {passes} passed")
        for f in failures:
            print(f"  - {f}")
        return 1
    print(f"all {passes} checks passed")
    return 0


def in_process_checks() -> None:
    """Checks on taxonomy.py's naming and JSON parsing.

    These cannot be reached through the fake model, which never proposes
    accented names, symbol names, or a fenced JSON reply.
    """
    import re
    import sys as _sys

    _sys.path.insert(0, str(HERE))
    import taxonomy

    section("naming")
    # Accented letters used to be deleted, producing "G del's ..."; they must
    # be transliterated instead, and symbol names must survive.
    check("accent is transliterated, not deleted",
          taxonomy.clean_name("Gödel's Incompleteness Theorems")
          == "Godel's Incompleteness Theorems",
          taxonomy.clean_name("Gödel's Incompleteness Theorems"))
    check("diacritics are folded",
          taxonomy.clean_name("São Paulo") == "Sao Paulo" and
          taxonomy.clean_name("Naïve Art") == "Naive Art")
    check("C++ survives",
          taxonomy.clean_name("C++ Programming Language") == "C++ Programming Language",
          taxonomy.clean_name("C++ Programming Language"))
    check("'plus plus' folds to C++",
          taxonomy.clean_name("C Plus Plus Programming Language")
          == "C++ Programming Language")
    check("filler names still rejected", taxonomy.clean_name("Everything Else") == "")

    section("deduplication")
    covered = taxonomy._covered
    check("same words are a duplicate",
          covered("Roman Occupation of the Atlas",
                  ["Roman Occupation of the Atlas Mountains"]))
    check("prefix is a duplicate",
          covered("Factorisation", ["Factorisation Algorithms"]))
    check("distinct siblings are kept",
          not covered("Neuroscience", ["Neurology", "Cognitive Science"]))
    check("distinct longer sibling is kept",
          not covered("Roman Desert Warfare", ["Roman Frontier Defence"]))

    section("json parsing")
    # Only a fenced *block* (fence lines on their own lines) is unwrapped; a
    # regex that stripped every "```" would corrupt values containing one.
    fence = re.sub(r"^\s*```(?:json)?\s*$", "",
                   "```json\n{\"a\": 1}\n```", flags=re.M).strip()
    check("fenced block unwrapped", fence == '{"a": 1}', repr(fence))


async def run_checks(session, root: Path) -> None:
    section("tools")

    tools = (await session.list_tools()).tools
    by_name = {t.name: t for t in tools}
    check("exactly two tools", sorted(by_name) == ["list_children", "read_article"],
          str(sorted(by_name)))
    lc, ra = by_name["list_children"], by_name["read_article"]

    check("list_children: path optional, defaults to ''",
          lc.input_schema.get("properties", {}).get("path", {}).get("default") == ""
          and not lc.input_schema.get("required"))
    check("list_children: output is array<string>",
          (lc.output_schema or {}).get("properties", {}).get("result", {})
          .get("items", {}).get("type") == "string")
    check("read_article: path required",
          ra.input_schema.get("required") == ["path"])
    check("read_article: output is string",
          (ra.output_schema or {}).get("properties", {}).get("result", {})
          .get("type") == "string")
    check("read_article: description mentions generation/laziness",
          "generat" in ra.description.lower())

    section("list_children")
    res = await session.call_tool("list_children", {})
    payload = json.loads(text_of(res))
    check("root returns a JSON array", isinstance(payload, list), repr(payload)[:80])
    check("root children are relative paths", payload == ["Arts", "Computing"],
          repr(payload))
    check("root listing did not grow root", len(list(root.iterdir())) == 2)

    res = await session.call_tool("list_children", {"path": "/"})
    check("'/' is accepted as root",
          json.loads(text_of(res)) == ["Arts", "Computing"])

    res = await session.call_tool("list_children", {"path": "Computing/"})
    check("trailing slash is normalised",
          json.loads(text_of(res)) == ["Computing/Databases", "Computing/Programming Languages"])

    # Lazy child growth: "Arts" is an empty node, so browsing it must grow it
    # through the same code path the web tree uses.
    res = await session.call_tool("list_children", {"path": "Arts"})
    grown = json.loads(text_of(res))
    check("empty node grows children on access", len(grown) == 2, repr(grown))
    check("grown children are full paths",
          all(p.startswith("Arts/") for p in grown), repr(grown))
    check("grown children exist on disk and have article stubs",
          all((root / p / "article.md").is_file() for p in grown), repr(grown))

    section("read_article")
    # Cache hit: no model call.
    res = await session.call_tool("read_article", {"path": "Computing/Programming Languages"})
    check("cached article is returned verbatim", text_of(res) == "# PL\n\nLanguages.\n",
          repr(text_of(res)))
    check("cached read returned isError=false", not res.is_error)

    # Lazy generation: empty stub is filled in and written to disk.
    res = await session.call_tool("read_article", {"path": "Computing/Databases"})
    gen = text_of(res)
    check("empty article is generated", gen.startswith("# Generated #1"),
          repr(gen[:40]))
    check("generated text is the full stream, not a delta",
          "Streamed body." in gen, repr(gen[:80]))
    check("generated article is cached to article.md",
          (root / "Computing/Databases/article.md").read_text(encoding="utf-8").strip()
          == gen.strip())
    res2 = await session.call_tool("read_article", {"path": "Computing/Databases"})
    check("second read is a cache hit (no regeneration)",
          text_of(res2) == gen and "# Generated #2" not in text_of(res2),
          repr(text_of(res2)[:40]))

    # A second, still-empty node must reach the model again: proves the fake is
    # per-call and that the first cache hit was not a global memo.
    (root / "Computing/Networks").mkdir()
    (root / "Computing/Networks/article.md").write_text("", encoding="utf-8")
    res3 = await session.call_tool("read_article", {"path": "Computing/Networks"})
    check("a fresh node generates a new article",
          text_of(res3).startswith("# Generated #2"), repr(text_of(res3)[:40]))

    section("failure paths (web parity)")
    # The web tree swallows child-generation errors and still renders the node;
    # read_article surfaces them as a tool error. Same policy here.
    (root / "Break Children").mkdir()
    (root / "Break Children/article.md").write_text("", encoding="utf-8")
    res = await session.call_tool("list_children", {"path": "Break Children"})
    check("list_children survives a failing model call", not res.is_error,
          text_of(res)[:80])
    check("failing node still returns a list", json.loads(text_of(res)) == [],
          text_of(res)[:80])

    (root / "Break Article").mkdir()
    (root / "Break Article/article.md").write_text("", encoding="utf-8")
    res = await session.call_tool("read_article", {"path": "Break Article"})
    check("read_article reports generation failure", bool(res.is_error),
          text_of(res)[:80])

    section("depth cap")
    deep = root / "Deep"
    for i in range(1, 7):  # MAX_DEPTH default is 6, root = level 0
        deep = deep / f"Level {i}"
    deep.mkdir(parents=True)
    (deep / "article.md").write_text("", encoding="utf-8")
    rel = str(deep.relative_to(root))
    res = await session.call_tool("list_children", {"path": rel})
    check("node at MAX_DEPTH is not grown", json.loads(text_of(res)) == [],
          text_of(res)[:80])

    section("parity with the web tree")
    # The web tree and list_children share ensure_tree_node + visible_dirs, so
    # both must list the same children for the same node. jsTree ids are
    # URL-quoted ("Programming%20Languages"), hence the unquote.
    for path in ["", "Computing", "Arts"]:
        web = web_children(root, path)
        mcp = json.loads(text_of(
            await session.call_tool("list_children", {"path": path})
        ))
        check(f"{path or 'root'}: web and MCP list the same children", web == mcp,
              f"web={web[:3]} mcp={mcp[:3]}")

    section("errors")
    cases = [
        ("read_article root", "read_article", {}),
        ("absolute path", "list_children", {"path": "/etc"}),
        ("parent traversal", "list_children", {"path": "Computing/../../etc"}),
        ("dot segment", "list_children", {"path": "./Computing"}),
        ("missing node", "list_children", {"path": "Computing/Nope"}),
        ("read missing node", "read_article", {"path": "Nope"}),
    ]
    for label, tool, args in cases:
        try:
            res = await session.call_tool(tool, args)
        except Exception as exc:  # protocol-level rejection also counts
            check(f"{label} rejected", True)
            continue
        check(f"{label} rejected", bool(res.is_error), text_of(res)[:80])

    # A symlink escaping the root must not be listed or read.
    outside = root.parent / "outside"
    outside.mkdir()
    (outside / "article.md").write_text("secret\n", encoding="utf-8")
    (root / "Escape").symlink_to(outside)
    try:
        res = await session.call_tool("list_children", {"path": "Computing"})
        check("escaping symlink not listed", "Computing/Escape" not in json.loads(text_of(res)))
        res = await session.call_tool("read_article", {"path": "Escape"})
        check("escaping symlink article refused",
              res.is_error or "secret" not in text_of(res), text_of(res)[:80])
    finally:
        (root / "Escape").unlink()


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
