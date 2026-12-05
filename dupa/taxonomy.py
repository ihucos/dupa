"""Shared read/write logic for the taxonomy.

Both the Flask web viewer (`serve`) and the MCP server (`mcp_server.py`) use
these functions, so lazy node growth, article generation, naming, prompts and
OpenRouter access behave identically in both interfaces.
"""
import json
import os
import re
import threading
import unicodedata
import urllib.request

from jinja2 import Environment



def _project_dir():
    """Directory holding taxonomy/, prompts/ and templates/.

    Normally the checkout containing this package. When the package is
    installed, it lives in site-packages, so prefer a checkout the current
    working directory sits in; fall back to the installed copy otherwise.
    """
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for candidate in (here, os.getcwd()):
        if os.path.isdir(os.path.join(candidate, "prompts")):
            return candidate
    return here


BASE = _project_dir()
ROOT = os.path.abspath(
    os.environ.get("TAXONOMY_ROOT") or os.path.join(BASE, "taxonomy")
)
PROMPTS = os.path.join(BASE, "prompts")

API = "https://openrouter.ai/api/v1/chat/completions"
MODEL = os.environ.get("OPENROUTER_MODEL", "deepseek/deepseek-v4.1-flash")

MAX_CATEGORIES = int(os.environ.get("MAX_CATEGORIES", "14"))
MAX_ARTICLES = int(os.environ.get("MAX_ARTICLES", "30"))
# Maximum number of nesting levels below the root (root = 0). A node at this
# level never gets children, so the taxonomy terminates at this depth.
MAX_DEPTH = int(os.environ.get("MAX_DEPTH", "6"))

CATEGORY_TEMPERATURE = float(os.environ.get("CATEGORY_TEMPERATURE", "0.4"))
TITLES_TEMPERATURE = float(os.environ.get("TITLES_TEMPERATURE", "0.5"))
ARTICLE_TEMPERATURE = float(os.environ.get("ARTICLE_TEMPERATURE", "0.7"))

# Per-key locks serialise generation so concurrent viewers share one request.
_locks = {}
_locks_guard = threading.Lock()


def _lock_for(key):
    """Return the shared lock for `key`, creating it if needed."""
    with _locks_guard:
        return _locks.setdefault(key, threading.Lock())


# ------------------------------------------------------------------- prompts
def prompt(name, **ctx):
    """Render a prompt template from ./prompts (plain text, Jinja syntax).

    Prompts are hand-edited plain text, so rendering never HTML-escapes values
    (crumbs contain '>' etc. that must reach the model verbatim).
    """
    with open(os.path.join(PROMPTS, name + ".txt"), encoding="utf-8") as f:
        src = f.read()
    env = Environment(autoescape=False)
    return env.from_string(src).render(**ctx)


def _crumbs(path):
    """Human-readable breadcrumb label for a taxonomy path."""
    return " > ".join(p for p in path.split("/") if p) or "(root)"


# --------------------------------------------------------------- OpenRouter
class OpenRouter:
    """Thin wrapper around the OpenRouter chat completions API."""

    @staticmethod
    def _request(messages, temperature, host_url, stream):
        """Build the HTTP request for a chat completion."""
        key = os.environ.get("OPENROUTER_API_KEY")
        if not key:
            raise RuntimeError("OPENROUTER_API_KEY is not set")
        payload = {
            "model": MODEL,
            "messages": messages,
            "temperature": temperature,
            # DeepSeek V4.1 Flash is a reasoning model: by default it spends
            # ~2000 hidden reasoning tokens before emitting any content, which
            # shows up as 5-10s of dead air. Only enabled:false actually turns
            # this off (effort:minimal/low and exclude:true are ignored).
            "reasoning": {"enabled": False},
            "provider": {"sort": "throughput"},
        }
        headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "HTTP-Referer": host_url,
            "X-Title": "taxonomy",
        }
        if stream:
            payload["stream"] = True
            headers["Accept"] = "text/event-stream"
        else:
            payload["response_format"] = {"type": "json_object"}
        body = json.dumps(payload).encode()
        return urllib.request.Request(API, data=body, headers=headers)

    @classmethod
    def chat_json(cls, system, user, temperature, host_url):
        """One non-streaming JSON-mode completion; returns the parsed object."""
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        req = cls._request(messages, temperature, host_url, stream=False)
        with urllib.request.urlopen(req, timeout=600) as r:
            data = json.load(r)
        text = data["choices"][0]["message"]["content"]
        # Models sometimes wrap JSON in a ```json fence: drop the fence lines
        # (each on its own line), not every occurrence of "```".
        text = re.sub(r"^\s*```(?:json)?\s*$", "", text.strip(), flags=re.M)
        return json.loads(text.strip())

    @classmethod
    def stream(cls, system, user, temperature, host_url):
        """Yield content deltas as the model streams them."""
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        req = cls._request(messages, temperature, host_url, stream=True)
        with urllib.request.urlopen(req, timeout=600) as r:
            for raw in r:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                payload = line[len("data:"):].strip()
                if payload == "[DONE]":
                    break
                try:
                    data = json.loads(payload)
                except ValueError:
                    continue
                for choice in data.get("choices") or []:
                    piece = (choice.get("delta") or {}).get("content")
                    if piece:
                        yield piece


