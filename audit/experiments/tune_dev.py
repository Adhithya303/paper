"""Dev-only tuning for Week 3 (E5, E6, E7, E8, E9). NEVER accesses the frozen test split.

Pre-registered dev search space (written before running):
- Identifier channel: I1 (exact), I2 (partial, alias_weight in {0.5, 0.8, 1.0}), I_raw (ablation).
- E6 (3-way RRF): lexical in {E1, E2-dual}, id in {I1, I2}, k in {20, 60}.
- E7 (3-way z-score weighted fusion): lexical in {E1, E2-dual}, id = best I2 alias_weight,
  z-score computed over candidate union C(q) (missing = 0.0; abstaining channel = all 0.0),
  weight grid on 3-simplex (step 0.1):
    w_lex in {0.2, 0.3, 0.4, 0.5}, w_dense in {0.1, 0.2, 0.3, 0.4},
    w_id = round(1 - w_lex - w_dense, 2) with 0.2 <= w_id <= 0.6.
- E8 (ablation): RRF(lexical, E3, I_raw, k=60) for lexical in {E1, E2-dual}.
- E9 (no dense): RRF(E2-dual, I2, k=60) and RRF(E2-dual, I1, k=60).

Usage: python experiments/tune_dev.py
"""
from __future__ import annotations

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
from extractor import tok_default, tok_identifier  # noqa: E402
from identifier_channel import IdentifierIndex  # noqa: E402
from loader import load_all_passages  # noqa: E402

TOP_K = 100
DENSE_MODEL = "BAAI/bge-small-en-v1.5"
BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
TEMPLATE_STOP = {
    "what", "does", "mean", "find", "how", "use", "where", "documented",
    "is", "to", "explain", "overview", "concepts", "behind", "are", "the",
}
STOP_PRIMARY = set(STOPWORDS_EN) | TEMPLATE_STOP


def run_bm25(passages: list[dict], queries: list[dict], tok_fn) -> dict[str, dict[str, float]]:
    pids = [p["passage_id"] for p in passages]
    ctoks = [tok_fn(p["text"]) or ["__empty__"] for p in passages]
    ret = bm25s.BM25()
    ret.index(ctoks, show_progress=False)
    qtoks = [tok_fn(q["query"]) or ["__empty__"] for q in queries]
    res, scores = ret.retrieve(qtoks, k=min(TOP_K, len(passages)), show_progress=False)
    return {q["query_id"]: {pids[int(idx)]: float(sc) for idx, sc in zip(res[i], scores[i])} for i, q in enumerate(queries)}


def run_dense_cached(passages: list[dict], queries: list[dict]) -> dict[str, dict[str, float]]:
    pids = [p["passage_id"] for p in passages]
    p_embs = np.load(ROOT / "results" / "cache" / "bge_small_corpus_embs.npy")
    assert p_embs.shape[0] == len(passages)
    index = faiss.IndexFlatIP(p_embs.shape[1])
    index.add(p_embs)
    model = SentenceTransformer(DENSE_MODEL, device="cpu")
    q_embs = model.encode([BGE_QUERY_PREFIX + q["query"] for q in queries],
                          batch_size=64, normalize_embeddings=True, show_progress_bar=False,
                          convert_to_numpy=True).astype("float32")
    scores, indices = index.search(q_embs, min(TOP_K, len(passages)))
    return {q["query_id"]: {pids[int(idx)]: float(sc) for idx, sc in zip(indices[i], scores[i])} for i, q in enumerate(queries)}


def fuse_rrf(runs: list[dict[str, dict[str, float]]], qids: list[str], k: int = 60, top_k: int = TOP_K) -> dict[str, dict[str, float]]:
    out = {}
    for qid in qids:
        acc: dict[str, float] = {}
        for r in runs:
            d = r.get(qid, {})
            if not d:
                continue
            for rank, pid in enumerate(d.keys(), start=1):
                acc[pid] = acc.get(pid, 0.0) + 1.0 / (k + rank)
        top = sorted(acc.items(), key=lambda x: (-x[1], x[0]))[:top_k]
        out[qid] = dict(top)
    return out


