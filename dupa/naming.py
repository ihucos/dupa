"""Turning model-proposed text into safe, human-readable node names.

Categories and article titles both become directory names, so they share one
sanitiser and one duplicate-detection policy.
"""

from __future__ import annotations

import re
import unicodedata

_NAME_BAD = re.compile(r"[^A-Za-z0-9 .,'()&!+]+")
_NAME_SAFE = re.compile(r"^[A-Za-z0-9]")

# Accented Latin letters are transliterated instead of being deleted, so
# "Gödel" becomes "Godel" rather than "G del".
_ACCENTS = {
    "Æ": "AE",
    "æ": "ae",
    "Œ": "Oe",
    "œ": "oe",
    "Ø": "O",
    "ø": "o",
    "Ð": "D",
    "ð": "d",
    "Þ": "Th",
    "þ": "th",
    "ß": "ss",
    "Ł": "L",
    "ł": "l",
    "Đ": "D",
    "đ": "d",
}

_MINOR_WORDS = {
    "a",
    "an",
    "and",
    "as",
    "at",
    "but",
    "by",
    "for",
    "from",
    "in",
    "into",
    "nor",
    "of",
    "on",
    "onto",
    "or",
    "over",
    "per",
    "the",
    "to",
    "up",
    "via",
    "vs",
    "with",
    "within",
    "without",
}

# Generic names that add no structure and must never become node folders.
_STOP_NAMES = {
    "other",
    "others",
    "miscellaneous",
    "misc",
    "general",
    "introduction",
    "overview",
    "overviews",
    "topics",
    "related",
    "related topics",
    "various",
    "notable examples",
    "other topics",
    "everything else",
    "remaining topics",
    "summary",
    "further reading",
    "references",
    "external links",
    "see also",
    "notes",
    "bibliography",
}

# Written-out symbols: "C Plus Plus" is the written form of "C++". Only a
# single-letter prefix is folded, so ordinary phrases such as "Plus Size
# Fashion" are left alone.
_SPOKEN_PLUS_PLUS = re.compile(r"\b([A-Za-z])\s+plus\s+plus\b", re.IGNORECASE)
_SPOKEN_PLUS = re.compile(r"\b([A-Za-z])\s+plus\b", re.IGNORECASE)


def _fold_spoken_symbols(name: str) -> str:
    name = _SPOKEN_PLUS_PLUS.sub(lambda m: m.group(1) + "++", name)
    return _SPOKEN_PLUS.sub(lambda m: m.group(1) + "+", name)


def _keep_as_written(word: str) -> bool:
    """True for acronyms and intentional mixed case: ML, C++, iPhone, macOS."""
    return (word.isupper() and len(word) > 1) or any(ch.isupper() for ch in word[1:])


def is_stop_name(name: str) -> bool:
    """True for a generic filler name such as "Overview" or "Other"."""
    return name.strip().casefold() in _STOP_NAMES


def clean_name(name: str) -> str:
    """Turn a model-proposed name into a plain, display-ready folder name.

    Names are words separated by spaces, Title Case with minor words lowercase,
    and no characters that are awkward in a path. Acronyms and intentional
    mixed-case spellings are preserved.

    Returns "" when the result would be unusable (empty, or a generic filler
    name such as "Overview").
    """
    if not isinstance(name, str):
        return ""

    name = "".join(_ACCENTS.get(ch, ch) for ch in name)
    name = unicodedata.normalize("NFKD", name)
    name = "".join(ch for ch in name if not unicodedata.combining(ch))
    if not any(ch.isalnum() for ch in name):
        return ""
    name = name.replace("/", " and ").replace("\\", " ")
    name = name.replace("_", " ").replace("-", " ")
    name = _fold_spoken_symbols(name)

    words = _NAME_BAD.sub(" ", name).split()
    if not words or not _NAME_SAFE.match(" ".join(words)):
        return ""

    raw = " ".join(words)
    if is_stop_name(raw):
        return ""

    last = len(words) - 1
    out = []
    for i, word in enumerate(words):
        lower = word.lower()
        if 0 < i < last and lower in _MINOR_WORDS:
            out.append(lower)
        elif _keep_as_written(word):
            out.append(word)
        else:
            out.append(word[:1].upper() + word[1:].lower())
    return " ".join(out)


def join_names(names) -> str:
    """Render a list of names for a prompt, or '(none)' when empty."""
    return ", ".join(sorted((n for n in names if n), key=str.lower)) or "(none)"


def coverage(name: str) -> set[str]:
    """Lower-case word set of a folder name, ignoring minor words."""
    return {
        word
        for word in re.findall(r"[A-Za-z0-9]+", name.casefold())
        if word not in _MINOR_WORDS
    }


def covered(name: str, existing) -> bool:
    """True if `name` duplicates an existing sibling or is covered by one.

    Two siblings are duplicates when they cover the same words ("Roman
    Occupation of the Atlas" vs "... of the Atlas Mountains"), when one is a
    word-subset of the other ("Atlas" vs "Atlas Mountains"), or when one is a
    prefix of the other ("Factorisation" vs "Factorisation Algorithms").
    """
    words = coverage(name)
    folded = name.casefold()
    for other in existing:
        if not other:
            continue
        other_folded = other.casefold()
        other_words = coverage(other)
        if folded == other_folded:
            return True
        if other_words and words <= other_words:
            return True
        if other_words and other_words <= words:
            return True
        if len(words) >= 2 and other_folded.startswith(folded):
            return True
        if len(other_words) >= 2 and folded.startswith(other_folded):
            return True
    return False


def clean_names(raw_names, count, *blocked_groups) -> list[str]:
    """Sanitise model-proposed names into unique folder names.

    Drops anything unusable or already taken (case-insensitively) and stops
    once `count` distinct names have been kept.
    """
    blocked = {name.casefold() for group in blocked_groups for name in group}
    out: list[str] = []
    seen: set[str] = set()
    for raw in raw_names:
        if not isinstance(raw, str):
            continue
        name = clean_name(raw)
        key = name.casefold()
        if not name or key in seen or key in blocked:
            continue
        seen.add(key)
        out.append(name)
        if len(out) == count:
            break
    return out
