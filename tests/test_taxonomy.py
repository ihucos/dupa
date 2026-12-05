from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from dupa.errors import InvalidPath, LLMError, NodeNotFound
from dupa.taxonomy import Taxonomy
from tests.helpers import build_tree


@pytest.mark.parametrize(
    ("raw", "normalised"),
    [
        ("", ""),
        ("/", ""),
        ("Computing/", "Computing"),
        ("Computing/Programming Languages", "Computing/Programming Languages"),
    ],
)
def test_normalize_accepts_valid_paths(raw: str, normalised: str) -> None:
    assert Taxonomy.normalize(raw) == normalised


@pytest.mark.parametrize(
    "raw",
    ["/etc", "Computing/../../etc", "./Computing", "Computing//Databases", "a\x00b"],
)
def test_normalize_rejects_invalid_paths(raw: str) -> None:
    with pytest.raises(InvalidPath):
        Taxonomy.normalize(raw)


def test_resolve_root_and_node(taxonomy: Taxonomy) -> None:
    build_tree(taxonomy.root)
    assert taxonomy.resolve("").path == taxonomy.root
    assert taxonomy.resolve("/").rel == ""
    node = taxonomy.resolve("Computing/Programming Languages/")
    assert node.rel == "Computing/Programming Languages"
    assert node.name == "Programming Languages"


def test_resolve_missing_node(taxonomy: Taxonomy) -> None:
    with pytest.raises(NodeNotFound):
        taxonomy.resolve("Nope")


def test_children_skip_hidden_and_escaping_symlinks(
    taxonomy: Taxonomy, tmp_path: Path
) -> None:
    build_tree(taxonomy.root)
    (taxonomy.root / ".hidden").mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (taxonomy.root / "Escape").symlink_to(outside)

    assert taxonomy.child_names(taxonomy.resolve("")) == ["Arts", "Computing"]
    with pytest.raises(InvalidPath):
        taxonomy.resolve("Escape")


def test_ensure_tree_node_grows_children(taxonomy: Taxonomy) -> None:
    build_tree(taxonomy.root)
    node = taxonomy.resolve("Arts")

    taxonomy.ensure_tree_node(node)

    names = sorted(taxonomy.child_names(node))
    assert names == ["Fake Cat", "Fake Title", "Other"]
    assert (node.path / "article.md").is_file()
    for name in names:
        assert (node.path / name / "article.md").is_file()


def test_create_node_rejects_generic_and_duplicate_names(taxonomy: Taxonomy) -> None:
    build_tree(taxonomy.root)
    node = taxonomy.resolve("Computing")

    assert taxonomy.create_node(node, "Other") is None
    assert taxonomy.create_node(node, "Programming Languages") is None
    created = taxonomy.create_node(node, "Networks")
    assert created is not None
    assert created.rel == "Computing/Networks"
    assert created.article_path.is_file()


def test_ensure_tree_node_swallows_generation_failures(taxonomy: Taxonomy, llm) -> None:
    build_tree(taxonomy.root)
    (taxonomy.root / "Break Children").mkdir()
    node = taxonomy.resolve("Break Children")

    taxonomy.ensure_tree_node(node)

    # Generated categories failed, but the catch-all category is always there.
    assert taxonomy.child_names(node) == ["Other"]
    assert (node.path / "article.md").is_file()


def test_article_generation_and_cache(taxonomy: Taxonomy, llm) -> None:
    build_tree(taxonomy.root)
    node = taxonomy.resolve("Computing/Databases")

    first = taxonomy.ensure_article(node)
    assert first.startswith("# Generated #1")
    assert "Streamed body." in first
    assert node.article_path.read_text(encoding="utf-8") == first
    assert len(llm.article_calls) == 1

    second = taxonomy.ensure_article(node)
    assert second == first
    assert len(llm.article_calls) == 1

    other = taxonomy.resolve("Computing/Programming Languages")
    assert other.article_path.read_text(encoding="utf-8").startswith("# PL")
    assert taxonomy.ensure_article(other).startswith("# PL")
    assert len(llm.article_calls) == 1

    (taxonomy.root / "Computing/Networks").mkdir()
    (taxonomy.root / "Computing/Networks/article.md").write_text("", encoding="utf-8")
    fresh = taxonomy.ensure_article(taxonomy.resolve("Computing/Networks"))
    assert fresh.startswith("# Generated #2")