def fuse_zscore(runs: list[dict[str, dict[str, float]]], weights: list[float], qids: list[str], top_k: int = TOP_K) -> dict[str, dict[str, float]]:
    """Weighted fusion with per-query z-score normalization over candidate union C(q).
    If a channel returns empty (abstains), its z-scores are all 0.0.
    """
    out = {}
    for qid in qids:
        cands = list({pid for r in runs for pid in r.get(qid, {}).keys()})
        if not cands:
            out[qid] = {}
            continue
        total = np.zeros(len(cands), dtype=np.float64)
        for r, w in zip(runs, weights):
            d = r.get(qid, {})
            if not d or w == 0.0:
                continue
            vals = np.array([d.get(pid, 0.0) for pid in cands], dtype=np.float64)
            std = float(vals.std())
            if std > 1e-12:
                z = (vals - float(vals.mean())) / std
            else:
                z = np.zeros_like(vals)
            total += w * z
        order = np.argsort(-total)[:top_k]
        out[qid] = {cands[int(i)]: float(total[int(i)]) for i in order}
    return out


def eval_dev(run_dict: dict[str, dict[str, float]], qrels_all: dict, slices: dict[str, list[str]]) -> dict:
    res = {}
    for sname, qids in slices.items():
        sq = Qrels({qid: qrels_all[qid] for qid in qids})
        sr = Run({qid: run_dict.get(qid, {"__none__": 0.0}) or {"__none__": 0.0} for qid in qids})
        ev = evaluate(sq, sr, ["ndcg@10", "recall@10"], return_mean=True)
        res[f"{sname}_ndcg10"] = round(float(ev["ndcg@10"]), 4)
        res[f"{sname}_r10"] = round(float(ev["recall@10"]), 4)
    return res


