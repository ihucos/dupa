from __future__ import annotations

import asyncio
import json
import urllib.parse
from pathlib import Path

from dupa.mcp_server import create_server
from dupa.serve import create_app
from dupa.taxonomy import Taxonomy
from tests.helpers import build_tree, text_of


async def _call(server, tool: str, arguments: dict):
    return await server.call_tool(tool, arguments)


def _rejected(result) -> bool:
    return bool(result.is_error)


async def _is_rejected(server, tool: str, arguments: dict) -> bool:
    try:
        result = await _call(server, tool, arguments)
    except Exception:  # protocol-level rejection also counts
        return True
    return bool(result.is_error)


def test_tool_schemas(taxonomy: Taxonomy) -> None:
    async def scenario():
        server = create_server(taxonomy)
        tools = await server.list_tools()
        by_name = {tool.name: tool for tool in tools}

        assert sorted(by_name) == ["list_children", "read_article"]
        list_children = by_name["list_children"]
        read_article = by_name["read_article"]
        assert (
            list_children.input_schema.get("properties", {})
            .get("path", {})
            .get("default")
            == ""
        )
        assert not list_children.input_schema.get("required")
        assert (list_children.output_schema or {}).get("properties", {}).get(
            "result", {}
        ).get("items", {}).get("type") == "string"
        assert read_article.input_schema.get("required") == ["path"]
        assert (read_article.output_schema or {}).get("properties", {}).get(
            "result", {}
        ).get("type") == "string"
        assert "generat" in read_article.description.lower()

    asyncio.run(scenario())


def test_list_children(taxonomy: Taxonomy) -> None:
    build_tree(taxonomy.root)

    async def scenario():
        server = create_server(taxonomy)

        result = await _call(server, "list_children", {})
        assert json.loads(text_of(result)) == ["Arts", "Computing"]
        assert len(list(taxonomy.root.iterdir())) == 2

        result = await _call(server, "list_children", {"path": "/"})
        assert json.loads(text_of(result)) == ["Arts", "Computing"]

        result = await _call(server, "list_children", {"path": "Computing/"})
        # Other is the catch-all category and is always listed last.
        assert json.loads(text_of(result)) == [
            "Computing/Databases",
            "Computing/Programming Languages",
            "Computing/Other",
        ]

        result = await _call(server, "list_children", {"path": "Arts"})
        grown = json.loads(text_of(result))
        assert grown == ["Arts/Fake Cat", "Arts/Fake Title", "Arts/Other"]
        assert all(p.startswith("Arts/") for p in grown)
        assert all((taxonomy.root / p / "article.md").is_file() for p in grown)

    asyncio.run(scenario())


def test_read_article(taxonomy: Taxonomy, llm) -> None:
    build_tree(taxonomy.root)

    async def scenario():
        server = create_server(taxonomy)

        result = await _call(
            server, "read_article", {"path": "Computing/Programming Languages"}
        )
        assert text_of(result) == "# PL\n\nLanguages.\n"
        assert not result.is_error
        assert len(llm.article_calls) == 0

        result = await _call(server, "read_article", {"path": "Computing/Databases"})
        generated = text_of(result)
        assert generated.startswith("# Generated #1")
        assert "Streamed body." in generated
        assert (taxonomy.root / "Computing/Databases/article.md").read_text(
            encoding="utf-8"
        ).strip() == generated.strip()

        result = await _call(server, "read_article", {"path": "Computing/Databases"})
        assert text_of(result) == generated
        assert len(llm.article_calls) == 1

    asyncio.run(scenario())


def test_generation_failures(taxonomy: Taxonomy) -> None:
    build_tree(taxonomy.root)
    (taxonomy.root / "Break Children").mkdir()
    (taxonomy.root / "Break Children/article.md").write_text("", encoding="utf-8")
    (taxonomy.root / "Break Article").mkdir()
    (taxonomy.root / "Break Article/article.md").write_text("", encoding="utf-8")

    async def scenario():
        server = create_server(taxonomy)

        result = await _call(server, "list_children", {"path": "Break Children"})
        assert not result.is_error
        # Generation failed, but a node always has its Other catch-all.
        assert json.loads(text_of(result)) == ["Break Children/Other"]

        assert await _is_rejected(server, "read_article", {"path": "Break Article"})

    asyncio.run(scenario())


def test_error_paths(taxonomy: Taxonomy) -> None:
    build_tree(taxonomy.root)

    async def scenario():
        server = create_server(taxonomy)
        cases = [
            ("read_article root", "read_article", {}),
            ("absolute path", "list_children", {"path": "/etc"}),
            ("parent traversal", "list_children", {"path": "Computing/../../etc"}),
            ("dot segment", "list_children", {"path": "./Computing"}),
            ("missing node", "list_children", {"path": "Computing/Nope"}),
            ("read missing node", "read_article", {"path": "Nope"}),
        ]
        for label, tool, arguments in cases:
            try:
                result = await _call(server, tool, arguments)
            except Exception:  # protocol-level rejection also counts
                continue
            assert _rejected(result), label

    asyncio.run(scenario())


def test_escaping_symlink_is_not_listed_or_read(
    taxonomy: Taxonomy, tmp_path: Path
) -> None:
    build_tree(taxonomy.root)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "article.md").write_text("secret\n", encoding="utf-8")
    (taxonomy.root / "Escape").symlink_to(outside)

    async def scenario():
        server = create_server(taxonomy)

        result = await _call(server, "list_children", {"path": "Computing"})
        assert "Computing/Escape" not in json.loads(text_of(result))

        assert await _is_rejected(server, "read_article", {"path": "Escape"})

    asyncio.run(scenario())


def test_web_and_mcp_list_the_same_children(taxonomy: Taxonomy) -> None:
    build_tree(taxonomy.root)
    client = create_app(taxonomy).test_client()

    async def scenario():
        server = create_server(taxonomy)
        for path in ("", "Computing", "Arts"):
            response = client.get("/api/tree" + (f"?path={path}" if path else ""))
            web = [urllib.parse.unquote(node["id"]) for node in response.get_json()]
            result = await _call(server, "list_children", {"path": path})
            mcp = json.loads(text_of(result))
            assert web == mcp

    asyncio.run(scenario())