# --------------------------------------------------------------- naming
_NAME_BAD = re.compile(r"[^A-Za-z0-9 .,'()&!+]+")
_NAME_SAFE = re.compile(r"^[A-Za-z0-9]")

# Accented Latin letters are transliterated instead of being deleted, so
# "Gödel" becomes "Godel" rather than "G del".
_ACCENTS = {
    "Æ": "AE", "æ": "ae", "Œ": "Oe", "œ": "oe", "Ø": "O", "ø": "o",
    "Ð": "D", "ð": "d", "Þ": "Th", "þ": "th", "ß": "ss", "Ł": "L",
    "ł": "l", "Đ": "D", "đ": "d",
}

_MINOR_WORDS = {
    "a", "an", "and", "as", "at", "but", "by", "for", "from", "in", "into",
    "nor", "of", "on", "onto", "or", "over", "per", "the", "to", "up",
    "via", "vs", "with", "within", "without",
}

# Generic names that add no structure and must never become node folders.
_STOP_NAMES = {
    "other", "others", "miscellaneous", "misc", "general", "introduction",
    "overview", "overviews", "topics", "related", "related topics", "various",
    "notable examples", "other topics", "everything else", "remaining topics",
    "summary", "further reading", "references", "external links", "see also",
    "notes", "bibliography",
}

# Words the model tends to spell out for symbols: "C Plus Plus" is the
# written-out form of "C++", so it is folded back before sanitising. "#" is
# dropped by the allow-list ("C#" -> "C Language", the common plain-English
# spelling), so " sharp" is left alone rather than turned into a dangling "C".
_SYMBOL_WORDS = (
    (" plus plus", "++"), (" plus", "+"),
)


def clean_name(name):
    """Turn a model-proposed name into a plain, display-ready folder name.

    Categories and titles both end up as node directories shown raw to humans,
    so they share this single sanitiser: words separated by spaces, Title Case
    with minor words lowercase, and no characters that are awkward in a path.

    Returns "" when the result would be unusable (empty, or a generic filler
    name such as "Overview").
    """
    name = "".join(_ACCENTS.get(ch, ch) for ch in name)
    name = unicodedata.normalize("NFKD", name)
    name = "".join(ch for ch in name if not unicodedata.combining(ch))
    name = name.replace("/", " and ").replace("\\", " ")
    name = name.replace("_", " ").replace("-", " ")
    # NB: '+' survives _NAME_BAD's allow-list, so "C++" is preserved as a
    # folder name; letters spelled out as words are folded back here.
    lowered = " " + name.casefold()
    for spoken, symbol in _SYMBOL_WORDS:
        lowered = lowered.replace(spoken, symbol)
    name = " ".join(lowered.split())
    name = _NAME_BAD.sub(" ", name)
    words = name.split()
    if not words or not _NAME_SAFE.match(" ".join(words)):
        return ""
    raw = " ".join(words)
    if raw.casefold() in _STOP_NAMES:
        return ""
    last = len(words) - 1
    out = []
    for i, word in enumerate(words):
        lower = word.lower()
        if 0 < i < last and lower in _MINOR_WORDS:
            out.append(lower)
        elif word.islower() or (word.isupper() and not any(c in word for c in "+")):
            # Keep acronyms/cased words as written, but never demolish symbol
            # names: "ML" stays "ML", "C++" stays "C++", "c++" -> "C++".
            out.append(word[:1].upper() + word[1:].lower())
        else:
            out.append(word)
    return " ".join(out)


# --------------------------------------------------------------- generation
def _join_names(names):
    """Render a list of names for a prompt, or '(none)' when empty."""
    return ", ".join(sorted((n for n in names if n), key=str.lower)) or "(none)"


