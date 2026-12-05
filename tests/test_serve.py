from __future__ import annotations

import urllib.parse

from dupa.serve import create_app
from dupa.taxonomy import Taxonomy
from tests.helpers import build_tree


def _client(taxonomy: Taxonomy):
    return create_app(taxonomy).test_client()


def _ids(response) -> list[str]:
    return [urllib.parse.unquote(node["id"]) for node in response.get_json()]


def test_tree_page(taxonomy: Taxonomy) -> None:
    response = _client(taxonomy).get("/")
    assert response.status_code == 200
    assert b'id="tree"' in response.data


def test_api_tree_root(taxonomy: Taxonomy) -> None:
    build_tree(taxonomy.root)
    response = _client(taxonomy).get("/api/tree")
    assert response.status_code == 200
    assert _ids(response) == ["Arts", "Computing"]


def test_api_tree_grows_empty_node(taxonomy: Taxonomy) -> None:
    build_tree(taxonomy.root)
    client = _client(taxonomy)

    response = client.get("/api/tree?path=Arts")

    assert _ids(response) == ["Arts/Fake Cat", "Arts/Fake Title", "Arts/Other"]
    node = taxonomy.root / "Arts"
    assert (node / "article.md").is_file()
    assert all(
        (node / name / "article.md").is_file()
        for name in ("Fake Cat", "Fake Title", "Other")
    )


def test_api_tree_rejects_missing_node(taxonomy: Taxonomy) -> None:
    assert _client(taxonomy).get("/api/tree?path=Nope").status_code == 404


def test_browse_raw_article(taxonomy: Taxonomy) -> None:
    build_tree(taxonomy.root)
    response = _client(taxonomy).get("/Computing/Programming Languages?raw=1")
    assert response.status_code == 200
    assert response.mimetype == "text/markdown"
    assert response.data == b"# PL\n\nLanguages.\n"


def test_browse_raw_empty_article(taxonomy: Taxonomy) -> None:
    build_tree(taxonomy.root)
    response = _client(taxonomy).get("/Computing/Databases?raw=1")
    assert response.status_code == 200
    assert response.data == b""


def test_browse_fragment_generates_and_streams_article(taxonomy: Taxonomy) -> None:
    build_tree(taxonomy.root)
    response = _client(taxonomy).get("/Computing/Databases?fragment=1")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert body.startswith("<h1>Generated #1</h1>")
    assert "Streamed body." in body
    assert "<html" not in body
    assert (
        (taxonomy.root / "Computing/Databases/article.md")
        .read_text(encoding="utf-8")
        .startswith("# Generated #1")
    )


def test_browse_full_page(taxonomy: Taxonomy) -> None:
    build_tree(taxonomy.root)
    response = _client(taxonomy).get("/Computing/Databases")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "<html" in body
    assert "<h1>Generated #1</h1>" in body
    assert "?raw=1" in body


def test_browse_missing_node(taxonomy: Taxonomy) -> None:
    assert _client(taxonomy).get("/Nope").status_code == 404
