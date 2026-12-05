from __future__ import annotations

import pytest

from dupa.naming import clean_name, clean_names, covered, join_names


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Gödel's Incompleteness Theorems", "Godel's Incompleteness Theorems"),
        ("São Paulo", "Sao Paulo"),
        ("Naïve Art", "Naive Art"),
        ("C++ Programming Language", "C++ Programming Language"),
        ("C Plus Plus Programming Language", "C++ Programming Language"),
        ("ML Systems", "ML Systems"),
        ("iPhone Development", "iPhone Development"),
        ("macOS Internals", "macOS Internals"),
        ("eBay Auctions", "eBay Auctions"),
        # "plus" is only folded after a single-letter prefix.
        ("Plus Size Fashion", "Plus Size Fashion"),
        ("The Art of War", "The Art of War"),
        ("Everything Else", ""),
        ("Overview", ""),
        ("", ""),
    ],
)
def test_clean_name(raw: str, expected: str) -> None:
    assert clean_name(raw) == expected


def test_clean_name_rejects_unusable_names() -> None:
    assert clean_name("...") == ""
    assert clean_name("/") == ""
    assert clean_name("---") == ""


def test_clean_names_drops_duplicates_blocked_and_non_strings() -> None:
    names = clean_names(
        ["Fake Title", "fake title", "Other", 3, "", "Another Title"],
        5,
        ["fake title"],
        ["blocked"],
    )
    assert names == ["Another Title"]


@pytest.mark.parametrize(
    ("name", "existing", "duplicate"),
    [
        (
            "Roman Occupation of the Atlas",
            ["Roman Occupation of the Atlas Mountains"],
            True,
        ),
        ("Atlas", ["Atlas Mountains"], True),
        ("Atlas Mountains", ["Atlas"], True),
        ("Factorisation", ["Factorisation Algorithms"], True),
        ("Neuroscience", ["Neurology", "Cognitive Science"], False),
        ("Roman Desert Warfare", ["Roman Frontier Defence"], False),
    ],
)
def test_covered(name, existing, duplicate) -> None:
    assert covered(name, existing) is duplicate


def test_join_names_sorts_and_handles_empty() -> None:
    assert join_names(["beta", "Alpha", ""]) == "Alpha, beta"
    assert join_names([]) == "(none)"
