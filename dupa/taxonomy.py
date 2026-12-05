"""The taxonomy core: nodes, lazy growth, articles, and model generation.

Both front ends (``dupa.serve`` and ``dupa.mcp_server``) use a :class:`Taxonomy`
instance, so path validation, lazy child growth, article generation, naming,
and error policy are identical everywhere.
"""

from __future__ import annotations

import contextlib
import json
import logging
import os
import re
import tempfile
import threading
import weakref
from dataclasses import dataclass, field
from pathlib import Path

from dupa.config import Config
from dupa.errors import (
    GenerationError,
    InvalidPath,
    NodeNotFound,
    TaxonomyError,
)
from dupa.llm import LLM, OpenRouterLLM
from dupa.naming import (
    clean_names,
    covered,
    is_stop_name,
    join_names,
)
from dupa.prompts import PromptLibrary

log = logging.getLogger(__name__)

ARTICLE = "article.md"


def crumb_label(relpath: str) -> str:
    """Human-readable breadcrumb label for a taxonomy path."""
    return " > ".join(part for part in relpath.split("/") if part) or "(root)"


@dataclass(frozen=True)
class Node:
    """An existing taxonomy node directory."""

    taxonomy: Taxonomy = field(repr=False, compare=False)
    rel: str
    path: Path

    @property
    def name(self) -> str:
        return self.path.name

    @property
    def article_path(self) -> Path:
        return self.path / ARTICLE


@dataclass(frozen=True)
class NodeContext:
    """Everything the prompt builders need to know about one node."""

    node: Node
    siblings: tuple[str, ...]
    roots: tuple[str, ...]
    existing: tuple[str, ...]
    summary: str

    @property
    def crumbs(self) -> str:
        return crumb_label(self.node.rel)


