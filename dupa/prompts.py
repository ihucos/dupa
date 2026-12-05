"""Prompt template loading and rendering."""

from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, Template


class PromptLibrary:
    """Renders the plain-text Jinja prompts stored in ``dupa/prompts``.

    Prompts are hand-edited text, so rendering never HTML-escapes values
    (breadcrumbs contain ``>`` and must reach the model verbatim).
    ``StrictUndefined`` turns a missing template variable into an error
    instead of silently sending an incomplete prompt.
    """

    def __init__(self, directory: Path):
        self.directory = Path(directory)
        self._env = Environment(
            loader=FileSystemLoader(str(self.directory)),
            autoescape=False,
            undefined=StrictUndefined,
            auto_reload=False,
        )
        self._templates: dict[str, Template] = {}

    def render(self, name: str, **context) -> str:
        template = self._templates.get(name)
        if template is None:
            template = self._env.get_template(name + ".txt")
            self._templates[name] = template
        return template.render(**context)
