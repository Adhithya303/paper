"""Identifier-matching channel: I1 (exact normalized), I2 (partial-aware), and I_raw (E8 ablation).

Rules R1-R5 are documented and dev-justified in identifier_channel.md.
"""
from __future__ import annotations

import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "extraction"))
from extractor import extract  # noqa: E402

RE_CODE_SHORT = re.compile(r"\b(?:code|status|http)[ _/-]?([1-5]\d{2})\b|\b([1-5]\d{2})\s+(?:status|code|error)\b", re.I)
RE_CAMEL_SPLIT_1 = re.compile(r"([a-z0-9])([A-Z])")
RE_CAMEL_SPLIT_2 = re.compile(r"([A-Z]+)([A-Z][a-z])")
RE_QUERY_TOK = re.compile(r"[a-z0-9_./\-]+")


def split_camel(s: str) -> str:
    t = RE_CAMEL_SPLIT_1.sub(r"\1 \2", s)
    t = RE_CAMEL_SPLIT_2.sub(r"\1 \2", t)
    return t.lower()


def generate_aliases(d: dict, low_word_df: Counter[str], max_single_df: int = 50) -> set[str]:
    """Generate partial aliases for one extracted passage identifier (Rules R1-R5)."""
    aliases: set[str] = set()
    typ = d["type"]
    surf = d["surface"]
    key = d["key"]

    def add_alias(a: str):
        a = re.sub(r"\s+", " ", a.strip().lower())
        if not a or a == key:
            return
        # Guard: single-word aliases must be reasonably specific (not common English words)
        if " " not in a and "/" not in a and "_" not in a:
            if len(a) < 4 or low_word_df.get(a, 0) > max_single_df:
                return
        aliases.add(a)

    # R1: Path canonicalization
    if typ == "path":
        stripped = surf.lstrip("/").rstrip("./")
        no_braces = re.sub(r"[{}]", "", stripped)
        add_alias(stripped)
        add_alias(no_braces)
        if "/" in no_braces:
            add_alias(no_braces.replace("/", " "))

    # R2: Function & dotted-name folding
    if typ == "function":
        base = re.sub(r"\(.*\)$", "", surf)
        if "." in base:
            add_alias(base.replace(".", " "))
            leaf = base.rsplit(".", 1)[-1]
            if len(leaf) >= 5:
                add_alias(leaf)
        if "_" in base:
            parts = [p for p in base.strip("_").split("_") if p]
            if len(parts) >= 2:
                add_alias(" ".join(parts))

    # R3: snake_case space-folding
    if typ == "snake_case":
        parts = [p for p in surf.strip("_").split("_") if p]
        if len(parts) >= 2:
            add_alias(" ".join(parts))

    # R4: camelCase / PascalCase hump-splitting (lowercase key already in exact index)
    if typ == "camelCase":
        humps = split_camel(surf)
        if " " in humps:
            add_alias(humps)

    # R5: Status code shorthand is handled on the query side -> maps directly to exact key http_NNN
    return aliases


