#!/usr/bin/env python3
"""Offline search and retrieval over the vendored Modern Web Guidance guides.

Replaces upstream's `npx -y modern-web-guidance@latest` CLI: no network, no
package download, no telemetry. Python 3.9+ standard library only.

Usage:
  mwg.py search "<2-5 word query>" [--limit N] [--min-score S]
  mwg.py retrieve <id>[,<id>...]
  mwg.py list [--category CATEGORY]

search prints a JSON list of {"id", "category", "description"}, best first.
retrieve prints each guide, with upstream's npx cross-references rewritten to
this script. Exit codes: 0 ok, 1 nothing found / unknown id, 2 usage error.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
GUIDES_DIR = SKILL_DIR / "guides"

# Field weights for the bag of words each guide is indexed under.
WEIGHTS = {"id": 4.0, "title": 3.0, "overview": 2.0, "headings": 1.0, "body": 0.25}
K1, B = 1.2, 0.75
DEFAULT_LIMIT = 5
# Best top score below this means no guide covers the query (tuned on
# upstream's agent query set: drops no in-domain query there).
MIN_SCORE = 2.0
MIN_COVERAGE = 0.5
# Agent harnesses middle-truncate tool output above ~10 KB, so a larger
# guide is handed over as a file path to read in full instead.
INLINE_LIMIT = 9500
# Results scoring below this fraction of the best hit are dropped, so a
# one-hit query does not drag four unrelated guides into context.
RELATIVE_CUTOFF = 0.35

STOPWORDS = set(
    "a an and are as at be by for from how i in into is it of on or that the this "
    "to use using with without when what which my your our can do does via vs".split()
)
# Small, explicit synonym table for words agents use that guides phrase
# differently. Keep it short: each entry is a recall fix, not a thesaurus.
SYNONYMS = {
    "modal": ["dialog"],
    "popup": ["popover", "dialog"],
    "tooltip": ["popover", "anchor", "hovercard"],
    "dropdown": ["menu", "select", "popover"],
    "toast": ["notification"],
    "snackbar": ["toast", "notification"],
    "lightbox": ["dialog"],
    "drawer": ["navigation", "drawer"],
    "sidebar": ["navigation", "drawer"],
    "hamburger": ["navigation", "drawer", "menu"],
    "spinner": ["loading", "progress"],
    "loader": ["loading", "spinner", "progress"],
    "darkmode": ["dark", "color", "scheme"],
    "theme": ["color", "scheme"],
    "lazy": ["loading"],
    "lazyload": ["lazy", "loading"],
    "img": ["image"],
    "pic": ["image"],
    "masonry": ["grid", "lanes"],
    "sticky": ["sticky", "position"],
    "autocomplete": ["autofill"],
    "a11y": ["accessibility"],
    "cwv": ["lcp", "inp", "cls"],
    "xss": ["sanitize", "sanitization", "security"],
    "login": ["sign", "passkey", "autofill"],
    "signin": ["sign", "passkey", "autofill"],
    "carousel": ["carousel", "scroll", "snap"],
    "slider": ["carousel", "range"],
    "accordion": ["accordion", "details"],
    "collapse": ["details", "accordion"],
    "animate": ["animation", "transition"],
    "animation": ["animate", "transition"],
}

NPX_REF = re.compile(
    r'npx -y modern-web-guidance@latest retrieve "([^"]+)"'
)


def stem(word: str) -> str:
    for suffix in ("ations", "ation", "ings", "ing", "ies", "ed", "es", "s"):
        if len(word) > len(suffix) + 3 and word.endswith(suffix):
            if suffix == "ies":
                return word[: -3] + "y"
            return word[: -len(suffix)]
    return word


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [stem(w) for w in words if w not in STOPWORDS and len(w) > 1]


def expand_query(text: str) -> list[str]:
    raw = re.findall(r"[a-z0-9]+", text.lower())
    terms: list[str] = []
    for w in raw:
        if w in STOPWORDS:
            continue
        terms.append(w)
        terms.extend(SYNONYMS.get(w, []))
    seen: list[str] = []
    for t in (stem(t) for t in terms if len(t) > 1):
        if t not in seen:
            seen.append(t)
    return seen


def parse_guide(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    title = ""
    headings: list[str] = []
    for line in lines:
        m = re.match(r"^(#{1,3})\s+(.*)", line)
        if not m:
            continue
        if m.group(1) == "#" and not title:
            title = m.group(2).strip()
        elif len(m.group(1)) > 1:
            headings.append(m.group(2).strip())
    overview = ""
    m = re.search(r"^## Overview\s*\n+(.+?)(?:\n\s*\n|\Z)", text, re.M | re.S)
    if m:
        overview = m.group(1)
    else:
        # First prose paragraph after the title.
        for para in re.split(r"\n\s*\n", text):
            para = para.strip()
            if para and not para.startswith(("#", "```", "|", "-", ">", "<")) and not re.match(r"\d+\.", para):
                overview = para
                break
    overview = re.sub(r"\s+", " ", overview).strip()
    return {
        "id": path.stem,
        "category": path.parent.name,
        "path": path,
        "title": title,
        "overview": overview,
        "headings": " ".join(headings),
        "body": text,
    }


# Broad discipline guides: retrieved alongside the specific guides, so search
# labels them as such instead of quoting an arbitrary paragraph.
DISCIPLINE = {"html", "css", "js", "forms", "accessibility", "color", "performance",
              "security", "typography", "privacy", "webmcp"}


def describe(guide: dict, limit: int = 280) -> str:
    if guide["id"] in DISCIPLINE:
        return f"Broad discipline guide ({guide['title']}): DOs and DON'Ts for the whole area. Retrieve it alongside the specific guide."
    desc = NPX_REF.sub(lambda m: m.group(1), guide["overview"]) or guide["title"]
    desc = re.sub(r"\s*\(via `[^`]*`\)", "", desc)
    if len(desc) <= limit:
        return desc
    cut = desc[:limit]
    stop = cut.rfind(". ")
    return cut[: stop + 1] if stop > 80 else cut.rstrip() + "…"


class Index:
    def __init__(self, guides_dir: Path = GUIDES_DIR):
        paths = sorted(p for p in guides_dir.rglob("*.md") if p.name != "README.md")
        self.guides = {p.stem: parse_guide(p) for p in paths}
        self.tf: dict[str, Counter] = {}
        self.length: dict[str, float] = {}
        df: Counter = Counter()
        for gid, g in self.guides.items():
            bag: Counter = Counter()
            fields = dict(g)
            fields["id"] = gid.replace("-", " ")
            for field, weight in WEIGHTS.items():
                for tok in tokenize(fields[field]):
                    bag[tok] += weight
            self.tf[gid] = bag
            self.length[gid] = sum(bag.values())
            df.update(bag.keys())
        n = len(self.guides) or 1
        self.avg_len = sum(self.length.values()) / n
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}

    def score(self, gid: str, terms: list[str]) -> float:
        bag, length, s = self.tf[gid], self.length[gid], 0.0
        for t in terms:
            f = bag.get(t)
            if not f:
                continue
            s += self.idf[t] * f * (K1 + 1) / (f + K1 * (1 - B + B * length / self.avg_len))
        return s

    def search(self, query: str, limit: int = DEFAULT_LIMIT, min_score: float = MIN_SCORE) -> list[dict]:
        terms = expand_query(query)
        if not terms:
            return []
        scored = [(self.score(gid, terms), gid) for gid in self.guides]
        scored = [x for x in scored if x[0] > min_score]
        scored.sort(key=lambda x: (-x[0], x[1]))
        if not scored:
            return []
        top = scored[0][0]
        # Out-of-scope gate: the best guide must contain at least half of the
        # words the caller typed (synonyms don't count toward coverage).
        typed = {stem(w) for w in re.findall(r"[a-z0-9]+", query.lower()) if w not in STOPWORDS and len(w) > 1}
        if typed:
            covered = sum(1 for t in typed if t in self.tf[scored[0][1]])
            if covered / len(typed) < MIN_COVERAGE:
                return []
        scored = [x for x in scored if x[0] >= top * RELATIVE_CUTOFF][:limit]
        return [
            {"id": gid, "category": self.guides[gid]["category"], "description": describe(self.guides[gid])}
            for _, gid in scored
        ]

    def retrieve(self, gid: str) -> str:
        g = self.guides[gid]
        text = g["path"].read_text(encoding="utf-8")
        return NPX_REF.sub(lambda m: f'mwg.py retrieve "{m.group(1)}"', text)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mwg.py", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
    s.add_argument("--min-score", type=float, default=MIN_SCORE)
    r = sub.add_parser("retrieve")
    r.add_argument("ids")
    l = sub.add_parser("list")
    l.add_argument("--category")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0

    if not GUIDES_DIR.is_dir():
        print(f"guides folder missing: {GUIDES_DIR}", file=sys.stderr)
        return 2
    idx = Index()

    if args.cmd == "search":
        hits = idx.search(args.query, args.limit, args.min_score)
        print(json.dumps(hits, indent=2))
        return 0 if hits else 1
    if args.cmd == "list":
        rows = [
            {"id": gid, "category": g["category"], "description": describe(g, 140)}
            for gid, g in sorted(idx.guides.items())
            if not args.category or g["category"] == args.category
        ]
        print(json.dumps(rows, indent=2))
        return 0 if rows else 1
    ids = [i.strip() for i in args.ids.split(",") if i.strip()]
    missing = [i for i in ids if i not in idx.guides]
    if missing:
        print(f"unknown guide id(s): {', '.join(missing)}. Run `mwg.py search` first.", file=sys.stderr)
        return 1
    to_file = not sys.stdout.isatty() and Path(f"/proc/self/fd/1").resolve().is_file()
    printed = 0  # bytes already printed inline; the limit applies to the whole response
    for i, gid in enumerate(ids):
        if i:
            print("\n\n---\n")
        g = idx.guides[gid]
        body = idx.retrieve(gid)
        size = len(body.encode("utf-8"))
        if printed + size > INLINE_LIMIT and not to_file:
            print(
                f"Guide `{gid}` ({size // 1024} KB) would push this response past the length agents can read untruncated.\n"
                f"Read this file in full with your file-reading tool (all line ranges): {g['path']}\n"
                f'Inside it, a reference like `npx -y modern-web-guidance@latest retrieve "<id>"` means: '
                f'run `mwg.py retrieve "<id>"`. Never run npx for it.'
            )
            continue
        print(f"<!-- guide: {gid} ({g['category']}) -->")
        print(body)
        printed += size
    return 0


if __name__ == "__main__":
    sys.exit(main())
