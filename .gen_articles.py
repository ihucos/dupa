#!/usr/bin/env python3
"""Generate empty article files (natural encyclopedia titles) for leaf dirs in ./taxonomy.

Uses DeepSeek API. Runs concurrently per top-level category with checkpointing in /tmp/artgen/.
"""
import json
import os
import re
import sys
import threading
import time
import urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "taxonomy")
OUT = "/tmp/artgen"
os.makedirs(OUT, exist_ok=True)
KEY = os.environ["DEEPSEEK_API_KEY"]
MODEL = os.environ.get("ARTGEN_MODEL", "deepseek-flash")
CHUNK = int(os.environ.get("ARTGEN_CHUNK", "40"))

SYSTEM = (
    "You generate encyclopedia article titles. Output strictly valid JSON only, no prose, no markdown fences."
)

TEMPLATE = """For each leaf directory path listed below (a node in a universal world-knowledge taxonomy), produce encyclopedia-style article titles about topics that belong in that exact node.

Rules:
- Titles are natural encyclopedia article names in Title Case with spaces, like "Gödel's Incompleteness Theorems", "Great Barrier Reef", "Bread Fermentation". Never camel_case or snake_case, never contain "/" or file extensions.
- Be concrete and specific to the node and its parent context; mix seminal concepts, key works/theorems/laws, notable people, species, places, events, instruments, techniques, standards, movements, as appropriate for the subject area.
- Disambiguate with parentheses when a bare name would be ambiguous, e.g. "Mercury (Planet)", "Monopoly (Game)", "Trinity (Nuclear Test)".
- Do not just repeat the node's own name. Avoid vague titles like "Overview" or "History of X" unless genuinely a notable article.
- Count per node: 8-16 for broad nodes, 6-10 for mid nodes, 4-6 for very narrow nodes. No duplicates within a node.
- ASCII only except allow accented letters where the proper name requires them (e.g. Gödel). No quotes, no newlines inside titles.

Return a JSON object mapping each given path string exactly to an array of titles. Return all paths, nothing else.

PATHS:
{paths}
"""


def leaves():
    out = []
    for dirpath, dirnames, _ in os.walk(ROOT):
        if not dirnames:
            out.append(os.path.relpath(dirpath, ROOT))
    return sorted(out)


BAD = re.compile(r'[/\\:*?"<>|\x00-\x1f]')
SAFE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 .,'()\-&!+]*$")


def clean(t):
    t = t.replace("/", " and ").replace("\\", " ")
    t = BAD.sub("", t).strip().rstrip(".")
    t = re.sub(r"\s+", " ", t)
    return t


def call(paths, tries=6):
    prompt = TEMPLATE.format(paths="\n".join(paths))
    body = json.dumps(
        {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": prompt},
            ],
            "response_format": {"type": "json_object"},
            "max_tokens": 200000,
            "temperature": 0.8,
        }
    ).encode()
    for i in range(tries):
        try:
            req = urllib.request.Request(
                "https://api.deepseek.com/chat/completions",
                data=body,
                headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=1800) as r:
                data = json.load(r)
            txt = data["choices"][0]["message"]["content"]
            txt = re.sub(r"^```(json)?|```$", "", txt.strip(), flags=re.M).strip()
            return json.loads(txt)
        except Exception as e:
            print(f"  retry {i+1}: {type(e).__name__} {str(e)[:200]}", flush=True)
            time.sleep(5 * (i + 1))
    raise RuntimeError("chunks failed")


def run_category(cat, paths, results):
    done = set(results.setdefault(cat, {}))
    todo = [p for p in paths if p not in done]
    for i in range(0, len(todo), CHUNK):
        batch = todo[i : i + CHUNK]
        print(f"[{cat}] chunk {i//CHUNK+1}: {len(batch)} paths", flush=True)
        got = call(batch)
        for p in batch:
            titles = [clean(t) for t in got.get(p, []) if isinstance(t, str)]
            titles = [t for t in titles if t and SAFE.match(t)]
            seen, uniq = set(), []
            for t in titles:
                k = t.lower()
                if k not in seen:
                    seen.add(k)
                    uniq.append(t)
            results[cat][p] = uniq
        with open(os.path.join(OUT, f"{cat}.json"), "w") as f:
            json.dump(results[cat], f, indent=1)
    print(f"[{cat}] done", flush=True)


def main():
    all_leaves = leaves()
    cats = {}
    for p in all_leaves:
        cats.setdefault(p.split(os.sep)[0], []).append(p)
    if len(sys.argv) > 1:
        only = set(sys.argv[1:])
        cats = {k: v for k, v in cats.items() if k in only}
        all_leaves = [p for p in all_leaves if p.split(os.sep)[0] in only]
    results = {}
    threads = []
    for cat, paths in cats.items():
        f = os.path.join(OUT, f"{cat}.json")
        results[cat] = json.load(open(f)) if os.path.exists(f) else {}
        th = threading.Thread(target=run_category, args=(cat, paths, results))
        th.start()
        threads.append(th)
    for th in threads:
        th.join()
    # apply
    made = bad = 0
    for cat, mapping in results.items():
        for path, titles in mapping.items():
            d = os.path.join(ROOT, path)
            if not os.path.isdir(d):
                print("missing dir", path)
                bad += 1
                continue
            for t in titles:
                fn = t + ".md"
                if len(fn.encode()) > 255:
                    bad += 1
                    continue
                fp = os.path.join(d, fn)
                if not os.path.exists(fp):
                    open(fp, "w").close()
                    made += 1
    covered = sum(len(m) for m in results.values())
    empty = [p for p in all_leaves if results.get(p.split(os.sep)[0], {}).get(p) is None]
    print(f"created {made} files, skipped {bad}, covered {covered}/{len(all_leaves)} leaves")
    if empty:
        print("uncovered:", len(empty), empty[:10])


if __name__ == "__main__":
    main()