class Taxonomy:
    """Filesystem-backed taxonomy with lazily generated content."""

    def __init__(
        self,
        config: Config | None = None,
        llm: LLM | None = None,
        prompts: PromptLibrary | None = None,
    ):
        self.config = config or Config.from_env()
        self.root = Path(self.config.root).resolve()
        self.llm = llm or OpenRouterLLM(self.config)
        self.prompts = prompts or PromptLibrary(self.config.prompts)
        # Per-key locks serialise generation so concurrent readers share work.
        # Weak values let locks for nodes that are no longer in use be collected.
        self._locks: weakref.WeakValueDictionary[str, threading.Lock] = (
            weakref.WeakValueDictionary()
        )
        self._locks_guard = threading.Lock()

    # ------------------------------------------------------------- paths
    @staticmethod
    def normalize(path: str) -> str:
        """Validate a taxonomy path and return its canonical relative form."""
        if not isinstance(path, str):
            raise InvalidPath("path must be a string")

        path = path.strip()
        if path in ("", "/"):
            return ""

        if "\x00" in path:
            raise InvalidPath("path must not contain NUL bytes")
        if path.startswith("/"):
            raise InvalidPath(
                f"invalid path {path!r}: use a taxonomy-relative path without a "
                "leading slash"
            )

        path = path.rstrip("/")
        parts = path.split("/")
        if any(part in ("", ".", "..") for part in parts):
            raise InvalidPath(
                f"invalid path {path!r}: empty, '.' and '..' path segments are "
                "not allowed"
            )
        return "/".join(parts)

    def resolve(self, path: str) -> Node:
        """Resolve a taxonomy-relative path to an existing node."""
        rel = self.normalize(path)
        candidate = (self.root / rel).resolve() if rel else self.root

        if candidate != self.root and self.root not in candidate.parents:
            raise InvalidPath(f"invalid path {path!r}: outside the taxonomy")
        if not candidate.is_dir():
            raise NodeNotFound(f"node not found: {path!r}")

        return Node(self, rel, candidate)

    @property
    def root_node(self) -> Node:
        return Node(self, "", self.root)

    # ---------------------------------------------------------- filesystem
    def _lock_for(self, key: str) -> threading.Lock:
        with self._locks_guard:
            return self._locks.setdefault(key, threading.Lock())

    def _child_names_at(self, directory: Path) -> list[str]:
        """Visible child directories, excluding symlinks that escape the root."""
        try:
            entries = os.listdir(directory)
        except OSError as exc:
            raise TaxonomyError(
                f"cannot list {directory}: {exc.strerror or exc}"
            ) from exc

        names: list[str] = []
        for name in entries:
            if name.startswith("."):
                continue
            candidate = directory / name
            try:
                if not candidate.is_dir():
                    continue
                resolved = candidate.resolve()
            except OSError:
                continue
            if resolved != self.root and self.root not in resolved.parents:
                continue
            names.append(name)
        return names

    def child_names(self, node: Node) -> list[str]:
        return self._child_names_at(node.path)

    def child_nodes(self, node: Node) -> list[Node]:
        return [
            Node(
                self,
                f"{node.rel}/{name}" if node.rel else name,
                node.path / name,
            )
            for name in self.child_names(node)
        ]

    def sibling_names(self, node: Node) -> list[str]:
        """Names of the folders beside `node` in its parent."""
        if not node.rel:
            return []
        return self._child_names_at(node.path.parent)

    def top_level_names(self) -> list[str]:
        return self._child_names_at(self.root)

    def has_children(self, node: Node) -> bool:
        return bool(self.child_names(node))

    def article_path(self, node: Node) -> Path:
        return node.article_path

    def _article_text(self, node: Node) -> str:
        path = node.article_path
        if not path.is_file() or path.stat().st_size == 0:
            return ""
        return path.read_text(encoding="utf-8")

    def article_summary(self, node: Node, limit: int = 900) -> str:
        """Short plain-text excerpt of a node's article, for prompting.

        Articles are generated lazily, so a node often has none yet. In that
        case the children gathered under it are used as a summary of what it
        covers: they are the model's own idea of the node's contents.
        """
        text = self._article_text(node)
        if not text.strip():
            children = self.child_names(node)
            if not children:
                return "(none)"
            return "(article not written yet) already covers: " + join_names(children)

        text = re.sub(r"```.*?```", " ", text, flags=re.S)
        text = re.sub(r"[#*_>]+", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return (text[:limit] + "...") if len(text) > limit else (text or "(none)")

    def context(self, node: Node) -> NodeContext:
        return NodeContext(
            node=node,
            siblings=tuple(self.sibling_names(node)),
            roots=tuple(self.top_level_names()),
            existing=tuple(self.child_names(node)),
            summary=self.article_summary(node),
        )

    def create_node(self, parent: Node, name: str, taken=()) -> Node | None:
        """Create a child node directory with an empty article stub.

        Returns the created node, or None when the name is unusable or already
        in use. This is the single choke point for node creation, so generic
        names and names that are already taken are rejected here rather than in
        each caller.
        """
        name = name.strip()
        if not name or is_stop_name(name):
            return None
        if len(name.encode()) > 255 or name.startswith("."):
            return None

        try:
            names = os.listdir(parent.path)
        except OSError:
            names = []
        if covered(name, [*names, *taken]):
            return None

        node_path = parent.path / name
        if node_path.exists():
            return None
        node_path.mkdir()
        node_path.joinpath(ARTICLE).touch()
        rel = f"{parent.rel}/{name}" if parent.rel else name
        return Node(self, rel, node_path)

    # ---------------------------------------------------------- generation
    def generate_categories(
        self,
        context: NodeContext,
        count: int,
        host_url: str | None = None,
    ) -> list[str]:
        """Ask the model to draft categories, then edit the draft into a final set.

        Querying more candidates than needed gives the editor room to merge weak
        or overlapping proposals instead of padding the final response with
        filler.
        """
        draft_count = count + max(4, count // 3)
        common = {
            "crumbs": context.crumbs,
            "siblings": join_names(context.siblings),
            "existing": join_names(context.existing),
            "roots": join_names(context.roots),
            "summary": context.summary,
        }
        draft_data = self.llm.complete_json(
            self.prompts.render("category_system"),
            self.prompts.render("category_user", count=draft_count, **common),
            temperature=self.config.category_temperature,
            host_url=host_url,
        )
        draft = _category_proposals(draft_data)
        if not draft:
            return []

        refine_data = self.llm.complete_json(
            self.prompts.render("category_refine_system"),
            self.prompts.render(
                "category_refine_user",
                count=count,
                candidates=json.dumps(draft, ensure_ascii=False, indent=2),
                **common,
            ),
            temperature=self.config.category_temperature,
            host_url=host_url,
        )
        names = [c.get("name", "") for c in _category_proposals(refine_data)]
        if not names:  # editor returned nothing usable; keep the best draft names
            names = [c["name"] for c in draft]
        return clean_names(
            names, count, context.siblings, context.existing, context.roots
        )

    def generate_titles(
        self,
        context: NodeContext,
        count: int,
        host_url: str | None = None,
        *,
        avoid=None,
    ) -> list[str]:
        """Ask the model for child concept names (directories) for a node."""
        node = context.node
        blocked_names = tuple(context.existing if avoid is None else avoid)
        data = self.llm.complete_json(
            self.prompts.render("titles_system"),
            self.prompts.render(
                "titles_user",
                crumbs=context.crumbs,
                count=count,
                avoid=join_names(blocked_names),
                siblings=join_names(context.siblings),
                roots=join_names(context.roots),
                summary=context.summary,
            ),
            temperature=self.config.titles_temperature,
            host_url=host_url,
        )
        titles = data.get("titles") if isinstance(data, dict) else None
        if not isinstance(titles, list):
            return []
        # A node must not sprout a child named after itself.
        blocked = (*blocked_names, *context.siblings, *context.roots, node.name)
        return clean_names(titles, count, blocked)

    def ensure_children(self, node: Node, host_url: str | None = None) -> None:
        """Populate an empty node with generated child concept directories."""
        with self._lock_for(str(node.path) + "#dir"):
            # Re-check under the lock: another request may have filled it already.
            if self.has_children(node):
                return
            depth = len([part for part in node.rel.split("/") if part])
            if depth >= self.config.max_depth:
                return  # hard cap: the deepest node stays a leaf

            context = self.context(node)
            for name in self.generate_categories(
                context, self.config.max_categories, host_url
            ):
                self.create_node(node, name, taken=context.siblings)

            current = self.child_names(node)
            avoid = [*context.existing, *current]
            for title in self.generate_titles(
                context, self.config.max_articles, host_url, avoid=avoid
            ):
                self.create_node(node, title, taken=context.siblings)

    def ensure_tree_node(self, node: Node, host_url: str | None = None) -> None:
        """Prepare a node for tree browsing, growing it on first access.

        This is the lazy-loading policy shared by the web tree and the MCP
        ``list_children`` tool: make sure the node has an article stub, and if
        it has no children yet, ask the model for some. Generation errors are
        logged and swallowed so the caller can still show whatever exists.
        """
        if not node.rel:
            return
        path = node.article_path
        if not path.exists():
            path.touch()
        try:
            if not self.has_children(node):
                self.ensure_children(node, host_url)
        except Exception:
            log.warning("could not grow node %r", node.rel, exc_info=True)

    def _write_article(self, node: Node, text: str) -> None:
        """Write the article atomically via a unique temporary file."""
        fd, tmp = tempfile.mkstemp(
            prefix=".article-", suffix=".tmp", dir=str(node.path)
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(text)
            os.replace(tmp, node.article_path)
        except Exception:
            with contextlib.suppress(OSError):
                os.unlink(tmp)
            raise

    def ensure_article_stream(self, node: Node, host_url: str | None = None):
        """Generate a node's article on first access, yielding text as it streams.

        The full text is buffered here (not in the browser) so the file is only
        written once complete; concurrent viewers of the same article share the
        work.
        """
        if not node.rel:
            raise InvalidPath("the taxonomy root has no article")

        path = node.article_path
        with self._lock_for(str(path)):
            if path.is_file() and path.stat().st_size > 0:
                yield path.read_text(encoding="utf-8")
                return

            parent_rel = node.rel.rsplit("/", 1)[0] if "/" in node.rel else ""
            user = self.prompts.render(
                "article_user",
                title=node.name,
                crumbs=crumb_label(parent_rel),
                children=join_names(self.child_names(node)),
            )
            chunks: list[str] = []
            for piece in self.llm.stream_text(
                self.prompts.render("article_system"),
                user,
                temperature=self.config.article_temperature,
                host_url=host_url,
            ):
                chunks.append(piece)
                yield piece

            text = "".join(chunks).strip()
            if not text:
                raise GenerationError("empty response from model")
            self._write_article(node, text + "\n")

    def ensure_article(self, node: Node, host_url: str | None = None) -> str:
        """Return a node's article, generating it first if necessary."""
        return "".join(self.ensure_article_stream(node, host_url))


def _category_proposals(data) -> list[dict[str, str]]:
    """Extract usable category proposals from a model JSON response."""
    out: list[dict[str, str]] = []
    if not isinstance(data, dict):
        return out
    for item in data.get("categories") or []:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        description = item.get("description") or ""
        if isinstance(name, str) and name.strip():
            out.append(
                {
                    "name": name.strip(),
                    "description": str(description).strip(),
                }
            )
    return out
