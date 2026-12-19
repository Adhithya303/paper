"""Tokenizer pilot (go/no-go gate) for Paper A.

E1 = bm25s default-style tokenization (lowercase, regex \\b\\w\\w+\\b, bm25s English stopwords).
E2 = identifier-preserving tokenization (status codes, URL paths, calls, snake/camel kept whole),
     ordinary words still lowercased + split exactly as in E1.

Usage: python pilot/tokenizer_pilot.py --docs data/fastapi/docs/en/docs --out results/pilot
"""
import argparse, math, random, re
from collections import Counter
from pathlib import Path

import bm25s
import pandas as pd
from bm25s.stopwords import STOPWORDS_EN

SEED = 13
N_QUERIES = 50
MIN_TOK, MAX_TOK = 100, 400
MAX_ID_DF = 3  # identifier surface string must occur in <= 3 passages (single-relevance must be sensible)

# ---------------------------------------------------------------- splitting
HEADING = re.compile(r"^(#{1,4})\s+(.*)$")


def clean_md(text: str) -> str:
    text = re.sub(r"^---\n.*?\n---\n", "", text, flags=re.S)  # front matter
    text = re.sub(r"\{\*.*?\*\}", "", text)  # mkdocs code-include directives
    text = re.sub(r"<[^>]+>", " ", text)  # inline html tags
    return text


def split_page(path: Path, root: Path):
    rel = path.relative_to(root).as_posix()
    lines = clean_md(path.read_text(encoding="utf-8", errors="ignore")).splitlines()
    sections, title, buf, in_code = [], "", [], False
    for ln in lines:
        if ln.strip().startswith("```"):
            in_code = not in_code
        m = None if in_code else HEADING.match(ln)
        if m:
            if buf:
                sections.append((title, "\n".join(buf)))
            title, buf = m.group(2).strip(), [ln]
        else:
            buf.append(ln)
    if buf:
        sections.append((title, "\n".join(buf)))
    # merge short sections forward, window long ones
    merged, cur_t, cur = [], None, ""
    for t, s in sections:
        cur_t = cur_t or t
        cur = (cur + "\n" + s).strip()
        if len(cur.split()) >= MIN_TOK:
            merged.append((cur_t, cur)); cur_t, cur = None, ""
    if cur.strip():
        if merged and len(cur.split()) < MIN_TOK:
            merged[-1] = (merged[-1][0], merged[-1][1] + "\n" + cur)
        else:
            merged.append((cur_t, cur))
    out = []
    for t, s in merged:
        w = s.split()
        for i in range(0, len(w), MAX_TOK):
            chunk = w[i:i + MAX_TOK]
            if len(chunk) < 20 and out and out[-1]["page"] == rel:
                out[-1]["text"] += " " + " ".join(chunk); continue
            out.append({"page": rel, "section": t, "text": " ".join(chunk)})
    return out


# ---------------------------------------------------------------- identifiers
ID_PATTERNS = [
    ("status_code", re.compile(r"\bHTTP[ _/-]?([1-5]\d{2})\b|\bstatus[ _]code[s]?\s+`?([1-5]\d{2})\b", re.I)),
    ("path", re.compile(r"(?<![\w:/.\-])(/(?:\{\w+\}|[A-Za-z_][\w.\-]*)(?:/(?:\{\w+\}|[\w.\-]+))*/?)")),
    ("function", re.compile(r"\b([A-Za-z_][\w.]*\(\))")),
    ("snake_camel", re.compile(r"\b([a-z][a-z0-9]*(?:_[a-z0-9]+)+|[a-z]+(?:[A-Z][a-z0-9]+)+)\b")),
    ("acronym", re.compile(r"\b([A-Z]{2,6}s?)\b")),
]
GENERIC = {"get()", "id", "post()", "put()", "run()", "main()", "print()", "len()", "str()", "int()",
           "dict()", "list()", "open()", "app()", "func()", "/", "/docs", "/items", "/items/", "/users",
           "/users/", "/redoc", "/api", "/app", "/static"}
GENERIC_ACR = {"OK", "API", "APIS", "HTTP", "TODO", "NOTE", "IT", "US", "UI", "ID", "IDS", "AI", "OR", "AND",
               "NOT", "IS", "TIP", "INFO", "URL", "URLS", "FAQ", "CLI", "IDE", "OS", "I", "A"}


def norm_status(m):
    return "HTTP " + (m.group(1) or m.group(2))


URL_HOST = re.compile(r"(https?://[\w.\-]+(?::\d+)?)(?=/)")


def expose_paths(text):
    """Insert a space between scheme+host and path so URL paths are seen as paths (used by BOTH
    identifier extraction and the E2 tokenizer, so query/doc tokenization stays consistent)."""
    return URL_HOST.sub(r"\1 ", text)


EXTERNAL_HOST_BEFORE = re.compile(r"https?://(?!localhost|127\.0\.0\.1|0\.0\.0\.0|example)[\w.\-]+(?::\d+)? $")
# pages that are changelogs / community lists: kept in the corpus as distractors, never used as query sources
SKIP_QUERY_PAGES = re.compile(r"release-notes|fastapi-people|external-links|contributing|management|sponsor|newsletter")


