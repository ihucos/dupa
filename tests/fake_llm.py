"""Deterministic stand-in for the OpenRouter client."""

from __future__ import annotations

from dupa.errors import LLMError


class FakeLLM:
    """A small fake model with configurable, per-call failures.

    Nodes whose prompts contain "Break" make the model fail, so tests can
    exercise the failure paths without touching the network.
    """

    categories = ("Fake Cat",)
    titles = ("Fake Title", "fake title", "Other")
    # Offered once the node's own titles are used up, so a node's "Other"
    # category can get leftovers without the fake repeating itself.
    leftover_titles = ()
    leftover_marker = 'for the "Other" category'
    fail_on: str | None = "Break"

    def __init__(self) -> None:
        self.json_calls: list[tuple[str, str]] = []
        self.article_calls: list[str] = []

    def _check(self, user: str) -> None:
        if self.fail_on and self.fail_on in user:
            raise LLMError("fake: model unavailable")

    def complete_json(
        self,
        system: str,
        user: str,
        *,
        temperature: float,
        host_url: str | None = None,
    ) -> dict:
        self._check(user)
        self.json_calls.append((system, user))
        if "titles" in system.lower():
            if self.leftover_marker in user:
                return {"titles": list(self.leftover_titles)}
            return {"titles": list(self.titles)}
        return {
            "categories": [
                {"name": name, "description": "A fake category."}
                for name in self.categories
            ]
        }

    def stream_text(
        self,
        system: str,
        user: str,
        *,
        temperature: float,
        host_url: str | None = None,
    ):
        self._check(user)
        self.article_calls.append(user)
        number = len(self.article_calls)
        yield f"# Generated #{number}\n\n"
        yield "Streamed "
        yield "body.\n"
