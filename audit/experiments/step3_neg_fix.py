"""Step 3 (Week 5): Dev-only false-positive filter tuning + new negative control v2 (n=30).

Logs all dev configs to results/week5/dev_configs_week5.csv, freezes the chosen filter,
creates benchmark/negative_control_v2.jsonl (30 new out-of-corpus identifiers), and evaluates
unfixed vs fixed I2/E6_k20 on both negative sets.
"""
from __future__ import annotations

import json
import re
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

BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
TEMPLATE_STOP = {
    "what", "does", "mean", "find", "how", "use", "where", "documented",
    "is", "to", "explain", "overview", "concepts", "behind", "are", "the",
}
STOP_PRIMARY = set(STOPWORDS_EN) | TEMPLATE_STOP

NEW_NEGATIVE_CONTROLS = [
    # 6 new fake HTTP status codes
    ("neg2_01", "status_code", "HTTP 488", "why does a server return HTTP 488 invalid checksum"),
    ("neg2_02", "status_code", "HTTP 527", "retrying requests after HTTP 527 backend drift"),
    ("neg2_03", "status_code", "HTTP 439", "handling 439 status quota freeze in api gateway"),
    ("neg2_04", "status_code", "HTTP 541", "configuring fallback when receiving HTTP 541"),
    ("neg2_05", "status_code", "HTTP 465", "what triggers 465 status handshake rejected"),
    ("neg2_06", "status_code", "HTTP 516", "logging HTTP 516 upstream mismatch errors"),
    # 8 new invented functions / methods
    ("neg2_07", "function", "fastapi.attach_beacon()", "registering telemetry with fastapi.attach_beacon()"),
    ("neg2_08", "function", "os.path.fold_symlinks()", "collapsing relative links via os.path.fold_symlinks()"),
    ("neg2_09", "function", "asyncio.barrier_flush()", "synchronizing coroutines using asyncio.barrier_flush()"),
    ("neg2_10", "function", "hashlib.sha3_omega()", "generating digests with hashlib.sha3_omega()"),
    ("neg2_11", "function", "socket.enable_zero_jitter()", "reducing packet variance via socket.enable_zero_jitter()"),
    ("neg2_12", "function", "ctypes.bind_trampoline()", "wrapping callbacks with ctypes.bind_trampoline()"),
    ("neg2_13", "function", "Path.is_ephemeral()", "detecting ramdisk paths using Path.is_ephemeral()"),
    ("neg2_14", "function", "itertools.braid_streams()", "interleaving generators with itertools.braid_streams()"),
    # 6 new invented URL paths
    ("neg2_15", "path", "/v8/horizon/probe/{shard}", "exposing health checks at /v8/horizon/probe/{shard}"),
    ("neg2_16", "path", "/admin/vault/rekey", "securing /admin/vault/rekey endpoint with bearer auth"),
    ("neg2_17", "path", "/api/v6/pulsar/{node_id}", "validating path params on /api/v6/pulsar/{node_id}"),
    ("neg2_18", "path", "/proc/sys/xenon", "inspecting kernel flags under /proc/sys/xenon"),
    ("neg2_19", "path", "/events/v5/solstice", "subscribing to sse stream at /events/v5/solstice"),
    ("neg2_20", "path", "/debug/graviton/trace", "collecting spans from /debug/graviton/trace"),
    # 6 new invented config / snake_case keys
    ("neg2_21", "snake_case", "MAX_COBALT_WORKERS", "tuning MAX_COBALT_WORKERS for async throughput"),
    ("neg2_22", "snake_case", "strict_beryllium_headers", "enabling strict_beryllium_headers on responses"),
    ("neg2_23", "snake_case", "keepalive_zephyr_ms", "setting keepalive_zephyr_ms for idle sockets"),
    ("neg2_24", "snake_case", "pydantic_obsidian_schema", "generating json schema with pydantic_obsidian_schema"),
    ("neg2_25", "snake_case", "tls_krypton_fallback", "configuring tls_krypton_fallback for older peers"),
    ("neg2_26", "snake_case", "cache_aurora_ttl", "overriding cache_aurora_ttl in reverse proxy"),
    # 4 new invented acronyms
    ("neg2_27", "acronym", "QZMQ", "bridging QZMQ messages into background tasks"),
    ("neg2_28", "acronym", "XVTP", "parsing XVTP frame headers in middleware"),
    ("neg2_29", "acronym", "BNK7", "validating BNK7 signatures during login"),
    ("neg2_30", "acronym", "KPLX", "enabling KPLX compression on json payloads"),
]


def fuse_rrf_one(per_chan: list[dict[str, float]], k: int, top_k: int = 100) -> dict[str, float]:
    acc: dict[str, float] = {}
    for d in per_chan:
        if not d:
            continue
        for rank, pid in enumerate(d.keys(), start=1):
            acc[pid] = acc.get(pid, 0.0) + 1.0 / (k + rank)
    return dict(sorted(acc.items(), key=lambda x: (-x[1], x[0]))[:top_k])