def extract_ids(text):
    text = expose_paths(text)
    found = []
    for typ, pat in ID_PATTERNS:
        for m in pat.finditer(text):
            s = norm_status(m) if typ == "status_code" else m.group(1)
            if typ == "path":
                s = s.rstrip(".")
                # skip paths of external links (GitHub PRs, user profiles); keep local API routes
                if EXTERNAL_HOST_BEFORE.search(text[max(0, m.start() - 80):m.start()]):
                    continue
            if typ == "path" and (len(s) < 5 or s.count("/") < 1 or s.endswith((".md", ".py", ".png"))):
                continue
            if typ == "acronym" and (s.rstrip("s") in GENERIC_ACR or len(s.rstrip("s")) < 3):
                continue
            if s in GENERIC or s.lower() in GENERIC or len(s) < 4:
                continue
            found.append((typ, s))
    return found


# ---------------------------------------------------------------- tokenizers
WORD = re.compile(r"(?u)\b\w\w+\b")
STOP = set(STOPWORDS_EN)
PROTECT = re.compile(
    r"\bHTTP[ _/-]?[1-5]\d{2}\b|\bstatus[ _]codes?\s+`?[1-5]\d{2}\b"
    r"|(?<![\w:/.\-])/(?:\{\w+\}|[A-Za-z_][\w.\-]*)(?:/(?:\{\w+\}|[\w.\-]+))*/?"
    r"|\b[A-Za-z_][\w.]*\(\)"
    r"|\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b|\b[a-z]+(?:[A-Z][a-z0-9]+)+\b", re.I)


def tok_e1(text):
    return [w for w in WORD.findall(text.lower()) if w not in STOP]


def tok_e2(text, dual=False):
    text = expose_paths(text)
    toks, last = [], 0
    for m in PROTECT.finditer(text):
        toks += tok_e1(text[last:m.start()])
        s = m.group(0)
        sc = re.search(r"([1-5]\d{2})", s) if re.match(r"(?i)http|status", s) else None
        toks.append(f"http_{sc.group(1)}" if sc else s.lower().rstrip("./"))
        if dual:  # supplementary E2-dual: also emit the ordinary sub-words of the identifier
            toks += tok_e1(s)
        last = m.end()
    toks += tok_e1(text[last:])
    return toks


# ---------------------------------------------------------------- eval
def run(tok, passages, queries, k=10):
    corpus_tokens = [tok(p) for p in passages]
    r = bm25s.BM25()
    r.index(corpus_tokens, show_progress=False)
    qtoks = [tok(q) or ["__empty__"] for q in queries]
    res, scores = r.retrieve(qtoks, k=min(100, len(passages)), show_progress=False)
    return res, scores


def metrics(ranked, rel, k=10):
    ranked = list(ranked)
    rank = ranked.index(rel) + 1 if rel in ranked else None
    hit = 1.0 if rank and rank <= k else 0.0
    ndcg = 1.0 / math.log2(rank + 1) if rank and rank <= k else 0.0
    return rank, hit, ndcg


