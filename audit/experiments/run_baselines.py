"""Run Week 2 baselines E1, E2, E2-dual, E3 (bge-small-en-v1.5 + FAISS), E4 (RRF k=60).

Evaluates on dev first, then frozen test, both WITH and WITHOUT template stopwords,
using ranx for nDCG@10, MRR@10, Recall@10, Precision@5, plus 10,000-resample paired
bootstrap 95% CIs on nDCG@10.

Usage: python experiments/run_baselines.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import bm25s
import faiss
import numpy as np
import pandas as pd
from bm25s.stopwords import STOPWORDS_EN
from ranx import Qrels, Run, evaluate, fuse
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "corpus"))
sys.path.insert(0, str(ROOT / "extraction"))
from extractor import tok_default, tok_identifier  # noqa: E402
from loader import load_all_passages  # noqa: E402

SEED = 42
TOP_K = 100
RRF_K = 60
N_BOOT = 10000
DENSE_MODEL = "BAAI/bge-small-en-v1.5"
BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

TEMPLATE_STOP = {
    "what", "does", "mean", "find", "how", "use", "where", "documented",
    "is", "to", "explain", "overview", "concepts", "behind", "are", "the",
}
METRICS = ["ndcg@10", "mrr@10", "recall@10", "precision@5"]
QTYPES = ["Q-exact", "Q-partial", "Q-paraphrase", "Q-control"]


def build_bm25_run(passages: list[dict], queries: list[dict], tok_fn) -> dict[str, dict[str, float]]:
    pids = [p["passage_id"] for p in passages]
    corpus_toks = [tok_fn(p["text"]) or ["__empty__"] for p in passages]
    retriever = bm25s.BM25()
    retriever.index(corpus_toks, show_progress=False)

    qtoks = [tok_fn(q["query"]) or ["__empty__"] for q in queries]
    res, scores = retriever.retrieve(qtoks, k=min(TOP_K, len(passages)), show_progress=False)

    run_dict: dict[str, dict[str, float]] = {}
    for i, q in enumerate(queries):
        run_dict[q["query_id"]] = {pids[int(idx)]: float(sc) for idx, sc in zip(res[i], scores[i])}
    return run_dict


def build_dense_run(passages: list[dict], queries: list[dict], cache_dir: Path) -> dict[str, dict[str, float]]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    emb_path = cache_dir / "bge_small_corpus_embs.npy"
    pids = [p["passage_id"] for p in passages]

    print(f"Loading dense encoder {DENSE_MODEL} on CPU...")
    model = SentenceTransformer(DENSE_MODEL, device="cpu")
    t0 = time.time()
    if emb_path.exists():
        p_embs = np.load(emb_path)
        if p_embs.shape[0] != len(passages):
            p_embs = None
    else:
        p_embs = None

    if p_embs is None:
        print(f"Encoding {len(passages)} passages on CPU...")
        texts = [p["text"] for p in passages]
        p_embs = model.encode(
            texts,
            batch_size=64,
            normalize_embeddings=True,
            show_progress_bar=True,
            convert_to_numpy=True,
        ).astype("float32")
        np.save(emb_path, p_embs)
        print(f"Encoded corpus in {time.time() - t0:.1f}s, shape={p_embs.shape}")

    index = faiss.IndexFlatIP(p_embs.shape[1])
    index.add(p_embs)

    q_texts = [BGE_QUERY_PREFIX + q["query"] for q in queries]
    q_embs = model.encode(
        q_texts,
        batch_size=64,
        normalize_embeddings=True,
        show_progress_bar=False,
        convert_to_numpy=True,
    ).astype("float32")

    scores, indices = index.search(q_embs, min(TOP_K, len(passages)))
    run_dict: dict[str, dict[str, float]] = {}
    for i, q in enumerate(queries):
        run_dict[q["query_id"]] = {pids[int(idx)]: float(sc) for idx, sc in zip(indices[i], scores[i])}
    return run_dict


def paired_bootstrap_ci(a: np.ndarray, b: np.ndarray, n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    """Paired bootstrap of mean(a - b) with 95% percentile CI."""
    rng = np.random.default_rng(seed)
    diff = a - b
    n = len(diff)
    obs = float(diff.mean())
    idx = rng.integers(0, n, size=(n_boot, n))
    boot_means = diff[idx].mean(axis=1)
    lo, hi = np.percentile(boot_means, [2.5, 97.5])
    return {
        "n": n,
        "mean_a": float(a.mean()),
        "mean_b": float(b.mean()),
        "diff": obs,
        "ci_low": float(lo),
        "ci_high": float(hi),
        "excludes_zero": bool((lo > 0) or (hi < 0)),
    }


def eval_slice(qrels_dict: dict, runs: dict[str, Run], qids: list[str]) -> tuple[list[dict], dict[str, dict[str, np.ndarray]]]:
    sub_qrels = Qrels({qid: qrels_dict[qid] for qid in qids})
    rows = []
    per_q_ndcg: dict[str, np.ndarray] = {}
    per_q_recall: dict[str, np.ndarray] = {}
    for name, full_run in runs.items():
        sub_run = Run({qid: full_run.run[qid] for qid in qids}, name=name)
        res = evaluate(sub_qrels, sub_run, METRICS, return_mean=True)
        # Per-query scores for bootstrap & gate closure (ranx stores dict[qid, float] in sub_run.scores)
        pq_ndcg = sub_run.scores["ndcg@10"]
        pq_rec = sub_run.scores["recall@10"]
        per_q_ndcg[name] = np.array([pq_ndcg[qid] for qid in qids], dtype=float)
        per_q_recall[name] = np.array([pq_rec[qid] for qid in qids], dtype=float)
        rows.append({
            "system": name,
            "n": len(qids),
            "nDCG@10": round(float(res["ndcg@10"]), 4),
            "MRR@10": round(float(res["mrr@10"]), 4),
            "Recall@10": round(float(res["recall@10"]), 4),
            "Precision@5": round(float(res["precision@5"]), 4),
        })
    return rows, {"ndcg@10": per_q_ndcg, "recall@10": per_q_recall}


def main():
    out_dir = ROOT / "results" / "week2"
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_dir = ROOT / "results" / "cache"

    passages = load_all_passages(ROOT)
    queries = [json.loads(ln) for ln in (ROOT / "benchmark" / "queries.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    eval_queries = [q for q in queries if q["split"] in ("dev", "test")]
    qrels_all = {q["query_id"]: {q["relevant_passage_id"]: 1} for q in eval_queries}

    # E3 (dense) does not depend on stopword list
    e3_dict = build_dense_run(passages, eval_queries, cache_dir)
    e3_run = Run(e3_dict, name="E3")

    all_metric_rows = []
    all_ci_rows = []
    gate_summary = {}

    conditions = [
        ("with_template_stopwords", set(STOPWORDS_EN) | TEMPLATE_STOP),
        ("without_template_stopwords", set(STOPWORDS_EN)),
    ]

    for cond_name, stop_set in conditions:
        print(f"\n=== Condition: {cond_name} ===")
        e1_dict = build_bm25_run(passages, eval_queries, lambda t, s=stop_set: tok_default(t, s))
        e2_dict = build_bm25_run(passages, eval_queries, lambda t, s=stop_set: tok_identifier(t, s, dual=False))
        e2d_dict = build_bm25_run(passages, eval_queries, lambda t, s=stop_set: tok_identifier(t, s, dual=True))

        e1_run = Run(e1_dict, name="E1")
        e2_run = Run(e2_dict, name="E2")
        e2d_run = Run(e2d_dict, name="E2-dual")
        e4_run = fuse([e1_run, e3_run], norm="min-max", method="rrf", params={"k": RRF_K})
        e4_run.name = "E4"

        runs = {"E1": e1_run, "E2": e2_run, "E2-dual": e2d_run, "E3": e3_run, "E4": e4_run}

        # Save per-query rank/hit table for test + dev (useful for error analysis)
        pq_rows = []
        for q in eval_queries:
            qid = q["query_id"]
            rel = q["relevant_passage_id"]
            row = {
                "condition": cond_name,
                "split": q["split"],
                "query_id": qid,
                "query_type": q["query_type"],
                "id_type": q["id_type"],
                "corpus": q["corpus"],
                "query": q["query"],
                "relevant_passage_id": rel,
            }
            for sname, r in runs.items():
                ranked = list(r.run[qid].keys())
                rk = ranked.index(rel) + 1 if rel in ranked else None
                row[f"{sname}_rank"] = rk
                row[f"{sname}_hit10"] = 1 if (rk is not None and rk <= 10) else 0
            pq_rows.append(row)
        pd.DataFrame(pq_rows).to_csv(out_dir / f"per_query_{cond_name}.csv", index=False)

        # Evaluate dev first, then test
        for split in ("dev", "test"):
            sp_qs = [q for q in eval_queries if q["split"] == split]
            slices = {qt: [q["query_id"] for q in sp_qs if q["query_type"] == qt] for qt in QTYPES}
            slices["IDQ_pooled"] = [q["query_id"] for q in sp_qs if q["query_type"] != "Q-control"]

            slice_pq = {}
            for sname, qids in slices.items():
                mrows, pq = eval_slice(qrels_all, runs, qids)
                slice_pq[sname] = pq
                for mr in mrows:
                    all_metric_rows.append({"condition": cond_name, "split": split, "slice": sname, **mr})

                # Paired bootstrap CIs on nDCG@10
                for a_name, b_name in [("E2", "E1"), ("E2-dual", "E1"), ("E4", "E1"), ("E4", "E3")]:
                    ci = paired_bootstrap_ci(pq["ndcg@10"][a_name], pq["ndcg@10"][b_name])
                    all_ci_rows.append({
                        "condition": cond_name,
                        "split": split,
                        "slice": sname,
                        "comparison": f"{a_name} vs {b_name}",
                        **{k: (round(v, 4) if isinstance(v, float) else v) for k, v in ci.items()},
                    })

            # Compute exact gate.md closure & control regression
            idq_rec = slice_pq["IDQ_pooled"]["recall@10"]
            ctrl_rec = slice_pq["Q-control"]["recall@10"]
            m1_mask = idq_rec["E1"] == 0.0
            n_m1 = int(m1_mask.sum())
            g = {"n_idq": len(idq_rec["E1"]), "n_m1": n_m1, "e1_idq_r10": float(idq_rec["E1"].mean()),
                 "e1_ctrl_r10": float(ctrl_rec["E1"].mean())}
            for cand in ("E2", "E2-dual", "E3", "E4"):
                closed = int((idq_rec[cand][m1_mask] == 1.0).sum()) if n_m1 else 0
                closure = closed / n_m1 if n_m1 else float("nan")
                ctrl_reg_pp = (float(ctrl_rec["E1"].mean()) - float(ctrl_rec[cand].mean())) * 100.0
                g[cand] = {
                    "idq_r10": round(float(idq_rec[cand].mean()), 4),
                    "closed_of_m1": closed,
                    "closure": round(closure, 4),
                    "open_frac": round(1.0 - closure, 4),
                    "ctrl_r10": round(float(ctrl_rec[cand].mean()), 4),
                    "ctrl_reg_pp": round(ctrl_reg_pp, 2),
                }
            gate_summary[f"{cond_name}::{split}"] = g
            print(f"  [{split}] M1={n_m1}/{g['n_idq']} (E1 IDQ R@10={g['e1_idq_r10']:.4f}, ctrl={g['e1_ctrl_r10']:.4f})")
            for cand in ("E2", "E2-dual", "E3", "E4"):
                c = g[cand]
                print(f"    {cand:7s}: IDQ R@10={c['idq_r10']:.4f}, closes {c['closed_of_m1']}/{n_m1} ({c['closure']*100:.1f}%), ctrl R@10={c['ctrl_r10']:.4f} (reg={c['ctrl_reg_pp']:+.2f}pp)")

    mdf = pd.DataFrame(all_metric_rows)
    mdf.to_csv(out_dir / "baseline_metrics.csv", index=False)
    cdf = pd.DataFrame(all_ci_rows)
    cdf.to_csv(out_dir / "bootstrap_cis.csv", index=False)
    (out_dir / "gate_evaluation.json").write_text(json.dumps(gate_summary, indent=2) + "\n", encoding="utf-8")
    print("\nSaved results/week2/baseline_metrics.csv, bootstrap_cis.csv, gate_evaluation.json")


if __name__ == "__main__":
    main()