def main():
    fc = json.loads((ROOT / "results" / "frozen_week3" / "frozen_config.json").read_text(encoding="utf-8"))
    cfg = fc["config"]
    top_k = cfg["top_k"]
    aw = cfg["identifier_channel"]["I2"]["alias_weight"]
    max_sdf = cfg["identifier_channel"]["I2"]["max_single_df"]
    out_dir = ROOT / "results" / "week5"
    out_dir.mkdir(parents=True, exist_ok=True)

    passages = load_all_passages(ROOT)
    pids = [p["passage_id"] for p in passages]

    # Build E1, E2-dual, E3 once
    bm25_e1 = bm25s.BM25()
    bm25_e1.index([tok_default(p["text"], STOP_PRIMARY) or ["__empty__"] for p in passages], show_progress=False)
    bm25_e2d = bm25s.BM25()
    bm25_e2d.index([tok_identifier(p["text"], STOP_PRIMARY, dual=True) or ["__empty__"] for p in passages], show_progress=False)
    bge_embs = np.load(ROOT / "results" / "cache" / "bge_small_corpus_embs.npy")
    faiss_bge = faiss.IndexFlatIP(bge_embs.shape[1])
    faiss_bge.add(bge_embs)
    bge_model = SentenceTransformer(cfg["dense_model"], device="cpu")

    # 1) Tune max_single_low_df strictly on DEV (n=230)
    all_qs = [json.loads(ln) for ln in (ROOT / "benchmark" / "queries.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    dev_qs = [q for q in all_qs if q["split"] == "dev"]
    dev_qrels = {q["query_id"]: {q["relevant_passage_id"]: 1} for q in dev_qs}
    dev_slices = {
        "IDQ": [q["query_id"] for q in dev_qs if q["query_type"] != "Q-control"],
        "Q-partial": [q["query_id"] for q in dev_qs if q["query_type"] == "Q-partial"],
        "Q-paraphrase": [q["query_id"] for q in dev_qs if q["query_type"] == "Q-paraphrase"],
        "Q-control": [q["query_id"] for q in dev_qs if q["query_type"] == "Q-control"],
    }

    qtexts = [q["query"] for q in dev_qs]
    res2, sc2 = bm25_e2d.retrieve([tok_identifier(t, STOP_PRIMARY, dual=True) or ["__empty__"] for t in qtexts], k=top_k, show_progress=False)
    qembs = bge_model.encode([BGE_QUERY_PREFIX + t for t in qtexts], batch_size=64, normalize_embeddings=True,
                             show_progress_bar=False, convert_to_numpy=True).astype("float32")
    sc3, idx3 = faiss_bge.search(qembs, top_k)
    dev_e2d = {q["query_id"]: {pids[int(j)]: float(s) for j, s in zip(res2[i], sc2[i])} for i, q in enumerate(dev_qs)}
    dev_e3 = {q["query_id"]: {pids[int(j)]: float(s) for j, s in zip(idx3[i], sc3[i])} for i, q in enumerate(dev_qs)}

    dev_rows = []
    # Also check firing rate on dev Q-control (conceptual queries with 0 identifiers -> should ideally be 0%!)
    for cand_val in (None, 10, 5, 2, 0):
        idx = IdentifierIndex(passages, mode="I2", alias_weight=aw, max_single_df=max_sdf, max_single_low_df=cand_val)
        dev_i2 = {q["query_id"]: idx.retrieve_one(q["query"], STOP_PRIMARY, top_k=top_k) for q in dev_qs}
        dev_e6 = {q["query_id"]: fuse_rrf_one([dev_e2d[q["query_id"]], dev_e3[q["query_id"]], dev_i2[q["query_id"]]], k=20, top_k=top_k) for q in dev_qs}

        row = {"config_name": f"I2_max_single_low_df_{cand_val}", "max_single_low_df": str(cand_val)}
        for sname, qids in dev_slices.items():
            sq = Qrels({qid: dev_qrels[qid] for qid in qids})
            sr = Run({qid: (dev_e6[qid] or {"__none__": 0.0}) for qid in qids})
            ev = evaluate(sq, sr, ["ndcg@10", "recall@10"], return_mean=True)
            row[f"{sname}_ndcg10"] = round(float(ev["ndcg@10"]), 4)
            row[f"{sname}_r10"] = round(float(ev["recall@10"]), 4)
        ctrl_fired = sum(1 for qid in dev_slices["Q-control"] if len(dev_i2[qid]) > 0)
        row["dev_Qcontrol_i2_fire_rate"] = round(ctrl_fired / len(dev_slices["Q-control"]), 4)
        dev_rows.append(row)

    dev_df = pd.DataFrame(dev_rows)
    dev_df.to_csv(out_dir / "dev_configs_week5.csv", index=False)
    print("=== STEP 3 DEV TUNING (5 configs logged in results/week5/dev_configs_week5.csv) ===")
    print(dev_df.to_string(index=False))

    # Select best max_single_low_df on dev: lowest dev_Qcontrol_i2_fire_rate among configs with IDQ_ndcg10 >= baseline (0.7882) - 0.005
    base_idq = dev_df.iloc[0]["IDQ_ndcg10"]
    elig = dev_df[dev_df["IDQ_ndcg10"] >= base_idq - 0.005].sort_values(["dev_Qcontrol_i2_fire_rate", "IDQ_ndcg10"], ascending=[True, False])
    best_str = elig.iloc[0]["max_single_low_df"]
    best_val = None if best_str == "None" else int(best_str)
    print(f"\nSelected on dev: max_single_low_df = {best_val}")

    # 2) Write NEW negative_control_v2.jsonl (verified 0 corpus occurrences)
    corpus_lower = "\n".join(p["text"].lower() for p in passages)
    neg2_rows = []
    for qid, itype, inv_id, qtext in NEW_NEGATIVE_CONTROLS:
        needle = inv_id.rstrip("()").lower()
        assert needle not in corpus_lower, f"Invented identifier {inv_id} found in corpus!"
        neg2_rows.append({"query_id": qid, "id_type": itype, "invented_identifier": inv_id, "query": qtext})
    with (ROOT / "benchmark" / "negative_control_v2.jsonl").open("w", encoding="utf-8") as f:
        for r in neg2_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # 3) Evaluate unfixed (None) vs fixed (best_val) on BOTH negative sets
    neg1_rows = [json.loads(ln) for ln in (ROOT / "benchmark" / "negative_control.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    idx_unfixed = IdentifierIndex(passages, mode="I2", alias_weight=aw, max_single_df=max_sdf, max_single_low_df=None)
    idx_fixed = IdentifierIndex(passages, mode="I2", alias_weight=aw, max_single_df=max_sdf, max_single_low_df=best_val)

    neg_eval = {"selected_max_single_low_df": best_val, "results": []}
    for set_name, nqs in [("neg_v1_week4", neg1_rows), ("neg_v2_week5_new", neg2_rows)]:
        qts = [q["query"] for q in nqs]
        r1, s1 = bm25_e1.retrieve([tok_default(t, STOP_PRIMARY) or ["__empty__"] for t in qts], k=top_k, show_progress=False)
        r2, s2 = bm25_e2d.retrieve([tok_identifier(t, STOP_PRIMARY, dual=True) or ["__empty__"] for t in qts], k=top_k, show_progress=False)
        qe = bge_model.encode([BGE_QUERY_PREFIX + t for t in qts], batch_size=64, normalize_embeddings=True,
                              show_progress_bar=False, convert_to_numpy=True).astype("float32")
        s3, i3 = faiss_bge.search(qe, top_k)

        for label, id_idx in [("unfixed_w3", idx_unfixed), (f"fixed_lowdf_{best_val}", idx_fixed)]:
            fired = 0
            changed = 0
            for i, q in enumerate(nqs):
                e1_d = {pids[int(j)]: float(s) for j, s in zip(r1[i], s1[i])}
                e2d_d = {pids[int(j)]: float(s) for j, s in zip(r2[i], s2[i])}
                e3_d = {pids[int(j)]: float(s) for j, s in zip(i3[i], s3[i])}
                i2_d = id_idx.retrieve_one(q["query"], STOP_PRIMARY, top_k=top_k)
                pair_d = fuse_rrf_one([e2d_d, e3_d], k=20, top_k=top_k)
                e6_d = fuse_rrf_one([e2d_d, e3_d, i2_d], k=20, top_k=top_k)
                if len(i2_d) > 0:
                    fired += 1
                if next(iter(e6_d.keys()), None) != next(iter(pair_d.keys()), None):
                    changed += 1
            neg_eval["results"].append({
                "negative_set": set_name,
                "variant": label,
                "n": len(nqs),
                "i2_fired": fired,
                "i2_firing_rate": round(fired / len(nqs), 4),
                "top1_changed_vs_matched_pair": changed,
                "top1_change_rate": round(changed / len(nqs), 4),
            })

    (out_dir / "step3_neg_fix_results.json").write_text(json.dumps(neg_eval, indent=2) + "\n", encoding="utf-8")
    print("\n=== STEP 3 NEGATIVE CONTROL COMPARISON (Unfixed vs Fixed) ===")
    print(pd.DataFrame(neg_eval["results"]).to_string(index=False))


if __name__ == "__main__":
    main()