def visible_dirs(abspath):
    """Names of non-hidden subdirectories of a folder."""
    return [
        d for d in os.listdir(abspath)
        if not d.startswith(".") and os.path.isdir(os.path.join(abspath, d))
    ]


def article_path(abspath):
    """Path to the article that belongs to a node directory."""
    return os.path.join(abspath, "article.md")


def article_summary(abspath, limit=900):
    """Short plain-text excerpt of a node's article, for prompting.

    Articles are generated lazily, so a node often has none yet. In that case
    the children gathered under it are used as a summary of what it covers:
    they are the model's own idea of the node's contents.
    """
    path = article_path(abspath)
    text = ""
    if os.path.isfile(path) and os.path.getsize(path) > 0:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    if not text.strip():
        children = visible_dirs(abspath)
        if not children:
            return "(none)"
        return "(article not written yet) already covers: " + _join_names(children)
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"[#*_>]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return (text[:limit] + "...") if len(text) > limit else (text or "(none)")


def sibling_names(relpath):
    """Names of the folders sitting beside `relpath` in its parent."""
    parent = os.path.dirname(relpath)
    parent_abs = os.path.join(ROOT, parent) if parent else ROOT
    if not os.path.isdir(parent_abs):
        return []
    return visible_dirs(parent_abs)


def top_level_names():
    """Names of the existing top-level taxonomy folders."""
    return visible_dirs(ROOT) if os.path.isdir(ROOT) else []


def _category_proposals(data):
    """Extract usable category proposals from a model JSON response."""
    out = []
    for item in data.get("categories") or []:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        description = item.get("description") or ""
        if isinstance(name, str) and name.strip():
            out.append({
                "name": name.strip(),
                "description": str(description).strip(),
            })
    return out


def _clean_names(raw_names, count, *blocked_groups):
    """Sanitise model-proposed names into unique folder names.

    Drops anything unusable or already taken (case-insensitively) and stops
    once `count` distinct names have been kept.
    """
    blocked = {n.casefold() for group in blocked_groups for n in group}
    out, seen = [], set()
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


