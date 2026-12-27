"""Build Week 2 benchmark (Q-exact, Q-partial, Q-paraphrase, Q-control) and freeze splits/test_ids.txt.

Usage: python benchmark/build_benchmark.py
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "corpus"))
sys.path.insert(0, str(ROOT / "extraction"))
from extractor import TYPES, extract, normalize  # noqa: E402
from loader import load_all_passages  # noqa: E402

SEED = 42
SKIP_PAGES = re.compile(r"release-notes|fastapi-people|external-links|contributing|management|sponsor|newsletter|_llm-test")
EXACT_TEMPLATES = [
    "what does {x} mean",
    "find {x}",
    "how to use {x}",
    "where is {x} documented",
]
PARTIAL_TEMPLATES = [
    "how to use {x}",
    "what does {x} mean",
    "where is {x} documented",
    "find {x}",
]
CONTROL_TEMPLATES = [
    "how does {topic} work",
    "explain {topic}",
    "what are the concepts behind {topic}",
    "overview of {topic}",
]
GENERIC_KEYS = {
    "get", "post", "put", "delete", "run", "main", "print", "len", "str", "int", "dict", "list",
    "open", "app", "func", "id", "foo", "bar", "baz", "/", "/docs", "/items", "/users", "/redoc",
    "/api", "/app", "/static", "api", "http", "url", "faq", "cli", "ide", "os", "ui", "ai",
}
GENERIC_HEADINGS = {
    "introduction", "examples", "example", "notes", "note", "references", "reference", "summary",
    "recap", "conclusion", "overview", "security considerations", "iana considerations",
    "normative references", "informative references", "acknowledgments", "acknowledgements",
    "changes from previous rfcs", "see also", "glossary", "index", "contents", "table of contents",
    "tip", "warning", "details", "check it", "run it", "install", "requirements", "other",
}


def norm_words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def has_8gram_overlap(query: str, passage: str) -> bool:
    qw = norm_words(query)
    if len(qw) < 8:
        return False
    pw = norm_words(passage)
    if len(pw) < 8:
        return False
    p_grams = {tuple(pw[i:i + 8]) for i in range(len(pw) - 7)}
    return any(tuple(qw[i:i + 8]) in p_grams for i in range(len(qw) - 7))


def make_partial_variant(id_type: str, surface: str, rng: random.Random) -> str:
    """Rule-based partial/variant form of an identifier (Step 4 spec)."""
    if id_type == "status_code":
        m = re.search(r"[1-5]\d\d", surface)
        code = m.group(0) if m else surface
        return rng.choice([f"{code} status", f"status {code}", f"code {code}"])
    if id_type == "path":
        # drop leading slash and braces
        s = surface.lstrip("/").rstrip("/")
        s = re.sub(r"[{}]", "", s)
        return rng.choice([s.replace("/", " "), s])
    if id_type == "function":
        # drop parentheses and/or split dotted prefix
        s = re.sub(r"\(.*\)$", "", surface)
        if "." in s:
            return rng.choice([s.replace(".", " "), s.split(".")[-1]])
        return s.replace("_", " ") if "_" in s else s
    if id_type == "snake_case":
        s = surface.strip("_")
        parts = [p for p in s.split("_") if p]
        return " ".join(parts).lower() if len(parts) >= 2 else s.lower()
    if id_type == "camelCase":
        # alternate between lower-cased camelCase and hump-split lowercase words
        split_humps = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", surface)
        split_humps = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", split_humps).lower()
        return rng.choice([surface.lower(), split_humps])
    if id_type == "acronym":
        return surface.rstrip("s").lower()
    return surface.lower()


def clean_heading(h: str) -> str:
    # Strip markdown anchor tags { #... }, RST roles :mod:`!foo`, section numbers "1.2.3. ", backticks/asterisks
    h = re.sub(r"\{#[^}]*\}|\{\s*#[^}]*\}", "", h)
    h = re.sub(r":[a-z]+:`!?([^`]+)`", r"\1", h)
    h = re.sub(r"^\d+(?:\.\d+)*\.?\s+|^Appendix\s+[A-Z]\.?\s+", "", h)
    h = re.sub(r"[`*_~]+", "", h)
    h = re.sub(r"\s+", " ", h).strip(" :-.")
    return h


def main():
    rng = random.Random(SEED)
    ps = load_all_passages(ROOT)
    by_pid = {p["passage_id"]: p for p in ps}
    psplit = json.loads((ROOT / "splits" / "page_splits.json").read_text(encoding="utf-8"))

    # Document frequency of every normalized identifier key across the ENTIRE corpus
    id_df: Counter[str] = Counter()
    low_word_df: Counter[str] = Counter()
    for p in ps:
        for k in {d["key"] for d in p["identifiers_extracted"]}:
            id_df[k] += 1
        for w in set(re.findall(r"\b[a-z]{2,}\b", p["text"])):
            low_word_df[w] += 1

    rejections: list[dict] = []

    def reject(qtype: str, pid: str, reason: str, detail: str = "", query: str = ""):
        rejections.append({
            "query_type": qtype,
            "passage_id": pid,
            "reason": reason,
            "detail": detail,
            "query": query,
        })

    # Collect eligible (split, type) candidates and log rejections for df>3 / generic / excluded pages
    eligible_id_cands: dict[tuple[str, str], list[tuple[dict, dict]]] = defaultdict(list)
    # Sampled rejection logging: check every unique (passage, key)
    for p in ps:
        pid = p["passage_id"]
        sp = psplit[f"{p['corpus']}::{p['source_page']}"]
        if SKIP_PAGES.search(p["source_page"]):
            if p["identifiers_extracted"]:
                reject("Q-exact/Q-partial", pid, "excluded_page", p["source_page"])
            continue
        seen_k = set()
        for d in p["identifiers_extracted"]:
            k = d["key"]
            if k in seen_k:
                continue
            seen_k.add(k)
            if k in GENERIC_KEYS or len(d["surface"]) < 4:
                reject("Q-exact/Q-partial", pid, "generic_identifier", d["surface"])
                continue
            if d["type"] == "acronym" and low_word_df[k] > 2:
                reject("Q-exact/Q-partial", pid, "generic_acronym_is_common_word", d["surface"])
                continue
            if id_df[k] > 3:
                reject("Q-exact/Q-partial", pid, "id_df_gt_3", f"{d['surface']} (df={id_df[k]})")
                continue
            eligible_id_cands[(sp, d["type"])].append((p, d))

    queries: list[dict] = []
    qid_counter = 0

    def add_query(sp: str, qtype: str, method: str, p: dict, qtext: str,
                  id_type: str | None = None, surface: str | None = None, key: str | None = None) -> bool:
        nonlocal qid_counter
        if has_8gram_overlap(qtext, p["text"]):
            reject(qtype, p["passage_id"], "8gram_overlap", "", qtext)
            return False
        if qtype != "Q-control" and key is not None and id_df[key] > 3:
            reject(qtype, p["passage_id"], "id_df_gt_3", f"{key} (df={id_df[key]})", qtext)
            return False
        if qtype == "Q-control" and extract(qtext):
            reject(qtype, p["passage_id"], "control_has_identifier", str([d["surface"] for d in extract(qtext)]), qtext)
            return False
        qid_counter += 1
        queries.append({
            "query_id": f"q{qid_counter:04d}",
            "split": sp,
            "query_type": qtype,
            "method": method,
            "corpus": p["corpus"],
            "source_page": p["source_page"],
            "relevant_passage_id": p["passage_id"],
            "id_type": id_type,
            "identifier_surface": surface,
            "identifier_key": key,
            "identifier_df": id_df[key] if key is not None else 0,
            "query": qtext,
        })
        return True

    # 1. Q-exact and Q-partial: targets per split (train: 180, dev: 90, test: 90 each)
    targets = {"train": 180, "dev": 90, "test": 90}
    used_exact_pids: set[str] = set()
    used_exact_keys: set[str] = set()
    used_partial_pids: set[str] = set()
    used_partial_keys: set[str] = set()

    for qtype, method, templates, used_p, used_k in [
        ("Q-exact", "template", EXACT_TEMPLATES, used_exact_pids, used_exact_keys),
        ("Q-partial", "rule", PARTIAL_TEMPLATES, used_partial_pids, used_partial_keys),
    ]:
        for sp in ("train", "dev", "test"):
            target = targets[sp]
            per_t = target // len(TYPES)
            got_sp = 0
            # First pass: balanced per identifier type
            for t in TYPES:
                pool = eligible_id_cands[(sp, t)][:]
                rng.shuffle(pool)
                got_t = 0
                for p, d in pool:
                    if got_t >= per_t:
                        break
                    if p["passage_id"] in used_p or d["key"] in used_k:
                        continue
                    term = d["surface"] if qtype == "Q-exact" else make_partial_variant(t, d["surface"], rng)
                    qtext = rng.choice(templates).format(x=term)
                    if add_query(sp, qtype, method, p, qtext, t, d["surface"], d["key"]):
                        used_p.add(p["passage_id"])
                        used_k.add(d["key"])
                        got_t += 1
                        got_sp += 1
            # Second pass: fill any shortfall round-robin across types with remaining candidates
            for t in TYPES * 30:
                if got_sp >= target:
                    break
                pool = eligible_id_cands[(sp, t)][:]
                rng.shuffle(pool)
                for p, d in pool:
                    if p["passage_id"] in used_p or d["key"] in used_k:
                        continue
                    term = d["surface"] if qtype == "Q-exact" else make_partial_variant(t, d["surface"], rng)
                    qtext = rng.choice(templates).format(x=term)
                    if add_query(sp, qtype, method, p, qtext, t, d["surface"], d["key"]):
                        used_p.add(p["passage_id"])
                        used_k.add(d["key"])
                        got_sp += 1
                        break

    # 2. Q-paraphrase: hand-written (75 passages, 25/25/25)
    hw_path = ROOT / "benchmark" / "handwritten_paraphrases.json"
    hw_items = json.loads(hw_path.read_text(encoding="utf-8"))
    for item in hw_items:
        p = by_pid[item["passage_id"]]
        sp = psplit[f"{p['corpus']}::{p['source_page']}"]
        qtext = item["query"]
        # Check no identifier token leakage (exact surface or key)
        if item["surface"].lower() in qtext.lower() or item["key"].lower() in qtext.lower():
            reject("Q-paraphrase", item["passage_id"], "paraphrase_leaks_id", item["surface"], qtext)
            continue
        add_query(sp, "Q-paraphrase", "hand-written", p, qtext,
                  item["id_type"], item["surface"], item["key"])

    # 3. Q-control: conceptual queries from passages with ZERO extracted identifiers
    no_id_passages = [p for p in ps if not p["identifiers_extracted"] and not SKIP_PAGES.search(p["source_page"])]
    rng.shuffle(no_id_passages)
    used_topics: set[str] = set()
    for p in no_id_passages:
        pid = p["passage_id"]
        sp = psplit[f"{p['corpus']}::{p['source_page']}"]
        h = clean_heading(p["section_heading"])
        # Reject filename headings, too-short or boilerplate headings
        if (not h or len(h.split()) < 2 or h.lower() in GENERIC_HEADINGS
                or h.endswith((".rst", ".md", ".txt")) or "/" in h):
            # Try first non-heading prose sentence's topic phrase? Better to reject cleanly if heading is bad.
            reject("Q-control", pid, "control_generic_heading", h)
            continue
        topic_l = h.lower()
        if topic_l in used_topics:
            reject("Q-control", pid, "control_duplicate_topic", topic_l)
            continue
        qtext = rng.choice(CONTROL_TEMPLATES).format(topic=topic_l)
        if add_query(sp, "Q-control", "template", p, qtext):
            used_topics.add(topic_l)

    # Save benchmark/queries.jsonl and benchmark/rejection_log.jsonl
    bdir = ROOT / "benchmark"
    bdir.mkdir(parents=True, exist_ok=True)
    with (bdir / "queries.jsonl").open("w", encoding="utf-8") as f:
        for q in queries:
            f.write(json.dumps(q, ensure_ascii=False) + "\n")
    with (bdir / "rejection_log.jsonl").open("w", encoding="utf-8") as f:
        for r in rejections:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # Freeze splits/test_ids.txt
    test_queries = sorted([q["query_id"] for q in queries if q["split"] == "test"])
    test_pages = sorted([k for k, v in psplit.items() if v == "test"])
    manifest_sha = hashlib.sha256((ROOT / "corpus" / "manifest.json").read_bytes()).hexdigest()
    queries_sha = hashlib.sha256((bdir / "queries.jsonl").read_bytes()).hexdigest()

    freeze_lines = [
        "# FROZEN TEST SPLIT — DO NOT USE FOR TUNING",
        "# Generated: 2026-12-18 (Week 2, Step 5)",
        f"# Workspace git status: not-a-git-repo",
        f"# FastAPI commit: be154114d8e42cb8700f6da5e674581ee45acca0 (tag 0.168.3)",
        f"# CPython commit: 8183fa5e3f78ca6ab862de7fb8b14f3d929421e0 (tag v3.13.9)",
        f"# Corpus manifest SHA-256: {manifest_sha}",
        f"# Queries file SHA-256: {queries_sha}",
        f"# Test pages: {len(test_pages)}",
        f"# Test queries: {len(test_queries)}",
        "",
        "[TEST_QUERY_IDS]",
        *test_queries,
        "",
        "[TEST_SOURCE_PAGES]",
        *test_pages,
        "",
    ]
    (ROOT / "splits" / "test_ids.txt").write_text("\n".join(freeze_lines), encoding="utf-8")

    # Sanity check: zero page overlap across splits
    split_pages = defaultdict(set)
    for q in queries:
        split_pages[q["split"]].add((q["corpus"], q["source_page"]))
    assert not (split_pages["train"] & split_pages["dev"])
    assert not (split_pages["train"] & split_pages["test"])
    assert not (split_pages["dev"] & split_pages["test"])

    print("Total queries accepted:", len(queries))
    print("By (split, query_type):", dict(sorted(Counter((q["split"], q["query_type"]) for q in queries).items())))
    print("By (corpus, query_type):", dict(sorted(Counter((q["corpus"], q["query_type"]) for q in queries).items())))
    print("By method:", dict(Counter(q["method"] for q in queries)))
    print("Total rejections logged:", len(rejections), dict(Counter(r["reason"] for r in rejections)))


if __name__ == "__main__":
    main()
