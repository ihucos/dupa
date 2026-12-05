"""Runtime configuration for the taxonomy.

All environment access happens here, once, when a :class:`Config` is built.
The rest of the package receives configuration explicitly, which makes the
web app, the MCP server, and tests independent of import-time state.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
PROMPTS_DIR = PACKAGE_DIR / "prompts"
TEMPLATES_DIR = PACKAGE_DIR / "templates"
STATIC_DIR = PACKAGE_DIR / "assets"
DEFAULT_ROOT = PACKAGE_DIR.parent / "taxonomy"

DEFAULT_API_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL = "deepseek/deepseek-v4.1-flash"


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer, got {raw!r}") from exc


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number, got {raw!r}") from exc


@dataclass(frozen=True)
class Config:
    """Everything the taxonomy needs to read, generate, and serve content."""

    root: Path
    prompts: Path = PROMPTS_DIR
    templates: Path = TEMPLATES_DIR
    static: Path = STATIC_DIR

    api_key: str | None = None
    api_url: str = DEFAULT_API_URL
    model: str = DEFAULT_MODEL
    host_url: str = "http://localhost"
    request_timeout: float = 600.0
    max_retries: int = 2

    max_categories: int = 14
    max_articles: int = 30
    max_depth: int = 6
    category_temperature: float = 0.4
    titles_temperature: float = 0.5
    article_temperature: float = 0.7

    @classmethod
    def from_env(cls) -> Config:
        """Build a config from the environment variables documented in the README."""
        root = Path(os.environ.get("TAXONOMY_ROOT") or DEFAULT_ROOT).expanduser()
        return cls(
            root=root.resolve(),
            api_key=os.environ.get("OPENROUTER_API_KEY") or None,
            api_url=os.environ.get("OPENROUTER_API_URL", DEFAULT_API_URL),
            model=os.environ.get("OPENROUTER_MODEL", DEFAULT_MODEL),
            host_url=os.environ.get("TAXONOMY_HOST_URL", "http://localhost"),
            request_timeout=_env_float("OPENROUTER_TIMEOUT", 600.0),
            max_retries=_env_int("OPENROUTER_RETRIES", 2),
            max_categories=_env_int("MAX_CATEGORIES", 14),
            max_articles=_env_int("MAX_ARTICLES", 30),
            max_depth=_env_int("MAX_DEPTH", 6),
            category_temperature=_env_float("CATEGORY_TEMPERATURE", 0.4),
            titles_temperature=_env_float("TITLES_TEMPERATURE", 0.5),
            article_temperature=_env_float("ARTICLE_TEMPERATURE", 0.7),
        )
