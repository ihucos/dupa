"""Test double for taxonomy.OpenRouter, loaded in the server via PYTHONPATH.

Installed by tests/sitecustomize.py. Each article generation is numbered so a
cache hit can be told apart from a regeneration.
"""
import builtins

_articles: list[str] = []

# Nodes whose titles contain "Break" make the model fail, so tests can check
# the failure paths without reconfiguring the server process.
def _fails(user):
    return "Break" in user



def chat_json(system, user, temperature, host_url):
    if _fails(user):
        raise RuntimeError("fake: model unavailable")
    if "titles" in system.lower():
        return {"titles": ["Fake Title", "fake title", "Other"]}
    return {"categories": [{"name": "Fake Cat", "description": "d"}]}


def stream(system, user, temperature, host_url):
    if _fails(user):
        raise RuntimeError("fake: model unavailable")
    _articles.append(user)
    yield f"# Generated #{len(_articles)}\n\n"
    yield "Streamed "
    yield "body.\n"


def patch(taxonomy):
    taxonomy.OpenRouter.chat_json = staticmethod(chat_json)
    taxonomy.OpenRouter.stream = staticmethod(stream)
    return taxonomy
