"""Matched two- and three-channel comparisons at k=20 and k=60, with positive-only sensitivity."""
from __future__ import annotations

import hashlib
import json
import sys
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
from extractor import tok_identifier  # noqa: E402
from identifier_channel import IdentifierIndex  # noqa: E402
from loader import load_all_passages  # noqa: E402

SEED = 42
N_BOOT = 10000
BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
TEMPLATE_STOP = {
    "what", "does", "mean", "find", "how", "use", "where", "documented",
    "is", "to", "explain", "overview", "concepts", "behind", "are", "the",
}
STOP_PRIMARY = set(STOPWORDS_EN) | TEMPLATE_STOP
METRICS = ["ndcg@10", "mrr@10", "recall@10", "precision@5"]


def fuse_rrf_one(per_chan: list[dict[str, float]], k: int, top_k: int = 100) -> dict[str, float]:
    acc: dict[str, float] = {}
    for d in per_chan:
        if not d:
            continue
        for rank, pid in enumerate(d.keys(), start=1):
            acc[pid] = acc.get(pid, 0.0) + 1.0 / (k + rank)
    return dict(sorted(acc.items(), key=lambda x: (-x[1], x[0]))[:top_k])


def paired_stats(a: np.ndarray, b: np.ndarray, n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    rng = np.random.default_rng(seed)
    diff = a - b
    n = len(diff)
    obs = float(diff.mean())
    idx = rng.integers(0, n, size=(n_boot, n))
    lo, hi = np.percentile(diff[idx].mean(axis=1), [2.5, 97.5])
    signs = rng.choice([-1.0, 1.0], size=(n_boot, n))
    pval = float((np.sum(np.abs((signs * diff[None, :]).mean(axis=1)) >= abs(obs) - 1e-12) + 1) / (n_boot + 1))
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


def main():
    fc = json.loads((ROOT / "results" / "frozen_week3" / "frozen_config.json").read_text(encoding="utf-8"))
    cfg = fc["config"]
    top_k = cfg["top_k"]
    out_dir = ROOT / "results" / "week5"
    out_dir.mkdir(parents=True, exist_ok=True)

    passages = load_all_passages(ROOT)
    pids = [p["passage_id"] for p in passages]
    qs = [json.loads(ln) for ln in (ROOT / "benchmark" / "queries.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    test_qs = [q for q in qs if q["split"] == "test"]
    qrels = {q["query_id"]: {q["relevant_passage_id"]: 1} for q in test_qs}

    # Build E2-dual, E3 (cached BGE), I2
    bm25_e2d = bm25s.BM25()
    bm25_e2d.index([tok_identifier(p["text"], STOP_PRIMARY, dual=True) or ["__empty__"] for p in passages], show_progress=False)
    bge_embs = np.load(ROOT / "results" / "cache" / "bge_small_corpus_embs.npy")
    faiss_bge = faiss.IndexFlatIP(bge_embs.shape[1])
    faiss_bge.add(bge_embs)
    bge_model = SentenceTransformer(cfg["dense_model"], device="cpu")
    idx_i2 = IdentifierIndex(passages, mode="I2",
                             alias_weight=cfg["identifier_channel"]["I2"]["alias_weight"],
                             max_single_df=cfg["identifier_channel"]["I2"]["max_single_df"])

    qtexts = [q["query"] for q in test_qs]
    res2, sc2 = bm25_e2d.retrieve([tok_identifier(t, STOP_PRIMARY, dual=True) or ["__empty__"] for t in qtexts], k=top_k, show_progress=False)
    qembs = bge_model.encode([BGE_QUERY_PREFIX + t for t in qtexts], batch_size=64, normalize_embeddings=True,
                             show_progress_bar=False, convert_to_numpy=True).astype("float32")
    sc3, idx3 = faiss_bge.search(qembs, top_k)

    e2d_r, e3_r, i2_r = {}, {}, {}
    for i, q in enumerate(test_qs):
        qid = q["query_id"]
        e2d_r[qid] = {pids[int(j)]: float(s) for j, s in zip(res2[i], sc2[i])}
        e3_r[qid] = {pids[int(j)]: float(s) for j, s in zip(idx3[i], sc3[i])}
        i2_r[qid] = idx_i2.retrieve_one(q["query"], STOP_PRIMARY, top_k=top_k)

    runs = {
        "E2-dual": e2d_r,
        "RRF_E2-dual_E3_k20": {q["query_id"]: fuse_rrf_one([e2d_r[q["query_id"]], e3_r[q["query_id"]]], k=20, top_k=top_k) for q in test_qs},
        "RRF_E2-dual_E3_k60": {q["query_id"]: fuse_rrf_one([e2d_r[q["query_id"]], e3_r[q["query_id"]]], k=60, top_k=top_k) for q in test_qs},
        "E6_E2-dual_I2_k20": {q["query_id"]: fuse_rrf_one([e2d_r[q["query_id"]], e3_r[q["query_id"]], i2_r[q["query_id"]]], k=20, top_k=top_k) for q in test_qs},
    }

    runs["E6_k60"]={qid:fuse_rrf_one([e2d_r[qid],e3_r[qid],i2_r[qid]],60) for qid in e2d_r}
    positive = {qid:{pid:v for pid,v in row.items() if v>0} for qid,row in e2d_r.items()}
    for name,channels in [('positive_E2',[positive]),('positive_pair',[positive,e3_r]),('positive_E6',[positive,e3_r,i2_r])]:
        runs[name]=positive if len(channels)==1 else {qid:fuse_rrf_one([r[qid] for r in channels],20) for qid in positive}
    (out_dir/'rankings.json').write_text(json.dumps(runs))
    slices = {
        "Q-exact": [q["query_id"] for q in test_qs if q["query_type"] == "Q-exact"],
        "Q-partial": [q["query_id"] for q in test_qs if q["query_type"] == "Q-partial"],
        "Q-paraphrase": [q["query_id"] for q in test_qs if q["query_type"] == "Q-paraphrase"],
        "IDQ_pooled": [q["query_id"] for q in test_qs if q["query_type"] != "Q-control"],
        "Q-control": [q["query_id"] for q in test_qs if q["query_type"] == "Q-control"],
    }

    mrows, cirows = [], []
    pq = {s: {} for s in slices}
    for sname, qids in slices.items():
        sq = Qrels({qid: qrels[qid] for qid in qids})
        for sysname, r in runs.items():
            sr = Run({qid: (r.get(qid) or {"__none__": 0.0}) for qid in qids}, name=sysname)
            ev = evaluate(sq, sr, METRICS, return_mean=True)
            pq[sname][sysname] = np.array([sr.scores["ndcg@10"][qid] for qid in qids], dtype=float)
            mrows.append({
                "slice": sname, "system": sysname, "n": len(qids),
                "nDCG@10": round(float(ev["ndcg@10"]), 4),
                "MRR@10": round(float(ev["mrr@10"]), 4),
                "Recall@10": round(float(ev["recall@10"]), 4),
                "Precision@5": round(float(ev["precision@5"]), 4),
            })
        for ctrl in ("RRF_E2-dual_E3_k20", "RRF_E2-dual_E3_k60"):
            candidate="E6_k60" if ctrl.endswith("60") else "E6_E2-dual_I2_k20"
            st = paired_stats(pq[sname][candidate], pq[sname][ctrl])
            cirows.append({"slice": sname, "comparison": f"{candidate} vs {ctrl}", **st})

        pd.DataFrame(pq[sname],index=qids).to_csv(out_dir/(sname+".csv"))
    mdf = pd.DataFrame(mrows)
    cdf = pd.DataFrame(cirows)
    mdf.to_csv(out_dir / "c9_missing_control.csv", index=False)
    cdf.to_csv(out_dir / "c9_bootstrap_cis.csv", index=False)

    print("=== STEP 1: MISSING CONTROL RRF(E2-dual, E3) (Frozen Test) ===")
    print(mdf.pivot(index="system", columns="slice", values="nDCG@10")[["Q-exact", "Q-partial", "Q-paraphrase", "IDQ_pooled", "Q-control"]].to_string())
    print("\n=== C9 PAIRED BOOTSTRAP CIs (nDCG@10, 10,000 resamples) ===")
    print(cdf.to_string(index=False))


if __name__ == "__main__":
    main()
