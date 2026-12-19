"""Run frozen_config.json ONCE on the frozen test split + 32 hand-written partial test queries.

Produces:
- results/week3/test_metrics.csv
- results/week3/bootstrap_cis.csv
- results/week3/latency_memory.json
- results/week3/gate_week3.json

Usage: python experiments/run_test_once.py
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
import tracemalloc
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

SEED = 42
N_BOOT = 10000
BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
TEMPLATE_STOP = {
    "what", "does", "mean", "find", "how", "use", "where", "documented",
    "is", "to", "explain", "overview", "concepts", "behind", "are", "the",
}
STOP_PRIMARY = set(STOPWORDS_EN) | TEMPLATE_STOP
METRICS = ["ndcg@10", "mrr@10", "recall@10", "precision@5"]


def verify_frozen():
    fc = json.loads((ROOT / "frozen_config.json").read_text(encoding="utf-8"))
    canonical = json.dumps(fc["config"], sort_keys=True, separators=(",", ":")).encode("utf-8")
    actual_cfg_hash = hashlib.sha256(canonical).hexdigest()
    assert actual_cfg_hash == fc["config_sha256"], "frozen_config.json hash mismatch!"

    actual_test_hash = hashlib.sha256((ROOT / "splits" / "test_ids.txt").read_bytes()).hexdigest()
    assert actual_test_hash == fc["config"]["test_ids_sha256"], "splits/test_ids.txt hash mismatch!"
    return fc


def fuse_rrf_one(per_chan: list[dict[str, float]], k: int = 60, top_k: int = 100) -> dict[str, float]:
    acc: dict[str, float] = {}
    for d in per_chan:
        if not d:
            continue
        for rank, pid in enumerate(d.keys(), start=1):
            acc[pid] = acc.get(pid, 0.0) + 1.0 / (k + rank)
    return dict(sorted(acc.items(), key=lambda x: (-x[1], x[0]))[:top_k])


def fuse_zscore_one(per_chan: list[dict[str, float]], weights: list[float], top_k: int = 100) -> dict[str, float]:
    cands = list({pid for d in per_chan for pid in d.keys()})
    if not cands:
        return {}
    total = np.zeros(len(cands), dtype=np.float64)
    for d, w in zip(per_chan, weights):
        if not d or w == 0.0:
            continue
        vals = np.array([d.get(pid, 0.0) for pid in cands], dtype=np.float64)
        std = float(vals.std())
        if std > 1e-12:
            total += w * ((vals - float(vals.mean())) / std)
    order = np.argsort(-total)[:top_k]
    return {cands[int(i)]: float(total[int(i)]) for i in order}


def paired_bootstrap_ci(a: np.ndarray, b: np.ndarray, n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    rng = np.random.default_rng(seed)
    diff = a - b
    n = len(diff)
    obs = float(diff.mean())
    idx = rng.integers(0, n, size=(n_boot, n))
    boot_means = diff[idx].mean(axis=1)
    lo, hi = np.percentile(boot_means, [2.5, 97.5])
    return {
        "n": n,
        "mean_a": round(float(a.mean()), 4),
        "mean_b": round(float(b.mean()), 4),
        "diff": round(obs, 4),
        "ci_low": round(float(lo), 4),
        "ci_high": round(float(hi), 4),
        "excludes_zero": bool((lo > 0) or (hi < 0)),
    }


def main():
    fc = verify_frozen()
    cfg = fc["config"]
    top_k = cfg["top_k"]
    out_dir = ROOT / "results" / "week3"
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Verified frozen_config.json (sha256={fc['config_sha256'][:12]}..., ts={fc['frozen_timestamp_utc']})")
    passages = load_all_passages(ROOT)
    pids = [p["passage_id"] for p in passages]

    queries = [json.loads(ln) for ln in (ROOT / "benchmark" / "queries.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    test_queries = [q for q in queries if q["split"] == "test"]
    hw_queries = [json.loads(ln) for ln in (ROOT / "benchmark" / "handwritten_partial_test.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    all_eval_qs = test_queries + hw_queries
    all_qids = [q["query_id"] for q in all_eval_qs]
    qrels_all = {q["query_id"]: {q["relevant_passage_id"]: 1} for q in all_eval_qs}

    # --- Build indices with timing & peak memory (Step 8) ---
    lat_mem = {"n_passages": len(passages), "n_test_queries": len(test_queries), "stages": {}}

    # E1 BM25
    tracemalloc.start()
    t0 = time.perf_counter()
    c1 = [tok_default(p["text"], STOP_PRIMARY) or ["__empty__"] for p in passages]
    bm25_e1 = bm25s.BM25()
    bm25_e1.index(c1, show_progress=False)
    t_build_e1 = (time.perf_counter() - t0) * 1000.0
    _, pk_e1 = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    # E2-dual BM25
    tracemalloc.start()
    t0 = time.perf_counter()
    c2d = [tok_identifier(p["text"], STOP_PRIMARY, dual=True) or ["__empty__"] for p in passages]
    bm25_e2d = bm25s.BM25()
    bm25_e2d.index(c2d, show_progress=False)
    t_build_e2d = (time.perf_counter() - t0) * 1000.0
    _, pk_e2d = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    # Identifier indices (I1, I2, I_raw)
    idx_i1 = IdentifierIndex(passages, mode="I1")
    idx_iraw = IdentifierIndex(passages, mode="I_raw")
    tracemalloc.start()
    t0 = time.perf_counter()
    idx_i2 = IdentifierIndex(passages, mode="I2",
                             alias_weight=cfg["identifier_channel"]["I2"]["alias_weight"],
                             max_single_df=cfg["identifier_channel"]["I2"]["max_single_df"])
    t_build_i2 = (time.perf_counter() - t0) * 1000.0
    _, pk_i2 = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    # Dense FAISS index (cached embeddings)
    tracemalloc.start()
    t0 = time.perf_counter()
    p_embs = np.load(ROOT / "results" / "cache" / "bge_small_corpus_embs.npy")
    faiss_idx = faiss.IndexFlatIP(p_embs.shape[1])
    faiss_idx.add(p_embs)
    t_build_faiss = (time.perf_counter() - t0) * 1000.0
    _, pk_faiss = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    dense_model = SentenceTransformer(cfg["dense_model"], device="cpu")

    # --- Per-query retrieval with per-stage latency measurement on test_queries ---
    runs_raw: dict[str, dict[str, dict[str, float]]] = {k: {} for k in ("E1", "E2-dual", "E3", "E5_I1", "E5_I2", "I_raw")}
    lat_e1, lat_e2d, lat_e3, lat_i2 = [], [], [], []

    for q in all_eval_qs:
        qid = q["query_id"]
        qt = q["query"]
        is_main_test = q["split"] == "test" and q["query_type"] != "Q-partial-hw"

        t0 = time.perf_counter()
        res, sc = bm25_e1.retrieve([tok_default(qt, STOP_PRIMARY) or ["__empty__"]], k=top_k, show_progress=False)
        dt = (time.perf_counter() - t0) * 1000.0
        if is_main_test: lat_e1.append(dt)
        runs_raw["E1"][qid] = {pids[int(i)]: float(s) for i, s in zip(res[0], sc[0])}

        t0 = time.perf_counter()
        res, sc = bm25_e2d.retrieve([tok_identifier(qt, STOP_PRIMARY, dual=True) or ["__empty__"]], k=top_k, show_progress=False)
        dt = (time.perf_counter() - t0) * 1000.0
        if is_main_test: lat_e2d.append(dt)
        runs_raw["E2-dual"][qid] = {pids[int(i)]: float(s) for i, s in zip(res[0], sc[0])}

        t0 = time.perf_counter()
        qe = dense_model.encode([BGE_QUERY_PREFIX + qt], normalize_embeddings=True, show_progress_bar=False, convert_to_numpy=True).astype("float32")
        sc, idx = faiss_idx.search(qe, top_k)
        dt = (time.perf_counter() - t0) * 1000.0
        if is_main_test: lat_e3.append(dt)
        runs_raw["E3"][qid] = {pids[int(i)]: float(s) for i, s in zip(idx[0], sc[0])}

        runs_raw["E5_I1"][qid] = idx_i1.retrieve_one(qt, STOP_PRIMARY, top_k=top_k)
        runs_raw["I_raw"][qid] = idx_iraw.retrieve_one(qt, STOP_PRIMARY, top_k=top_k)

        t0 = time.perf_counter()
        runs_raw["E5_I2"][qid] = idx_i2.retrieve_one(qt, STOP_PRIMARY, top_k=top_k)
        dt = (time.perf_counter() - t0) * 1000.0
        if is_main_test: lat_i2.append(dt)

    # --- Build fused runs from frozen_config.json ---
    all_runs: dict[str, dict[str, dict[str, float]]] = {}
    lat_fusion = {}
    for cname, spec in cfg["configurations"].items():
        if cname in runs_raw:
            all_runs[cname] = runs_raw[cname]
            continue
        t_list = []
        fused = {}
        for qid in all_qids:
            chans = [runs_raw[inp][qid] for inp in spec["inputs"]]
            t0 = time.perf_counter()
            if spec["type"] == "rrf":
                fused[qid] = fuse_rrf_one(chans, k=spec["k"], top_k=top_k)
            elif spec["type"] == "zscore":
                fused[qid] = fuse_zscore_one(chans, weights=spec["weights"], top_k=top_k)
            t_list.append((time.perf_counter() - t0) * 1000.0)
        all_runs[cname] = fused
        lat_fusion[cname] = {"mean_ms": round(float(np.mean(t_list)), 4), "p95_ms": round(float(np.percentile(t_list, 95)), 4)}

    # Record latency & memory summary (Step 8)
    lat_mem["stages"] = {
        "E1_bm25": {"build_ms": round(t_build_e1, 1), "peak_mem_mb": round(pk_e1 / 1e6, 2),
                    "query_mean_ms": round(float(np.mean(lat_e1)), 2), "query_p95_ms": round(float(np.percentile(lat_e1, 95)), 2)},
        "E2-dual_bm25": {"build_ms": round(t_build_e2d, 1), "peak_mem_mb": round(pk_e2d / 1e6, 2),
                         "query_mean_ms": round(float(np.mean(lat_e2d)), 2), "query_p95_ms": round(float(np.percentile(lat_e2d, 95)), 2)},
        "E3_dense_faiss": {"build_faiss_ms": round(t_build_faiss, 1), "corpus_encode_s_week2": 509.0,
                           "faiss_peak_mem_mb": round(pk_faiss / 1e6, 2),
                           "query_mean_ms": round(float(np.mean(lat_e3)), 2), "query_p95_ms": round(float(np.percentile(lat_e3, 95)), 2)},
        "I2_identifier": {"build_ms": round(t_build_i2, 1), "peak_mem_mb": round(pk_i2 / 1e6, 2),
                          "query_mean_ms": round(float(np.mean(lat_i2)), 3), "query_p95_ms": round(float(np.percentile(lat_i2, 95)), 3)},
        "fusion": lat_fusion,
    }
    lat_mem["end_to_end_query_mean_ms"] = {
        "E2-dual": round(float(np.mean(lat_e2d)), 2),
        "E4": round(float(np.mean(lat_e1) + np.mean(lat_e3) + lat_fusion["E4"]["mean_ms"]), 2),
        "E6_E2-dual_I2_k20": round(float(np.mean(lat_e2d) + np.mean(lat_e3) + np.mean(lat_i2) + lat_fusion["E6_E2-dual_I2_k20"]["mean_ms"]), 2),
        "E7_E1_w0.4_0.3_0.3": round(float(np.mean(lat_e1) + np.mean(lat_e3) + np.mean(lat_i2) + lat_fusion["E7_E1_w0.4_0.3_0.3"]["mean_ms"]), 2),
    }
    (out_dir / "latency_memory.json").write_text(json.dumps(lat_mem, indent=2) + "\n", encoding="utf-8")

    # --- Evaluate all slices (Step 4 & Step 5 circularity slices) ---
    slices = {
        "Q-exact": [q["query_id"] for q in test_queries if q["query_type"] == "Q-exact"],
        "Q-partial": [q["query_id"] for q in test_queries if q["query_type"] == "Q-partial"],
        "Q-paraphrase": [q["query_id"] for q in test_queries if q["query_type"] == "Q-paraphrase"],
        "IDQ_pooled": [q["query_id"] for q in test_queries if q["query_type"] != "Q-control"],
        "Q-control": [q["query_id"] for q in test_queries if q["query_type"] == "Q-control"],
        "Q-partial-hw": [q["query_id"] for q in hw_queries],
    }

    metric_rows = []
    pq_ndcg: dict[str, dict[str, np.ndarray]] = {s: {} for s in slices}
    pq_rec: dict[str, dict[str, np.ndarray]] = {s: {} for s in slices}

    for sname, qids in slices.items():
        sq = Qrels({qid: qrels_all[qid] for qid in qids})
        for cname in cfg["configurations"].keys():
            sr = Run({qid: (all_runs[cname].get(qid) or {"__none__": 0.0}) for qid in qids}, name=cname)
            ev = evaluate(sq, sr, METRICS, return_mean=True)
            pq_ndcg[sname][cname] = np.array([sr.scores["ndcg@10"][qid] for qid in qids], dtype=float)
            pq_rec[sname][cname] = np.array([sr.scores["recall@10"][qid] for qid in qids], dtype=float)
            metric_rows.append({
                "slice": sname,
                "system": cname,
                "n": len(qids),
                "nDCG@10": round(float(ev["ndcg@10"]), 4),
                "MRR@10": round(float(ev["mrr@10"]), 4),
                "Recall@10": round(float(ev["recall@10"]), 4),
                "Precision@5": round(float(ev["precision@5"]), 4),
            })

    mdf = pd.DataFrame(metric_rows)
    mdf.to_csv(out_dir / "test_metrics.csv", index=False)

    # --- Step 6: Paired bootstrap CIs (10,000 resamples, seed=42) on nDCG@10 ---
    candidates = ["E6_E2-dual_I2_k20", "E6_E2-dual_I2_k60", "E6_E1_I2_k60", "E7_E1_w0.4_0.3_0.3", "E7_E2-dual_w0.5_0.3_0.2", "E8_E2-dual_Iraw_k60", "E9_E2-dual_I2_k60"]
    ci_rows = []
    for cand in candidates:
        for base in ("E4", "E2-dual", "E1"):
            for sname in ("IDQ_pooled", "Q-exact", "Q-partial", "Q-partial-hw", "Q-paraphrase", "Q-control"):
                ci = paired_bootstrap_ci(pq_ndcg[sname][cand], pq_ndcg[sname][base])
                ci_rows.append({"slice": sname, "comparison": f"{cand} vs {base}", **ci})
    cdf = pd.DataFrame(ci_rows)
    cdf.to_csv(out_dir / "bootstrap_cis.csv", index=False)

    # --- Step 7: Gate decision calculations ---
    e1_ctrl_r10 = float(pq_rec["Q-control"]["E1"].mean())
    gate = {
        "config_sha256": fc["config_sha256"],
        "primary_candidate": cfg["primary_candidate"],
        "e1_ctrl_r10": round(e1_ctrl_r10, 4),
        "candidates": {},
    }
    for cand in ("E6_E2-dual_I2_k20", "E6_E2-dual_I2_k60", "E6_E1_I2_k60", "E7_E1_w0.4_0.3_0.3"):
        c_ctrl_r10 = float(pq_rec["Q-control"][cand].mean())
        reg_pp = round((e1_ctrl_r10 - c_ctrl_r10) * 100.0, 2)
        ci_e4 = paired_bootstrap_ci(pq_ndcg["IDQ_pooled"][cand], pq_ndcg["IDQ_pooled"]["E4"])
        ci_e2d = paired_bootstrap_ci(pq_ndcg["IDQ_pooled"][cand], pq_ndcg["IDQ_pooled"]["E2-dual"])
        ci_e2d_part = paired_bootstrap_ci(pq_ndcg["Q-partial"][cand], pq_ndcg["Q-partial"]["E2-dual"])
        ci_e2d_hw = paired_bootstrap_ci(pq_ndcg["Q-partial-hw"][cand], pq_ndcg["Q-partial-hw"]["E2-dual"])
        gate["candidates"][cand] = {
            "ctrl_r10": round(c_ctrl_r10, 4),
            "ctrl_reg_pp": reg_pp,
            "rejected_by_5pp_rule": reg_pp > 5.0,
            "vs_E4_IDQ_ndcg10": ci_e4,
            "vs_E2dual_IDQ_ndcg10": ci_e2d,
            "vs_E2dual_Qpartial_ndcg10": ci_e2d_part,
            "vs_E2dual_Qpartial_hw_ndcg10": ci_e2d_hw,
            "clause_b_met": bool((not (reg_pp > 5.0)) and ci_e4["excludes_zero"] and ci_e4["diff"] > 0),
            "beats_E2dual_sig": bool(ci_e2d["excludes_zero"] and ci_e2d["diff"] > 0),
        }
    (out_dir / "gate_week3.json").write_text(json.dumps(gate, indent=2) + "\n", encoding="utf-8")

    # Print summary tables
    print("\n=== FROZEN TEST RESULTS (nDCG@10 / Recall@10) ===")
    piv = mdf.pivot(index="system", columns="slice", values="nDCG@10")[["Q-exact", "Q-partial", "Q-paraphrase", "IDQ_pooled", "Q-control", "Q-partial-hw"]]
    print("nDCG@10:")
    print(piv.to_string())
    piv_r = mdf.pivot(index="system", columns="slice", values="Recall@10")[["Q-exact", "Q-partial", "Q-paraphrase", "IDQ_pooled", "Q-control", "Q-partial-hw"]]
    print("\nRecall@10:")
    print(piv_r.to_string())
    print("\n=== GATE CLAUSE (b) & SUPPLEMENTARY vs E2-dual ===")
    print(json.dumps(gate, indent=2))
    print("\n=== LATENCY & MEMORY ===")
    print(json.dumps(lat_mem, indent=2))


if __name__ == "__main__":
    main()