def generate_categories(path, count, host_url, siblings=(), existing=(), roots=(), summary="(none)"):
    """Ask the model to draft categories, then have it edit the draft into a final set.

    Querying more candidates than needed gives the editor room to merge weak or
    overlapping proposals instead of padding the final response with filler.
    """
    draft_count = count + max(4, count // 3)
    system = prompt("category_system")
    user = prompt(
        "category_user",
        crumbs=_crumbs(path),
        count=draft_count,
        siblings=_join_names(siblings),
        existing=_join_names(existing),
        roots=_join_names(roots),
        summary=summary,
    )
    draft_data = OpenRouter.chat_json(system, user, CATEGORY_TEMPERATURE, host_url)
    draft = _category_proposals(draft_data)
    if not draft:
        return []

    refine_system = prompt("category_refine_system")
    refine_user = prompt(
        "category_refine_user",
        crumbs=_crumbs(path),
        count=count,
        siblings=_join_names(siblings),
        existing=_join_names(existing),
        roots=_join_names(roots),
        summary=summary,
        candidates=json.dumps(draft, ensure_ascii=False, indent=2),
    )
    final_data = OpenRouter.chat_json(
        refine_system, refine_user, CATEGORY_TEMPERATURE, host_url,
    )
    names = [c.get("name", "") for c in _category_proposals(final_data)]
    if not names:  # editor returned nothing usable; keep the best draft names
        names = [c["name"] for c in draft]
    return _clean_names(names, count, siblings, existing, roots)


def generate_titles(path, count, host_url, avoid=(), siblings=(), roots=(), summary="(none)"):
    """Ask the model for child concept names (directories) for a node."""
    system = prompt("titles_system")
    user = prompt(
        "titles_user",
        crumbs=_crumbs(path),
        count=count,
        avoid=_join_names(avoid),
        siblings=_join_names(siblings),
        roots=_join_names(roots),
        summary=summary,
    )
    data = OpenRouter.chat_json(system, user, TITLES_TEMPERATURE, host_url)
    # A node must not sprout a child named after itself.
    blocked = (*avoid, *siblings, *roots, os.path.basename(path))
    return _clean_names(data.get("titles") or [], count, blocked)


def _coverage(name):
    """Lower-case word set of a folder name, ignoring minor words."""
    return {
        w for w in re.findall(r"[A-Za-z0-9]+", name.casefold())
        if w not in _MINOR_WORDS
    }


def _covered(name, existing):
    """True if `name` duplicates an existing sibling or is covered by one.

    Two siblings are duplicates when they cover the same words ("Roman
    Occupation of the Atlas" vs "... of the Atlas Mountains"), when one is a
    word-subset of the other ("Atlas" vs "Atlas Mountains"), or when one is a
    prefix of the other ("Factorisation" vs "Factorisation Algorithms").
    """
    words = _coverage(name)
    folded = name.casefold()
    for other in existing:
        if not other:
            continue
        other_folded = other.casefold()
        other_words = _coverage(other)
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


def _distinct(name, existing, siblings, roots):
    """True if `name` is a new sibling, not a sub-topic of one."""
    return all(not _covered(name, group) for group in (existing, siblings, roots))


def has_children(abspath):
    """True if the node already has child node directories."""
    return bool(visible_dirs(abspath))


def create_node(parent_abs, name, taken=()):
    """Create a child node directory with an empty article.md stub.

    Returns the created name, or None when the name is unusable or already in
    use. This is the single choke point for node creation, so generic names and
    names that are already taken are rejected here rather than in each caller.
    `taken` adds further names (e.g. siblings of the parent) to reject
    against; comparisons are case-insensitive and cover containment.
    """
    name = name.strip()
    if not name or name.casefold() in _STOP_NAMES:
        return None
    if len(name.encode()) > 255 or name.startswith("."):
        return None
    try:
        names = os.listdir(parent_abs)
    except OSError:
        names = []
    if _covered(name, [*names, *taken]):
        return None
    node_abs = os.path.join(parent_abs, name)
    if os.path.exists(node_abs):
        return None
    os.makedirs(node_abs)
    open(article_path(node_abs), "w", encoding="utf-8").close()
    return name


def ensure_children(abspath, relpath, host_url):
    """Populate an empty node with generated child concept directories.

    Both structural categories and specific article-sized topics become child
    directories, each with an empty article.md stub. Their own articles and
    children are generated lazily when the viewer opens or expands them.
    """
    with _lock_for(abspath + "#dir"):
        # Re-check under the lock: another request may have filled it already.
        if has_children(abspath):
            return
        depth = len([p for p in relpath.split("/") if p])
        if depth >= MAX_DEPTH:
            return  # hard cap: the deepest node stays a leaf
        siblings = sibling_names(relpath)
        roots = top_level_names()
        existing = visible_dirs(abspath)
        summary = article_summary(abspath)
        for name in generate_categories(
            relpath, MAX_CATEGORIES, host_url,
            siblings=siblings, existing=existing, roots=roots, summary=summary,
        ):
            create_node(abspath, name, taken=siblings)
        avoid = [*existing, *visible_dirs(abspath)]
        for title in generate_titles(
            relpath, MAX_ARTICLES, host_url,
            avoid=avoid, siblings=siblings, roots=roots, summary=summary,
        ):
            create_node(abspath, title, taken=siblings)


def ensure_tree_node(abspath, relpath, host_url):
    """Prepare a node for tree browsing, growing it on first access.

    This is the lazy-loading policy shared by the web tree and the MCP
    `list_children` tool: make sure the node has an article stub, and if it has
    no children yet, ask the model for some. Generation errors are swallowed so
    the caller can still show whatever already exists.
    """
    if not relpath:
        return
    path = article_path(abspath)
    if not os.path.exists(path):
        open(path, "w", encoding="utf-8").close()
    if not has_children(abspath):
        try:
            ensure_children(abspath, relpath, host_url)
        except Exception:
            pass  # fall through and show whatever exists


def ensure_article_stream(abspath, relpath, host_url):
    """Generate a node's article on first access, yielding text as it streams.

    The full text is buffered here (not in the browser) so the file is only written
    once complete; concurrent viewers of the same article share the work.
    """
    path = article_path(abspath)
    with _lock_for(path):
        if os.path.isfile(path) and os.path.getsize(path) > 0:
            with open(path, encoding="utf-8") as f:
                yield f.read()
            return
        title = os.path.basename(abspath)
        children = visible_dirs(abspath)
        user = prompt(
            "article_user",
            title=title,
            crumbs=_crumbs(os.path.dirname(relpath)),
            children=_join_names(children),
        )
        chunks = []
        for piece in OpenRouter.stream(prompt("article_system"), user, ARTICLE_TEMPERATURE, host_url):
            chunks.append(piece)
            yield piece
        text = "".join(chunks).strip() + "\n"
        if not text.strip():
            raise RuntimeError("empty response from model")
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)


def ensure_article(abspath, relpath, host_url):
    """Return a node's article, generating it first if necessary."""
    return "".join(ensure_article_stream(abspath, relpath, host_url))