TEMPLATES = ["what does {x} mean", "find {x}", "how to use {x}", "where is {x} documented"]
TYPES = ["status_code", "path", "function", "snake_camel", "acronym"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--docs", default="data/fastapi/docs/en/docs")
    ap.add_argument("--out", default="results/pilot")
    ap.add_argument("--template-stopwords", action="store_true",
                    help="sensitivity run: treat query-template words (what/does/mean/find/use/documented) as stopwords")
    a = ap.parse_args()
    if a.template_stopwords:
        STOP.update({"what", "does", "mean", "find", "how", "use", "where", "documented"})
    rng = random.Random(SEED)
    root, out = Path(a.docs), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    passages = []
    for p in sorted(root.rglob("*.md")):
        passages += split_page(p, root)
    for i, p in enumerate(passages):
        p["pid"] = i
        p["n_tokens"] = len(p["text"].split())
    pdf = pd.DataFrame(passages)[["pid", "page", "section", "n_tokens", "text"]]
    pdf.to_csv(out / "passages.csv", index=False)
    texts = pdf.text.tolist()

    # candidates (type, identifier, pid) with identifier df filter
    cands = [(t, s, p["pid"]) for p in passages if not SKIP_QUERY_PAGES.search(p["page"])
             for t, s in extract_ids(p["text"])]
    df = Counter()
    for s in {s for _, s, _ in cands}:
        df[s] = sum(1 for t in texts if s in t)
    # acronym quality filter: drop ALL-CAPS strings whose lowercase form is an ordinary word in the corpus
    low_df = Counter(w for t in texts for w in set(re.findall(r"\b[a-z]+\b", t)))
    cands = sorted({c for c in cands if df[c[1]] <= MAX_ID_DF
                    and not (c[0] == "acronym" and low_df[c[1].rstrip("s").lower()] > 2)})
    rng.shuffle(cands)
    by_type = {t: [c for c in cands if c[0] == t] for t in TYPES}
    quota = {t: N_QUERIES // len(TYPES) for t in TYPES}
    chosen, used_p, used_id = [], set(), set()

    def take(t, n):
        got = 0
        for c in by_type[t]:
            if got >= n: break
            if c[2] in used_p or c[1] in used_id: continue
            chosen.append(c); used_p.add(c[2]); used_id.add(c[1]); got += 1
        return got

    short = sum(quota[t] - take(t, quota[t]) for t in TYPES)
    for t in TYPES * 10:  # fill shortfall round-robin
        if short <= 0: break
        short -= take(t, 1)
    qrows = [{"qid": f"q{i:02d}", "id_type": t, "identifier": s, "id_df": df[s],
              "query": rng.choice(TEMPLATES).format(x=s), "relevant_pid": pid,
              "relevant_page": passages[pid]["page"]} for i, (t, s, pid) in enumerate(chosen)]
    qdf = pd.DataFrame(qrows)
    qdf.to_csv(out / "queries.csv", index=False)

    rows = []
    res1, _ = run(tok_e1, texts, qdf["query"].tolist())
    res2, _ = run(tok_e2, texts, qdf["query"].tolist())
    res3, _ = run(lambda t: tok_e2(t, dual=True), texts, qdf["query"].tolist())
    for i, q in qdf.iterrows():
        r1, h1, n1 = metrics(res1[i], q.relevant_pid)
        r2, h2, n2 = metrics(res2[i], q.relevant_pid)
        r3, h3, n3 = metrics(res3[i], q.relevant_pid)
        rows.append({**q.to_dict(), "e1_rank": r1, "e1_hit10": h1, "e1_ndcg10": n1,
                     "e2_rank": r2, "e2_hit10": h2, "e2_ndcg10": n2,
                     "e2dual_rank": r3, "e2dual_hit10": h3, "e2dual_ndcg10": n3,
                     "e1_top1_pid": int(res1[i][0]), "e2_top1_pid": int(res2[i][0]),
                     "e1_query_tokens": " ".join(tok_e1(q.query)), "e2_query_tokens": " ".join(tok_e2(q.query))})
    rdf = pd.DataFrame(rows)
    rdf.to_csv(out / "per_query_results.csv", index=False)

    def agg(g):
        return pd.Series({"n": len(g), "E1_recall@10": g.e1_hit10.mean(), "E2_recall@10": g.e2_hit10.mean(),
                          "E1_nDCG@10": g.e1_ndcg10.mean(), "E2_nDCG@10": g.e2_ndcg10.mean(),
                          "E2dual_recall@10": g.e2dual_hit10.mean(), "E2dual_nDCG@10": g.e2dual_ndcg10.mean()})
    summ = pd.concat([agg(rdf).to_frame("overall").T,
                      pd.DataFrame({t: agg(g) for t, g in rdf.groupby("id_type")}).T]).round(4)
    summ.index.name = "slice"
    summ.to_csv(out / "results_summary.csv")

    e1_miss = rdf[rdf.e1_hit10 == 0]
    closed = int((e1_miss.e2_hit10 == 1).sum())
    regress = int(((rdf.e1_hit10 == 1) & (rdf.e2_hit10 == 0)).sum())
    closure = closed / len(e1_miss) if len(e1_miss) else float("nan")

    worst = e1_miss.assign(sortrank=e1_miss.e1_rank.fillna(10**6)).sort_values("sortrank", ascending=False).head(10)
    wrows = [{"qid": w.qid, "query": w.query, "id_type": w.id_type, "e1_rank": w.e1_rank, "e2_rank": w.e2_rank,
              "expected_page": w.relevant_page, "expected_passage": texts[w.relevant_pid][:300],
              "e1_top1_page": passages[w.e1_top1_pid]["page"], "e1_top1_passage": texts[w.e1_top1_pid][:300]}
             for w in worst.itertuples()]
    pd.DataFrame(wrows).to_csv(out / "e1_worst_failures.csv", index=False)

    with open(out / "gate_numbers.txt", "w", encoding="utf-8") as f:
        f.write(f"passages={len(passages)} candidates={len(cands)} queries={len(qdf)}\n")
        f.write(f"type_counts={qdf.id_type.value_counts().to_dict()}\n")
        f.write(f"e1_misses={len(e1_miss)} closed_by_e2={closed} closure={closure:.4f} "
                f"e2_regressions={regress}\n")
        f.write(f"e2_misses_total={int((rdf.e2_hit10 == 0).sum())}\n")
        f.write(f"[supplementary] E2dual closes {int((e1_miss.e2dual_hit10 == 1).sum())}/{len(e1_miss)} E1 misses; "
                f"E2dual regressions={int(((rdf.e1_hit10 == 1) & (rdf.e2dual_hit10 == 0)).sum())}\n")
        f.write(f"queries missed by ALL configs={int(((rdf.e1_hit10 == 0) & (rdf.e2_hit10 == 0) & (rdf.e2dual_hit10 == 0)).sum())}\n")
        f.write(f"bm25s_version={bm25s.__version__}\n\n{summ.to_string()}\n")
    print(open(out / "gate_numbers.txt", encoding="utf-8").read())


if __name__ == "__main__":
    main()
