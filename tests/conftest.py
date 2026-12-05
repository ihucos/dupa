from __future__ import annotations

from pathlib import Path

import pytest

from dupa.config import Config
from dupa.taxonomy import Taxonomy
from tests.fake_llm import FakeLLM


@pytest.fixture
def config(tmp_path: Path) -> Config:
    root = tmp_path / "taxonomy"
    root.mkdir()
    return Config(
        root=root,
        api_key="test-key",
        max_categories=1,
        max_articles=2,
    )


@pytest.fixture
def llm() -> FakeLLM:
    return FakeLLM()


@pytest.fixture
def taxonomy(config: Config, llm: FakeLLM) -> Taxonomy:
    return Taxonomy(config, llm)
