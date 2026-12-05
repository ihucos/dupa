import pytest

from dupa import core


@pytest.fixture(autouse=True)
def fake(tmp_path, monkeypatch):
    (tmp_path / "Science").mkdir()
    monkeypatch.setattr(core, "ROOT", tmp_path)
    monkeypatch.setattr(core, "ask_json", lambda p: {"topics": ["Physics", "a/b", "Science", ""]})
    monkeypatch.setattr(core, "ask_stream", lambda p: iter(["# Physics\n", "Body."]))


def test_grow_and_article(tmp_path):
    assert core.list_children("") == ["Science"]
    assert core.list_children("Science") == ["Science/a b", "Science/Physics"]
    assert "".join(core.article("Science/Physics")) == "# Physics\nBody."
    assert (tmp_path / "Science/Physics/article.md").read_text() == "# Physics\nBody.\n"


def test_rejects_paths_outside_root():
    for bad in ["..", "../..", "/etc", "Nope"]:
        with pytest.raises(ValueError):
            core.list_children(bad)