def test_article_generation_failure(taxonomy: Taxonomy, llm) -> None:
    build_tree(taxonomy.root)
    (taxonomy.root / "Break Article").mkdir()
    (taxonomy.root / "Break Article/article.md").write_text("", encoding="utf-8")

    with pytest.raises(LLMError):
        taxonomy.ensure_article(taxonomy.resolve("Break Article"))

    assert (
        not (taxonomy.root / "Break Article/article.md")
        .read_text(encoding="utf-8")
        .strip()
    )


def test_concurrent_article_reads_generate_once(taxonomy: Taxonomy, llm) -> None:
    build_tree(taxonomy.root)
    node = taxonomy.resolve("Computing/Databases")

    with ThreadPoolExecutor(max_workers=4) as pool:
        texts = list(pool.map(lambda _: taxonomy.ensure_article(node), range(4)))

    assert len(set(texts)) == 1
    assert len(llm.article_calls) == 1


def test_depth_cap(taxonomy: Taxonomy) -> None:
    build_tree(taxonomy.root)
    deep = taxonomy.root / "Deep"
    for level in range(1, taxonomy.config.max_depth + 1):
        deep = deep / f"Level {level}"
    deep.mkdir(parents=True)
    (deep / "article.md").write_text("", encoding="utf-8")

    node = taxonomy.resolve(str(deep.relative_to(taxonomy.root)))
    taxonomy.ensure_tree_node(node)

    # The deepest level stays a leaf: no categories, not even Other.
    assert taxonomy.child_names(node) == []


def test_every_non_root_node_gets_other(taxonomy: Taxonomy, llm) -> None:
    build_tree(taxonomy.root)
    # A node that already had subtopics before Other existed, plus an empty one.
    for rel in ("Computing", "Arts"):
        taxonomy.ensure_tree_node(taxonomy.resolve(rel))

        names = taxonomy.child_names(taxonomy.resolve(rel))
        assert names[0] != "Other"  # a real category, not just the catch-all
        assert "Other" in names
        assert (taxonomy.root / rel / "Other/article.md").is_file()


def test_other_is_filled_with_its_own_titles(taxonomy: Taxonomy, llm) -> None:
    build_tree(taxonomy.root)
    llm.leftover_titles = ("Afterlives",)
    taxonomy.ensure_tree_node(taxonomy.resolve("Arts"))

    other = taxonomy.resolve("Arts/Other")
    assert taxonomy.child_names(other) == ["Afterlives"]
    assert (other.path / "Afterlives/article.md").is_file()


def test_other_is_grown_only_once(taxonomy: Taxonomy, llm) -> None:
    build_tree(taxonomy.root)
    node = taxonomy.resolve("Arts")

    taxonomy.ensure_tree_node(node)
    calls = len(llm.json_calls)
    taxonomy.ensure_tree_node(node)

    # Nothing is regenerated on a second visit, not even a Other whose titles
    # were all rejected as duplicates of the parent's categories.
    assert len(llm.json_calls) == calls
    assert taxonomy.child_names(taxonomy.resolve("Arts/Other")) == []


def test_other_gets_its_own_article(taxonomy: Taxonomy, llm) -> None:
    build_tree(taxonomy.root)
    taxonomy.ensure_tree_node(taxonomy.resolve("Arts"))

    other = taxonomy.resolve("Arts/Other")
    text = taxonomy.ensure_article(other)

    assert text.startswith("# Generated")
    # Its prompt is the generic article prompt: Other is a node like any other.
    assert 'Write an encyclopedia article titled "Other"' in llm.article_calls[-1]
    assert "Arts" in llm.article_calls[-1]


def test_create_node_refuses_the_other_name(taxonomy: Taxonomy) -> None:
    build_tree(taxonomy.root)
    assert taxonomy.create_node(taxonomy.resolve("Computing"), "Other") is None


def test_other_is_hidden_from_prompts(taxonomy: Taxonomy) -> None:
    build_tree(taxonomy.root)
    taxonomy.ensure_tree_node(taxonomy.resolve("Arts"))
    context = taxonomy.context(taxonomy.resolve("Arts"))

    assert "Other" not in context.existing
    assert "Other" not in context.siblings


def test_article_write_is_atomic_and_leaves_no_temp_files(
    taxonomy: Taxonomy, llm
) -> None:
    build_tree(taxonomy.root)
    node = taxonomy.resolve("Computing/Databases")
    taxonomy.ensure_article(node)

    assert node.article_path.is_file()
    assert [p.name for p in node.path.iterdir() if p.name.startswith(".article-")] == []
