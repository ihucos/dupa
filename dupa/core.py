"""A lazily grown taxonomy: every node is a directory holding an article.md.

Empty nodes get subtopic directories on first visit, and articles are written
on first read, both by a model on OpenRouter.
"""

import json
import os
import re
import threading
import urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(os.environ.get("TAXONOMY_ROOT") or Path(__file__).parent.parent / "taxonomy")
ROOT = ROOT.resolve()
MODEL = os.environ.get("OPENROUTER_MODEL", "deepseek/deepseek-v4.1-flash")
MAX_DEPTH = 12

TOPICS_PROMPT = """You organise an encyclopedia as a tree of topics.
List 10 to 25 subtopics of "{crumbs}". Each must be a distinct, specific,
encyclopedic topic inside it, named in plain Title Case English (1-6 words,
no slashes). Do not repeat these existing names: {taken}.
No filler such as "Overview", "Other" or "Miscellaneous".
Answer only with JSON: {{"topics": ["Name", ...]}}"""

ARTICLE_PROMPT = """Write a factual, neutral encyclopedia article in Markdown
titled "{title}" (taxonomy path: {crumbs}). Start with "# {title}", open with a
one-sentence definition, then use a few "##" sections. About 800 words.
Never invent numbers, dates, quotes or citations. No preamble, no references."""

locks = defaultdict(threading.Lock)


def _ask(prompt, stream=False):
    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "stream": stream,
        "reasoning": {"enabled": False},  # skip slow hidden reasoning
    }
    if not stream:
        payload["response_format"] = {"type": "json_object"}
    request = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}",
            "Content-Type": "application/json",
        },
    )
    return urllib.request.urlopen(request, timeout=600)


def ask_json(prompt):
    with _ask(prompt) as response:
        text = json.load(response)["choices"][0]["message"]["content"]
    return json.loads(re.sub(r"^\s*```(json)?\s*$", "", text, flags=re.M))


def ask_stream(prompt):
    with _ask(prompt, stream=True) as response:
        for line in response:
            line = line.decode().strip()
            if line.startswith("data:") and line != "data: [DONE]":
                for choice in json.loads(line[5:]).get("choices", []):
                    yield choice.get("delta", {}).get("content") or ""


def resolve(rel):
    """Turn a taxonomy-relative path into an existing node directory."""
    path = (ROOT / rel.strip("/")).resolve()
    if (path != ROOT and ROOT not in path.parents) or not path.is_dir():
        raise ValueError(f"node not found: {rel!r}")
    return path


def children(path):
    names = [p.name for p in path.iterdir() if p.is_dir() and p.name[0] != "."]
    return sorted(names, key=str.casefold)


def crumbs(path):
    return " > ".join(path.relative_to(ROOT).parts)


def grow(path):
    """Give an empty node its subtopic directories."""
    with locks[path]:
        if children(path) or len(path.relative_to(ROOT).parts) >= MAX_DEPTH:
            return
        taken = {path.name, *children(path.parent)}
        prompt = TOPICS_PROMPT.format(crumbs=crumbs(path), taken=", ".join(taken))
        for name in ask_json(prompt).get("topics", []):
            name = " ".join(re.sub(r"[^\w .,'()&+-]", " ", str(name)).split())
            if name[:1].isalnum() and name.casefold() not in map(str.casefold, taken):
                taken.add(name)
                (path / name).mkdir()
                (path / name / "article.md").touch()  # so git tracks the node


def list_children(rel):
    """Paths of a node's children, growing the node first if it is empty."""
    path = resolve(rel)
    if path != ROOT:
        grow(path)
    return [str(p.relative_to(ROOT)) for p in map(path.joinpath, children(path))]


def article(rel):
    """Yield a node's article, generating and saving it on first read."""
    path = resolve(rel)
    if path == ROOT:
        raise ValueError("the taxonomy root has no article")
    return _article(path)


def _article(path):
    file = path / "article.md"
    with locks[file]:
        if file.is_file() and file.stat().st_size:
            yield file.read_text()
            return
        prompt = ARTICLE_PROMPT.format(title=path.name, crumbs=crumbs(path))
        chunks = []
        for chunk in ask_stream(prompt):
            chunks.append(chunk)
            yield chunk
        if "".join(chunks).strip():
            file.write_text("".join(chunks).strip() + "\n")