def main():
    out_dir = ROOT / "results" / "week3"
    out_dir.mkdir(parents=True, exist_ok=True)

    passages = load_all_passages(ROOT)
    queries = [json.loads(ln) for ln in (ROOT / "benchmark" / "queries.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    # STRICT DEV-ONLY GUARD
    dev_queries = [q for q in queries if q["split"] == "dev"]
    assert all(q["split"] == "dev" for q in dev_queries)
    dev_qids = [q["query_id"] for q in dev_queries]
    qrels_dev = {q["query_id"]: {q["relevant_passage_id"]: 1} for q in dev_queries}
    slices = {
        "Q-exact": [q["query_id"] for q in dev_queries if q["query_type"] == "Q-exact"],
        "Q-partial": [q["query_id"] for q in dev_queries if q["query_type"] == "Q-partial"],
        "Q-paraphrase": [q["query_id"] for q in dev_queries if q["query_type"] == "Q-paraphrase"],
        "Q-control": [q["query_id"] for q in dev_queries if q["query_type"] == "Q-control"],
        "IDQ": [q["query_id"] for q in dev_queries if q["query_type"] != "Q-control"],
    }

    print(f"Building dev runs for {len(dev_queries)} dev queries (ZERO test queries loaded)...")
    e1 = run_bm25(passages, dev_queries, lambda t: tok_default(t, STOP_PRIMARY))
    e2d = run_bm25(passages, dev_queries, lambda t: tok_identifier(t, STOP_PRIMARY, dual=True))
    e3 = run_dense_cached(passages, dev_queries)
    e4 = fuse_rrf([e1, e3], dev_qids, k=60)

    idx_i1 = IdentifierIndex(passages, mode="I1")
    idx_iraw = IdentifierIndex(passages, mode="I_raw")
    r_i1 = idx_i1.retrieve_batch(dev_queries, STOP_PRIMARY, top_k=TOP_K)
    r_iraw = idx_iraw.retrieve_batch(dev_queries, STOP_PRIMARY, top_k=TOP_K)

    r_i2_by_w = {}
    for aw in (0.5, 0.8, 1.0):
        idx_i2 = IdentifierIndex(passages, mode="I2", alias_weight=aw)
        r_i2_by_w[aw] = idx_i2.retrieve_batch(dev_queries, STOP_PRIMARY, top_k=TOP_K)

    rows = []
    e1_ctrl_r10 = eval_dev(e1, qrels_dev, {"Q-control": slices["Q-control"]})["Q-control_r10"]

    def log_cfg(family: str, name: str, params: dict, run_dict: dict):
        m = eval_dev(run_dict, qrels_dev, slices)
        m["ctrl_reg_pp"] = round((e1_ctrl_r10 - m["Q-control_r10"]) * 100.0, 2)
        rows.append({"family": family, "config_name": name, "params": json.dumps(params), **m})

    # Reference baselines on dev (for direct comparison in dev_configs.csv)
    log_cfg("ref", "E1_ref", {}, e1)
    log_cfg("ref", "E2-dual_ref", {}, e2d)
    log_cfg("ref", "E3_ref", {}, e3)
    log_cfg("ref", "E4_ref", {"k": 60}, e4)

    # E5: identifier alone
    log_cfg("E5", "E5_I1", {"mode": "I1"}, r_i1)
    for aw in (0.5, 0.8, 1.0):
        log_cfg("E5", f"E5_I2_aw{aw}", {"mode": "I2", "alias_weight": aw}, r_i2_by_w[aw])

    # E6: RRF(lexical, dense, id)
    for lex_name, lex_run in [("E1", e1), ("E2-dual", e2d)]:
        for k in (20, 60):
            log_cfg("E6", f"E6_{lex_name}_I1_k{k}", {"lex": lex_name, "id": "I1", "k": k},
                    fuse_rrf([lex_run, e3, r_i1], dev_qids, k=k))
            for aw in (0.5, 0.8, 1.0):
                log_cfg("E6", f"E6_{lex_name}_I2_aw{aw}_k{k}", {"lex": lex_name, "id": "I2", "alias_weight": aw, "k": k},
                        fuse_rrf([lex_run, e3, r_i2_by_w[aw]], dev_qids, k=k))

    # Pick best I2 alias_weight on dev E5 for E7 grid
    best_aw = max((0.5, 0.8, 1.0), key=lambda aw: eval_dev(r_i2_by_w[aw], qrels_dev, {"IDQ": slices["IDQ"]})["IDQ_ndcg10"])
    print(f"Best dev alias_weight for I2: {best_aw}")

    # E7: Weighted z-score fusion on pre-registered 3-simplex grid
    grid = []
    for wl in (0.2, 0.3, 0.4, 0.5):
        for wd in (0.1, 0.2, 0.3, 0.4):
            wi = round(1.0 - wl - wd, 2)
            if 0.2 <= wi <= 0.6:
                grid.append((wl, wd, wi))
    print(f"E7 weight grid size: {len(grid)} triples x 2 lexical = {len(grid)*2} configs")
    for lex_name, lex_run in [("E1", e1), ("E2-dual", e2d)]:
        for wl, wd, wi in grid:
            log_cfg("E7", f"E7_{lex_name}_w{wl}_{wd}_{wi}",
                    {"lex": lex_name, "id": "I2", "alias_weight": best_aw, "w_lex": wl, "w_dense": wd, "w_id": wi},
                    fuse_zscore([lex_run, e3, r_i2_by_w[best_aw]], [wl, wd, wi], dev_qids))

    # E8: E6 without identifier normalization (I_raw ablation)
    for lex_name, lex_run in [("E1", e1), ("E2-dual", e2d)]:
        log_cfg("E8", f"E8_{lex_name}_Iraw_k60", {"lex": lex_name, "id": "I_raw", "k": 60},
                fuse_rrf([lex_run, e3, r_iraw], dev_qids, k=60))

    # E9: RRF(E2-dual, identifier), no dense
    log_cfg("E9", "E9_E2dual_I1_k60", {"lex": "E2-dual", "id": "I1", "k": 60},
            fuse_rrf([e2d, r_i1], dev_qids, k=60))
    log_cfg("E9", f"E9_E2dual_I2_aw{best_aw}_k60", {"lex": "E2-dual", "id": "I2", "alias_weight": best_aw, "k": 60},
            fuse_rrf([e2d, r_i2_by_w[best_aw]], dev_qids, k=60))

    df = pd.DataFrame(rows)
    df.to_csv(out_dir / "dev_configs.csv", index=False)

    n_tuned = int((df["family"] != "ref").sum())
    print(f"\nLogged {len(df)} total rows ({n_tuned} Week 3 dev configs + 4 reference baselines) to results/week3/dev_configs.csv")
    print("\nTop 15 configs by dev IDQ_ndcg10 (with ctrl_reg_pp <= 5.0):")
    valid = df[df["ctrl_reg_pp"] <= 5.0].sort_values("IDQ_ndcg10", ascending=False)
    cols = ["family", "config_name", "IDQ_ndcg10", "IDQ_r10", "Q-exact_ndcg10", "Q-partial_ndcg10", "Q-paraphrase_ndcg10", "Q-control_ndcg10", "ctrl_reg_pp"]
    print(valid[cols].head(15).to_string(index=False))
    print("\nBest per family:")
    for fam in ("ref", "E5", "E6", "E7", "E8", "E9"):
        sub = df[df["family"] == fam].sort_values("IDQ_ndcg10", ascending=False).head(2)
        print(sub[cols].to_string(index=False))
        print("---")


if __name__ == "__main__":
    main()
