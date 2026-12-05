"""Shared test helpers."""

from __future__ import annotations

import json
from pathlib import Path


def build_tree(root: Path) -> None:
    """A small taxonomy: two domains, one with children, one empty leaf."""
    for path, article in [
        ("Computing", None),
        ("Computing/Programming Languages", "# PL\n\nLanguages.\n"),
        ("Computing/Databases", ""),  # empty stub -> article must be generated
        ("Arts", None),  # empty node -> children must be generated
    ]:
        node = root / path
        node.mkdir(parents=True, exist_ok=True)
        if article is not None:
            (node / "article.md").write_text(article, encoding="utf-8")


def text_of(result) -> str:
    """The tool's text result, for both str- and list-returning tools."""
    structured = getattr(result, "structured_content", None) or {}
    if "result" in structured:
        value = structured["result"]
        return value if isinstance(value, str) else json.dumps(value)
    return "".join(getattr(c, "text", "") for c in (result.content or []))