class IdentifierIndex:
    """Inverted index over passage identifiers supporting I1 (exact), I2 (partial), and I_raw (unnormalized)."""

    def __init__(self, passages: list[dict], mode: str = "I2", alias_weight: float = 0.8,
                 max_single_df: int = 50, max_single_low_df: int | None = None):
        assert mode in ("I1", "I2", "I_raw")
        self.mode = mode
        self.alias_weight = alias_weight
        self.max_single_low_df = max_single_low_df
        self.pids = [p["passage_id"] for p in passages]
        self.n_docs = len(passages)

        # Exact (or raw) postings: key -> list of doc indices
        self.exact_postings: dict[str, list[int]] = defaultdict(list)
        self.alias_postings: dict[str, list[int]] = defaultdict(list)

        # Compute lowercase word df for single-token alias precision guard
        low_word_df: Counter[str] = Counter()
        if mode == "I2":
            for p in passages:
                for w in set(re.findall(r"\b[a-z]{3,}\b", p["text"])):
                    low_word_df[w] += 1
        self.low_word_df = low_word_df

        for doc_idx, p in enumerate(passages):
            ids = p["identifiers_extracted"]
            if mode == "I_raw":
                for surf in {d["surface"] for d in ids}:
                    self.exact_postings[surf].append(doc_idx)
            else:
                exact_keys = {d["key"] for d in ids}
                for k in exact_keys:
                    self.exact_postings[k].append(doc_idx)
                if mode == "I2":
                    aliases: set[str] = set()
                    for d in ids:
                        aliases |= generate_aliases(d, low_word_df, max_single_df=max_single_df)
                    for a in aliases:
                        self.alias_postings[a].append(doc_idx)

        self.exact_idf = {k: math.log((self.n_docs + 1) / (len(v) + 1)) + 1.0 for k, v in self.exact_postings.items()}
        self.alias_idf = {k: math.log((self.n_docs + 1) / (len(v) + 1)) + 1.0 for k, v in self.alias_postings.items()}

    def _query_keys(self, query: str, stop: set[str]) -> tuple[set[str], set[str]]:
        if self.mode == "I_raw":
            return {d["surface"] for d in extract(query, drop_external_paths=False)}, set()

        q_ids = extract(query, drop_external_paths=False)
        exact_q = {d["key"] for d in q_ids}
        if self.mode == "I1":
            return exact_q, set()

        # R5: status shorthand ("409 status", "code 409", "status 409")
        for m in RE_CODE_SHORT.finditer(query):
            code = m.group(1) or m.group(2)
            exact_q.add(f"http_{code}")

        # Candidate tokens/n-grams for partial alias matching (preserving slashes & hyphens)
        raw_toks = [t.strip(".,;:?!'\"()") for t in RE_QUERY_TOK.findall(query.lower())]
        toks = [t for t in raw_toks if t and t not in stop]

        alias_q: set[str] = set()
        # 1..5-grams over filtered query tokens
        n = len(toks)
        for i in range(n):
            for L in range(1, min(6, n - i + 1)):
                phrase = " ".join(toks[i:i + L])
                if phrase in self.alias_postings:
                    alias_q.add(phrase)
                # Also check direct lowercase match in exact_postings (e.g., "baseheader" or "mbox" or "connection_lost")
                if L == 1 and phrase in self.exact_postings and phrase not in exact_q:
                    # Only match single token against exact_postings if it's an identifier-like token (not common word)
                    if len(phrase) >= 4 and len(self.exact_postings[phrase]) <= 50:
                        if self.max_single_low_df is None or self.low_word_df.get(phrase, 0) <= self.max_single_low_df:
                            alias_q.add(phrase)
                # Also check joined without spaces (e.g., "base header" -> "baseheader", "timerfd gettime" -> "timerfd_gettime")
                if L >= 2:
                    joined_under = "_".join(toks[i:i + L])
                    if joined_under in self.exact_postings:
                        exact_q.add(joined_under)
                    joined_flat = "".join(toks[i:i + L])
                    if len(joined_flat) >= 6 and joined_flat in self.exact_postings:
                        exact_q.add(joined_flat)
                    joined_slash = "/" + "/".join(toks[i:i + L])
                    if joined_slash in self.exact_postings:
                        exact_q.add(joined_slash)
        # Slash-stripped single token -> check with leading slash in exact_postings (e.g., "bin/echo" -> "/bin/echo")
        for t in toks:
            if "/" in t and ("/" + t.lstrip("/")) in self.exact_postings:
                exact_q.add("/" + t.lstrip("/"))

        return exact_q, alias_q

    def retrieve_one(self, query: str, stop: set[str], top_k: int = 100) -> dict[str, float]:
        exact_q, alias_q = self._query_keys(query, stop)
        scores: dict[int, float] = defaultdict(float)

        for k in exact_q:
            postings = self.exact_postings.get(k)
            if postings:
                w = self.exact_idf[k]
                for idx in postings:
                    scores[idx] += w

        if self.mode == "I2":
            for a in alias_q:
                if a in self.alias_postings:
                    w = self.alias_weight * self.alias_idf[a]
                    for idx in self.alias_postings[a]:
                        scores[idx] += w
                elif a in self.exact_postings and a not in exact_q:
                    w = self.alias_weight * self.exact_idf[a]
                    for idx in self.exact_postings[a]:
                        scores[idx] += w

        if not scores:
            return {}
        top = sorted(scores.items(), key=lambda x: (-x[1], x[0]))[:top_k]
        return {self.pids[idx]: float(sc) for idx, sc in top}

    def retrieve_batch(self, queries: list[dict], stop: set[str], top_k: int = 100) -> dict[str, dict[str, float]]:
        return {q["query_id"]: self.retrieve_one(q["query"], stop, top_k=top_k) for q in queries}
