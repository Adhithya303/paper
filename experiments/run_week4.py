"""Run Week 4 robustness & external validity experiments (Steps 1-7).

Loads frozen configuration strictly from results/frozen_week3/frozen_config.json (read-only copy).
Does NOT retune any parameter.

Usage: python experiments/run_week4.py
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import bm25s
import faiss
import numpy as np
import pandas as pd
from bm25s.stopwords import STOPWORDS_EN
from ranx import Qrels, Run, evaluate
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "corpus"))
sys.path.insert(0, str(ROOT / "extraction"))
sys.path.insert(0, str(ROOT / "channels"))
from extractor import extract, tok_default, tok_identifier  # noqa: E402
from identifier_channel import (  # noqa: E402
    RE_CODE_SHORT,
    RE_QUERY_TOK,
    IdentifierIndex,
    split_camel,
)
from loader import load_all_passages  # noqa: E402

SEED = 42
N_BOOT = 10000
BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
MINILM_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
TEMPLATE_STOP = {
    "what", "does", "mean", "find", "how", "use", "where", "documented",
    "is", "to", "explain", "overview", "concepts", "behind", "are", "the",
}
STOP_PRIMARY = set(STOPWORDS_EN) | TEMPLATE_STOP


def load_frozen_config() -> dict:
    p = ROOT / "results" / "frozen_week3" / "frozen_config.json"
    fc = json.loads(p.read_text(encoding="utf-8"))
    canon = json.dumps(fc["config"], sort_keys=True, separators=(",", ":")).encode("utf-8")
    assert hashlib.sha256(canon).hexdigest() == fc["config_sha256"], "Frozen config hash mismatch!"
    return fc


def fuse_rrf_one(per_chan: list[dict[str, float]], k: int, top_k: int = 100) -> dict[str, float]:
    acc: dict[str, float] = {}
    for d in per_chan:
        if not d:
            continue
        for rank, pid in enumerate(d.keys(), start=1):
            acc[pid] = acc.get(pid, 0.0) + 1.0 / (k + rank)
    return dict(sorted(acc.items(), key=lambda x: (-x[1], x[0]))[:top_k])


def eval_per_query(run_dict: dict[str, dict[str, float]], qrels_dict: dict, qids: list[str]) -> tuple[np.ndarray, np.ndarray]:
    sq = Qrels({qid: qrels_dict[qid] for qid in qids})
    sr = Run({qid: (run_dict.get(qid) or {"__none__": 0.0}) for qid in qids})
    evaluate(sq, sr, ["ndcg@10", "recall@10"], return_mean=True)
    ndcg = np.array([sr.scores["ndcg@10"][qid] for qid in qids], dtype=float)
    rec = np.array([sr.scores["recall@10"][qid] for qid in qids], dtype=float)
    return ndcg, rec


def paired_stats(a: np.ndarray, b: np.ndarray, n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    """Paired bootstrap 95% CI + two-sided paired sign-flip permutation p-value."""
    rng = np.random.default_rng(seed)
    diff = a - b
    n = len(diff)
    obs = float(diff.mean())
    idx = rng.integers(0, n, size=(n_boot, n))
    boot_means = diff[idx].mean(axis=1)
    lo, hi = np.percentile(boot_means, [2.5, 97.5])

    # Paired randomization (sign-flip) two-sided p-value
    signs = rng.choice([-1.0, 1.0], size=(n_boot, n))
    perm_means = (signs * diff[None, :]).mean(axis=1)
    pval = float((np.sum(np.abs(perm_means) >= abs(obs) - 1e-12) + 1) / (n_boot + 1))

    return {
        "n": n,
        "mean_a": round(float(a.mean()), 4),
        "mean_b": round(float(b.mean()), 4),
        "diff": round(obs, 4),
        "ci_low": round(float(lo), 4),
        "ci_high": round(float(hi), 4),
        "excludes_zero": bool((lo > 0) or (hi < 0)),
        "p_uncorrected": round(pval, 6),
    }


def holm_bonferroni(pvals: list[float]) -> list[float]:
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adj = [0.0] * m
    running_max = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, pvals[idx] * (m - rank))
        running_max = max(running_max, val)
        adj[idx] = round(running_max, 6)
    return adj


# ---------------------------------------------------------------- Step 6: Ablatable I2
class AblatedI2Index:
    """Exact replica of IdentifierIndex(mode='I2') with single-rule ablation switches."""

    def __init__(self, passages: list[dict], alias_weight: float = 0.5, max_single_df: int = 50, disable: str | None = None):
        self.alias_weight = alias_weight
        self.disable = disable
        self.pids = [p["passage_id"] for p in passages]
        self.n_docs = len(passages)
        self.exact_postings: dict[str, list[int]] = defaultdict(list)
        self.alias_postings: dict[str, list[int]] = defaultdict(list)

        low_word_df: Counter[str] = Counter()
        for p in passages:
            for w in set(re.findall(r"\b[a-z]{3,}\b", p["text"])):
                low_word_df[w] += 1

        for doc_idx, p in enumerate(passages):
            ids = p["identifiers_extracted"]
            exact_keys = set()
            aliases = set()
            for d in ids:
                typ, surf, key = d["type"], d["surface"], d["key"]
                # Ablation: no_drop_parens -> keep () in exact key
                if disable == "no_drop_parens" and typ == "function":
                    k = surf.lower()
                # Ablation: no_case_insensitive -> keep original case for camelCase / exact key
                elif disable == "no_case_insensitive":
                    k = surf if typ != "status_code" else key
                else:
                    k = key
                exact_keys.add(k)

                def add_a(a: str):
                    a = re.sub(r"\s+", " ", a.strip())
                    if disable != "no_case_insensitive":
                        a = a.lower()
                    if not a or a == k:
                        return
                    if " " not in a and "/" not in a and "_" not in a:
                        if len(a) < 4 or low_word_df.get(a.lower(), 0) > max_single_df:
                            return
                    aliases.add(a)

                # R1: Path
                if typ == "path":
                    stripped = surf.rstrip("./") if disable == "no_drop_leading_slash" else surf.lstrip("/").rstrip("./")
                    no_braces = stripped if disable == "no_drop_braces" else re.sub(r"[{}]", "", stripped)
                    add_a(stripped)
                    add_a(no_braces)
                    if "/" in no_braces:
                        add_a(no_braces.replace("/", " "))

                # R2: Function & dotted
                if typ == "function" and disable != "no_dotted_fold":
                    base = surf if disable == "no_drop_parens" else re.sub(r"\(.*\)$", "", surf)
                    if "." in base:
                        add_a(base.replace(".", " "))
                        leaf = base.rsplit(".", 1)[-1]
                        if len(leaf) >= 5:
                            add_a(leaf)
                    if "_" in base and disable != "no_snake_space":
                        parts = [x for x in base.strip("_").split("_") if x]
                        if len(parts) >= 2:
                            add_a(" ".join(parts))

                # R3: snake_case space-folding
                if typ == "snake_case" and disable != "no_snake_space":
                    parts = [x for x in surf.strip("_").split("_") if x]
                    if len(parts) >= 2:
                        add_a(" ".join(parts))

                # R4: camelCase hump-splitting
                if typ == "camelCase" and disable != "no_camel_split":
                    humps = split_camel(surf)
                    if " " in humps:
                        add_a(humps)

            for k in exact_keys:
                self.exact_postings[k].append(doc_idx)
            for a in aliases:
                self.alias_postings[a].append(doc_idx)

        self.exact_idf = {k: math.log((self.n_docs + 1) / (len(v) + 1)) + 1.0 for k, v in self.exact_postings.items()}
        self.alias_idf = {k: math.log((self.n_docs + 1) / (len(v) + 1)) + 1.0 for k, v in self.alias_postings.items()}

    def retrieve_one(self, query: str, stop: set[str], top_k: int = 100) -> dict[str, float]:
        q_ids = extract(query, drop_external_paths=False)
        exact_q = set()
        for d in q_ids:
            if self.disable == "no_drop_parens" and d["type"] == "function":
                exact_q.add(d["surface"].lower())
            elif self.disable == "no_case_insensitive":
                exact_q.add(d["surface"] if d["type"] != "status_code" else d["key"])
            else:
                exact_q.add(d["key"])

        if self.disable != "no_status_shorthand":
            for m in RE_CODE_SHORT.finditer(query):
                code = m.group(1) or m.group(2)
                exact_q.add(f"http_{code}")

        q_proc = query if self.disable == "no_case_insensitive" else query.lower()
        toks = [t.strip(".,;:?!'\"()") for t in RE_QUERY_TOK.findall(q_proc)]
        toks = [t for t in toks if t and t.lower() not in stop]

        alias_q = set()
        n = len(toks)
        for i in range(n):
            for L in range(1, min(6, n - i + 1)):
                phrase = " ".join(toks[i:i + L])
                if phrase in self.alias_postings:
                    alias_q.add(phrase)
                if L == 1 and phrase in self.exact_postings and phrase not in exact_q:
                    if len(phrase) >= 4 and len(self.exact_postings[phrase]) <= 50:
                        alias_q.add(phrase)
                if L >= 2:
                    if self.disable != "no_snake_space":
                        ju = "_".join(toks[i:i + L])
                        if ju in self.exact_postings:
                            exact_q.add(ju)
                    if self.disable != "no_camel_split":
                        jf = "".join(toks[i:i + L])
                        if len(jf) >= 6 and jf in self.exact_postings:
                            exact_q.add(jf)
                    if self.disable != "no_drop_leading_slash":
                        js = "/" + "/".join(toks[i:i + L])
                        if js in self.exact_postings:
                            exact_q.add(js)
        if self.disable != "no_drop_leading_slash":
            for t in toks:
                if "/" in t and ("/" + t.lstrip("/")) in self.exact_postings:
                    exact_q.add("/" + t.lstrip("/"))

        scores: dict[int, float] = defaultdict(float)
        for k in exact_q:
            postings = self.exact_postings.get(k)
            if postings:
                w = self.exact_idf[k]
                for idx in postings:
                    scores[idx] += w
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


def main():
    fc = load_frozen_config()
    cfg = fc["config"]
    top_k = cfg["top_k"]
    aw = cfg["identifier_channel"]["I2"]["alias_weight"]
    max_sdf = cfg["identifier_channel"]["I2"]["max_single_df"]

    out_dir = ROOT / "results" / "week4"
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_dir = ROOT / "results" / "cache"

    passages = load_all_passages(ROOT)
    pids = [p["passage_id"] for p in passages]
    by_pid = {p["passage_id"]: p for p in passages}

    # Build frozen lexical & identifier indices
    print("Building frozen E1, E2-dual, and I2 indices...")
    bm25_e1 = bm25s.BM25()
    bm25_e1.index([tok_default(p["text"], STOP_PRIMARY) or ["__empty__"] for p in passages], show_progress=False)
    bm25_e2d = bm25s.BM25()
    bm25_e2d.index([tok_identifier(p["text"], STOP_PRIMARY, dual=True) or ["__empty__"] for p in passages], show_progress=False)
    idx_i2 = IdentifierIndex(passages, mode="I2", alias_weight=aw, max_single_df=max_sdf)

    # Load cached BGE-small FAISS index
    bge_embs = np.load(cache_dir / "bge_small_corpus_embs.npy")
    faiss_bge = faiss.IndexFlatIP(bge_embs.shape[1])
    faiss_bge.add(bge_embs)
    bge_model = SentenceTransformer(cfg["dense_model"], device="cpu")

    def run_all_channels(qs: list[dict], dense_mod, faiss_idx, prefix: str):
        e1_r, e2d_r, e3_r, i2_r = {}, {}, {}, {}
        qtexts = [q["query"] for q in qs]
        res1, sc1 = bm25_e1.retrieve([tok_default(t, STOP_PRIMARY) or ["__empty__"] for t in qtexts], k=top_k, show_progress=False)
        res2, sc2 = bm25_e2d.retrieve([tok_identifier(t, STOP_PRIMARY, dual=True) or ["__empty__"] for t in qtexts], k=top_k, show_progress=False)
        qembs = dense_mod.encode([prefix + t for t in qtexts], batch_size=64, normalize_embeddings=True,
                                 show_progress_bar=False, convert_to_numpy=True).astype("float32")
        sc3, idx3 = faiss_idx.search(qembs, top_k)
        for i, q in enumerate(qs):
            qid = q["query_id"]
            e1_r[qid] = {pids[int(j)]: float(s) for j, s in zip(res1[i], sc1[i])}
            e2d_r[qid] = {pids[int(j)]: float(s) for j, s in zip(res2[i], sc2[i])}
            e3_r[qid] = {pids[int(j)]: float(s) for j, s in zip(idx3[i], sc3[i])}
            i2_r[qid] = idx_i2.retrieve_one(q["query"], STOP_PRIMARY, top_k=top_k)
        e4_r = {q["query_id"]: fuse_rrf_one([e1_r[q["query_id"]], e3_r[q["query_id"]]], k=60, top_k=top_k) for q in qs}
        e6_k20 = {q["query_id"]: fuse_rrf_one([e2d_r[q["query_id"]], e3_r[q["query_id"]], i2_r[q["query_id"]]], k=20, top_k=top_k) for q in qs}
        e6_k60 = {q["query_id"]: fuse_rrf_one([e2d_r[q["query_id"]], e3_r[q["query_id"]], i2_r[q["query_id"]]], k=60, top_k=top_k) for q in qs}
        return {"E1": e1_r, "E2-dual": e2d_r, "E3": e3_r, "E4": e4_r, "E5_I2": i2_r, "E6_k20": e6_k20, "E6_k60": e6_k60}

    # ================================================================
    # STEP 1: Independent 60 FastAPI + Python partial queries
    # ================================================================
    print("\n=== STEP 1: Independent Partial Queries (n=60) ===")
    ind_qs = [json.loads(ln) for ln in (ROOT / "benchmark" / "independent_partial.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    ind_qrels = {q["query_id"]: {q["relevant_passage_id"]: 1} for q in ind_qs}
    ind_runs = run_all_channels(ind_qs, bge_model, faiss_bge, BGE_QUERY_PREFIX)

    ind_slices = {"overall": [q["query_id"] for q in ind_qs]}
    for it in ("status_code", "path", "function_or_class", "acronym_or_config"):
        ind_slices[it] = [q["query_id"] for q in ind_qs if q["id_type"] == it]

    ind_mrows, ind_cirows = [], []
    ind_pq = {}
    for sname, qids in ind_slices.items():
        ind_pq[sname] = {}
        for sysname, r in ind_runs.items():
            nd, rc = eval_per_query(r, ind_qrels, qids)
            ind_pq[sname][sysname] = (nd, rc)
            ind_mrows.append({"slice": sname, "system": sysname, "n": len(qids),
                              "nDCG@10": round(float(nd.mean()), 4), "Recall@10": round(float(rc.mean()), 4)})
        for base in ("E2-dual", "E4"):
            st = paired_stats(ind_pq[sname]["E6_k20"][0], ind_pq[sname][base][0])
            ind_cirows.append({"slice": sname, "comparison": f"E6_k20 vs {base}", **st})
    pd.DataFrame(ind_mrows).to_csv(out_dir / "step1_independent_metrics.csv", index=False)
    pd.DataFrame(ind_cirows).to_csv(out_dir / "step1_independent_cis.csv", index=False)
    print(pd.DataFrame(ind_mrows).pivot(index="system", columns="slice", values="nDCG@10")[["overall", "status_code", "path", "function_or_class", "acronym_or_config"]].to_string())
    print("\nStep 1 CIs (overall):")
    print(pd.DataFrame(ind_cirows)[pd.DataFrame(ind_cirows)["slice"] == "overall"].to_string(index=False))

    # ================================================================
    # STEP 4: RFC Transfer (n=20 across RFC 9110, 9111, 9457)
    # ================================================================
    print("\n=== STEP 4: RFC Corpus Transfer (n=20) ===")
    rfc_qs = [json.loads(ln) for ln in (ROOT / "benchmark" / "rfc_transfer_partial.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    rfc_qrels = {q["query_id"]: {q["relevant_passage_id"]: 1} for q in rfc_qs}
    rfc_runs = run_all_channels(rfc_qs, bge_model, faiss_bge, BGE_QUERY_PREFIX)

    rfc_slices = {"combined": [q["query_id"] for q in rfc_qs]}
    for fn in ("rfc9110.txt", "rfc9111.txt", "rfc9457.txt"):
        rfc_slices[fn] = [q["query_id"] for q in rfc_qs if q["source_page"] == fn]

    rfc_mrows, rfc_cirows = [], []
    rfc_pq = {}
    for sname, qids in rfc_slices.items():
        rfc_pq[sname] = {}
        for sysname, r in rfc_runs.items():
            nd, rc = eval_per_query(r, rfc_qrels, qids)
            rfc_pq[sname][sysname] = (nd, rc)
            rfc_mrows.append({"slice": sname, "system": sysname, "n": len(qids),
                              "nDCG@10": round(float(nd.mean()), 4), "Recall@10": round(float(rc.mean()), 4)})
        for base in ("E2-dual", "E4"):
            st = paired_stats(rfc_pq[sname]["E6_k20"][0], rfc_pq[sname][base][0])
            rfc_cirows.append({"slice": sname, "comparison": f"E6_k20 vs {base}", **st})
    pd.DataFrame(rfc_mrows).to_csv(out_dir / "step4_rfc_transfer_metrics.csv", index=False)
    pd.DataFrame(rfc_cirows).to_csv(out_dir / "step4_rfc_transfer_cis.csv", index=False)
    print(pd.DataFrame(rfc_mrows).pivot(index="system", columns="slice", values="nDCG@10")[["combined", "rfc9110.txt", "rfc9111.txt", "rfc9457.txt"]].to_string())
    print("\nStep 4 CIs (combined):")
    print(pd.DataFrame(rfc_cirows)[pd.DataFrame(rfc_cirows)["slice"] == "combined"].to_string(index=False))

    # ================================================================
    # STEP 2: Stress test (20 base x 5 perturbations)
    # ================================================================
    print("\n=== STEP 2: Partial-Identifier Stress Test ===")
    st_qs = [json.loads(ln) for ln in (ROOT / "benchmark" / "stress_test.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    st_qrels = {q["query_id"]: {q["relevant_passage_id"]: 1} for q in st_qs}
    st_runs = run_all_channels(st_qs, bge_model, faiss_bge, BGE_QUERY_PREFIX)

    perts = ["unperturbed", "wrong_case", "typo_1edit", "line_break", "prose_synonym", "non_english_order"]
    st_rows = []
    base_scores = {}
    for pt in perts:
        qids = [q["query_id"] for q in st_qs if q["perturbation"] == pt]
        for sysname in ("E5_I2", "E2-dual", "E4", "E6_k20"):
            nd, rc = eval_per_query(st_runs[sysname], st_qrels, qids)
            m_nd, m_rc = float(nd.mean()), float(rc.mean())
            if pt == "unperturbed":
                base_scores[sysname] = (m_nd, m_rc)
            st_rows.append({
                "perturbation": pt,
                "system": sysname,
                "n": len(qids),
                "nDCG@10": round(m_nd, 4),
                "Recall@10": round(m_rc, 4),
                "ndcg_drop_vs_unperturbed": round(m_nd - base_scores[sysname][0], 4),
                "r10_drop_vs_unperturbed": round(m_rc - base_scores[sysname][1], 4),
            })
    st_df = pd.DataFrame(st_rows)
    st_df.to_csv(out_dir / "step2_stress_test.csv", index=False)
    print(st_df[st_df["system"].isin(["E5_I2", "E6_k20"])].to_string(index=False))

    # ================================================================
    # STEP 3: Negative control (30 invented out-of-corpus identifiers)
    # ================================================================
    print("\n=== STEP 3: Negative Control (Out-of-Corpus Identifiers, n=30) ===")
    neg_qs = [json.loads(ln) for ln in (ROOT / "benchmark" / "negative_control.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    neg_runs = run_all_channels(neg_qs, bge_model, faiss_bge, BGE_QUERY_PREFIX)

    neg_details = []
    i2_fired = 0
    top1_fuzzy_invented = 0
    top1_changed_vs_e4 = 0
    for q in neg_qs:
        qid = q["query_id"]
        inv = q["invented_identifier"]
        # Distinctive invented sub-tokens (>=4 chars or 3-digit fake code, excluding common library names like fastapi/os/path/socket/http/api/sys/metrics)
        common_prefixes = {"http", "fastapi", "path", "asyncio", "hashlib", "socket", "ctypes", "itertools",
                           "internal", "api", "sys", "proc", "graphql", "metrics", "max", "enable",
                           "pydantic", "uvicorn", "ssl", "mode", "cache", "timeout", "retries", "workers",
                           "ciphers", "dump", "load", "wait", "set", "opt", "mount", "telemetry", "zone"}
        inv_parts = [t for t in re.findall(r"[a-z0-9]{3,}", inv.lower()) if t not in common_prefixes]

        i2_res = neg_runs["E5_I2"][qid]
        fired = len(i2_res) > 0
        if fired:
            i2_fired += 1

        e4_top1 = next(iter(neg_runs["E4"][qid].keys()), None)
        e6_top1 = next(iter(neg_runs["E6_k20"][qid].keys()), None)
        changed = (e6_top1 != e4_top1)
        if changed:
            top1_changed_vs_e4 += 1

        top1_text = by_pid[e6_top1]["text"].lower() if e6_top1 else ""
        matched_parts = [pt for pt in inv_parts if re.search(rf"\b{re.escape(pt)}\b", top1_text)]
        fuzzy_hit = len(matched_parts) > 0
        if fuzzy_hit:
            top1_fuzzy_invented += 1

        neg_details.append({
            "query_id": qid,
            "id_type": q["id_type"],
            "invented_identifier": inv,
            "invented_distinctive_parts": inv_parts,
            "i2_fired": fired,
            "i2_n_docs": len(i2_res),
            "e4_top1": e4_top1,
            "e6_top1": e6_top1,
            "top1_changed_vs_e4": changed,
            "top1_fuzzy_match_parts": matched_parts,
            "top1_fuzzy_match": fuzzy_hit,
        })

    neg_summary = {
        "n": len(neg_qs),
        "i2_firing_count": i2_fired,
        "i2_firing_rate": round(i2_fired / len(neg_qs), 4),
        "top1_fuzzy_match_count": top1_fuzzy_invented,
        "top1_fuzzy_match_rate": round(top1_fuzzy_invented / len(neg_qs), 4),
        "top1_changed_vs_e4_count": top1_changed_vs_e4,
        "top1_changed_vs_e4_rate": round(top1_changed_vs_e4 / len(neg_qs), 4),
        "details": neg_details,
    }
    (out_dir / "step3_negative_control.json").write_text(json.dumps(neg_summary, indent=2) + "\n", encoding="utf-8")
    print(f"I2 fired on {i2_fired}/30 ({neg_summary['i2_firing_rate']*100:.1f}%) — note: from real context words like 'http'/'oauth2' in query")
    print(f"Top-1 fuzzy match of invented identifier: {top1_fuzzy_invented}/30 ({neg_summary['top1_fuzzy_match_rate']*100:.1f}%)")
    print(f"Top-1 changed vs E4: {top1_changed_vs_e4}/30 ({neg_summary['top1_changed_vs_e4_rate']*100:.1f}%)")

    # ================================================================
    # STEP 5: Embedding model sensitivity (all-MiniLM-L6-v2 on frozen test)
    # ================================================================
    print("\n=== STEP 5: Embedding Model Sensitivity (all-MiniLM-L6-v2 on Frozen Test) ===")
    all_qs = [json.loads(ln) for ln in (ROOT / "benchmark" / "queries.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    test_qs = [q for q in all_qs if q["split"] == "test"]
    test_qrels = {q["query_id"]: {q["relevant_passage_id"]: 1} for q in test_qs}
    test_slices = {
        "IDQ_pooled": [q["query_id"] for q in test_qs if q["query_type"] != "Q-control"],
        "Q-exact": [q["query_id"] for q in test_qs if q["query_type"] == "Q-exact"],
        "Q-partial": [q["query_id"] for q in test_qs if q["query_type"] == "Q-partial"],
        "Q-paraphrase": [q["query_id"] for q in test_qs if q["query_type"] == "Q-paraphrase"],
        "Q-control": [q["query_id"] for q in test_qs if q["query_type"] == "Q-control"],
    }

    minilm_cache = cache_dir / "minilm_l6_v2_corpus_embs.npy"
    minilm_model = SentenceTransformer(MINILM_MODEL, device="cpu")
    if minilm_cache.exists():
        mlm_embs = np.load(minilm_cache)
    else:
        t0 = time.time()
        print(f"Encoding {len(passages)} passages with {MINILM_MODEL} on CPU...")
        mlm_embs = minilm_model.encode([p["text"] for p in passages], batch_size=64, normalize_embeddings=True,
                                       show_progress_bar=True, convert_to_numpy=True).astype("float32")
        np.save(minilm_cache, mlm_embs)
        print(f"Encoded MiniLM corpus in {time.time() - t0:.1f}s")
    faiss_mlm = faiss.IndexFlatIP(mlm_embs.shape[1])
    faiss_mlm.add(mlm_embs)

    mlm_runs = run_all_channels(test_qs, minilm_model, faiss_mlm, prefix="")
    mlm_mrows, mlm_cirows = [], []
    mlm_pq = {}
    for sname, qids in test_slices.items():
        mlm_pq[sname] = {}
        for sysname in ("E1", "E2-dual", "E3", "E4", "E6_k20"):
            nd, rc = eval_per_query(mlm_runs[sysname], test_qrels, qids)
            mlm_pq[sname][sysname] = (nd, rc)
            mlm_mrows.append({"slice": sname, "system": sysname, "n": len(qids),
                              "nDCG@10": round(float(nd.mean()), 4), "Recall@10": round(float(rc.mean()), 4)})
        for base in ("E4", "E2-dual", "E1"):
            st = paired_stats(mlm_pq[sname]["E6_k20"][0], mlm_pq[sname][base][0])
            mlm_cirows.append({"slice": sname, "comparison": f"E6_k20(MiniLM) vs {base}", **st})
    pd.DataFrame(mlm_mrows).to_csv(out_dir / "step5_minilm_metrics.csv", index=False)
    pd.DataFrame(mlm_cirows).to_csv(out_dir / "step5_minilm_cis.csv", index=False)
    print(pd.DataFrame(mlm_mrows).pivot(index="system", columns="slice", values="nDCG@10")[["IDQ_pooled", "Q-exact", "Q-partial", "Q-paraphrase", "Q-control"]].to_string())
    print("\nStep 5 CIs (IDQ_pooled & Q-partial):")
    c5 = pd.DataFrame(mlm_cirows)
    print(c5[c5["slice"].isin(["IDQ_pooled", "Q-partial", "Q-control"])].to_string(index=False))

    # ================================================================
    # STEP 6: Leave-one-out rule ablations + no-dense ablation on frozen test (BGE)
    # ================================================================
    print("\n=== STEP 6: Frozen E6_E2-dual_I2_k20 Ablations (Frozen Test, BGE) ===")
    bge_test_runs = run_all_channels(test_qs, bge_model, faiss_bge, BGE_QUERY_PREFIX)
    full_nd_idq, full_rc_idq = eval_per_query(bge_test_runs["E6_k20"], test_qrels, test_slices["IDQ_pooled"])
    full_nd_part, _ = eval_per_query(bge_test_runs["E6_k20"], test_qrels, test_slices["Q-partial"])
    full_nd_para, _ = eval_per_query(bge_test_runs["E6_k20"], test_qrels, test_slices["Q-paraphrase"])
    full_nd_ctrl, _ = eval_per_query(bge_test_runs["E6_k20"], test_qrels, test_slices["Q-control"])

    abl_rows = [{
        "ablation": "FULL_E6_E2-dual_I2_k20",
        "IDQ_nDCG@10": round(float(full_nd_idq.mean()), 4),
        "Q-partial_nDCG@10": round(float(full_nd_part.mean()), 4),
        "Q-paraphrase_nDCG@10": round(float(full_nd_para.mean()), 4),
        "Q-control_nDCG@10": round(float(full_nd_ctrl.mean()), 4),
        "IDQ_drop": 0.0,
        "Q-partial_drop": 0.0,
        "flag": "baseline",
    }]

    # Remove dense from E6 (k=20)
    no_dense_k20 = {q["query_id"]: fuse_rrf_one([bge_test_runs["E2-dual"][q["query_id"]], bge_test_runs["E5_I2"][q["query_id"]]], k=20, top_k=top_k) for q in test_qs}
    nd_idq, _ = eval_per_query(no_dense_k20, test_qrels, test_slices["IDQ_pooled"])
    nd_part, _ = eval_per_query(no_dense_k20, test_qrels, test_slices["Q-partial"])
    nd_para, _ = eval_per_query(no_dense_k20, test_qrels, test_slices["Q-paraphrase"])
    nd_ctrl, _ = eval_per_query(no_dense_k20, test_qrels, test_slices["Q-control"])
    abl_rows.append({
        "ablation": "remove_dense (RRF E2-dual+I2, k=20)",
        "IDQ_nDCG@10": round(float(nd_idq.mean()), 4),
        "Q-partial_nDCG@10": round(float(nd_part.mean()), 4),
        "Q-paraphrase_nDCG@10": round(float(nd_para.mean()), 4),
        "Q-control_nDCG@10": round(float(nd_ctrl.mean()), 4),
        "IDQ_drop": round(float(nd_idq.mean() - full_nd_idq.mean()), 4),
        "Q-partial_drop": round(float(nd_part.mean() - full_nd_part.mean()), 4),
        "flag": "active (hurts paraphrase/control)",
    })

    # Leave-one-out I2 rule ablations
    rule_ablations = [
        "no_drop_braces",
        "no_drop_leading_slash",
        "no_drop_parens",
        "no_case_insensitive",
        "no_status_shorthand",
        "no_snake_space",
        "no_camel_split",
        "no_dotted_fold",
    ]
    for dis in rule_ablations:
        aidx = AblatedI2Index(passages, alias_weight=aw, max_single_df=max_sdf, disable=dis)
        ai2_r = {q["query_id"]: aidx.retrieve_one(q["query"], STOP_PRIMARY, top_k=top_k) for q in test_qs}
        afused = {q["query_id"]: fuse_rrf_one([bge_test_runs["E2-dual"][q["query_id"]], bge_test_runs["E3"][q["query_id"]], ai2_r[q["query_id"]]], k=20, top_k=top_k) for q in test_qs}
        a_idq, _ = eval_per_query(afused, test_qrels, test_slices["IDQ_pooled"])
        a_part, _ = eval_per_query(afused, test_qrels, test_slices["Q-partial"])
        a_para, _ = eval_per_query(afused, test_qrels, test_slices["Q-paraphrase"])
        a_ctrl, _ = eval_per_query(afused, test_qrels, test_slices["Q-control"])
        d_idq = round(float(a_idq.mean() - full_nd_idq.mean()), 4)
        d_part = round(float(a_part.mean() - full_nd_part.mean()), 4)
        flag = "DEAD CODE (0 change)" if (abs(d_idq) < 1e-6 and abs(d_part) < 1e-6) else "active"
        abl_rows.append({
            "ablation": dis,
            "IDQ_nDCG@10": round(float(a_idq.mean()), 4),
            "Q-partial_nDCG@10": round(float(a_part.mean()), 4),
            "Q-paraphrase_nDCG@10": round(float(a_para.mean()), 4),
            "Q-control_nDCG@10": round(float(a_ctrl.mean()), 4),
            "IDQ_drop": d_idq,
            "Q-partial_drop": d_part,
            "flag": flag,
        })
    abl_df = pd.DataFrame(abl_rows)
    abl_df.to_csv(out_dir / "step6_ablations.csv", index=False)
    print(abl_df.to_string(index=False))

    # ================================================================
    # STEP 7: Multiple comparisons count + Holm-Bonferroni across pre-registered C1-C8
    # ================================================================
    print("\n=== STEP 7: Multiple Comparisons & Holm-Bonferroni (Pre-Registered C1-C8) ===")
    # Recompute exact paired_stats (including permutation p-values) for the 8 pre-registered claims
    bge_idq_e6, _ = eval_per_query(bge_test_runs["E6_k20"], test_qrels, test_slices["IDQ_pooled"])
    bge_idq_e4, _ = eval_per_query(bge_test_runs["E4"], test_qrels, test_slices["IDQ_pooled"])
    bge_idq_e2d, _ = eval_per_query(bge_test_runs["E2-dual"], test_qrels, test_slices["IDQ_pooled"])
    bge_part_e6, _ = eval_per_query(bge_test_runs["E6_k20"], test_qrels, test_slices["Q-partial"])
    bge_part_e2d, _ = eval_per_query(bge_test_runs["E2-dual"], test_qrels, test_slices["Q-partial"])
    bge_ctrl_e6, _ = eval_per_query(bge_test_runs["E6_k20"], test_qrels, test_slices["Q-control"])
    bge_ctrl_e1, _ = eval_per_query(bge_test_runs["E1"], test_qrels, test_slices["Q-control"])

    main_claims = [
        ("C1", "E6_k20 vs E4 (Frozen Test IDQ, BGE)", paired_stats(bge_idq_e6, bge_idq_e4)),
        ("C2", "E6_k20 vs E2-dual (Frozen Test IDQ, BGE)", paired_stats(bge_idq_e6, bge_idq_e2d)),
        ("C3", "E6_k20 vs E2-dual (Frozen Test Q-partial, BGE)", paired_stats(bge_part_e6, bge_part_e2d)),
        ("C4", "E6_k20 vs E2-dual (Independent Partial, n=60)", paired_stats(ind_pq["overall"]["E6_k20"][0], ind_pq["overall"]["E2-dual"][0])),
        ("C5", "E6_k20 vs E4 (Independent Partial, n=60)", paired_stats(ind_pq["overall"]["E6_k20"][0], ind_pq["overall"]["E4"][0])),
        ("C6", "E6_k20 vs E2-dual (RFC Transfer, n=20)", paired_stats(rfc_pq["combined"]["E6_k20"][0], rfc_pq["combined"]["E2-dual"][0])),
        ("C7", "E6_k20 vs E2-dual (Frozen Test IDQ, MiniLM)", paired_stats(mlm_pq["IDQ_pooled"]["E6_k20"][0], mlm_pq["IDQ_pooled"]["E2-dual"][0])),
        ("C8", "E6_k20 vs E1 (Frozen Test Q-control, BGE — non-inferiority)", paired_stats(bge_ctrl_e6, bge_ctrl_e1)),
    ]
    p_uncorr = [st["p_uncorrected"] for _, _, st in main_claims]
    p_holm = holm_bonferroni(p_uncorr)

    hb_rows = []
    for (cid, desc, st), ph in zip(main_claims, p_holm):
        hb_rows.append({
            "claim_id": cid,
            "comparison": desc,
            **st,
            "p_holm": ph,
            "sig_uncorrected_0.05": st["p_uncorrected"] < 0.05,
            "sig_holm_0.05": ph < 0.05,
        })
    hb_df = pd.DataFrame(hb_rows)
    hb_df.to_csv(out_dir / "step7_holm_bonferroni.csv", index=False)

    # Count total comparisons across Weeks 2-4
    n_w2 = len(pd.read_csv(ROOT / "results" / "week2" / "bootstrap_cis.csv"))
    n_w3 = len(pd.read_csv(ROOT / "results" / "frozen_week3" / "bootstrap_cis.csv"))
    n_w4 = len(ind_cirows) + len(rfc_cirows) + len(mlm_cirows)
    counts = {"week2_comparisons": n_w2, "week3_comparisons": n_w3, "week4_comparisons": n_w4,
              "total_weeks_2_to_4": n_w2 + n_w3 + n_w4, "main_claim_family_m": len(main_claims)}
    (out_dir / "step7_comparison_counts.json").write_text(json.dumps(counts, indent=2) + "\n", encoding="utf-8")

    print("Total comparisons across Weeks 2-4:", counts)
    print(hb_df[["claim_id", "comparison", "n", "diff", "ci_low", "ci_high", "p_uncorrected", "p_holm", "sig_holm_0.05"]].to_string(index=False))


if __name__ == "__main__":
    main()
