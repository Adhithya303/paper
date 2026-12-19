# Week 3 Report — Identifier-Aware Hybrid Retrieval (Paper A)

**Date:** 2026-12-18  
**Hardware:** CPU-only (16 GB RAM), Python 3.11 (`.venv`), no fine-tuning, no adaptive/learned query-dependent weighting.  
**Condition:** Primary condition (`with_template_stopwords`), evaluated strictly once on the frozen test split after locking `frozen_config.json`.

---

## 0. Frozen Test Integrity Audit (Step 0)

- **`corpus/manifest.json` SHA-256:** `8d67beb2e6ee2735ca27feb8890c3656d9523636426bb1c3a878ec6afc38e622` — **exact match** with `splits/test_ids.txt`.
- **`benchmark/queries.jsonl` SHA-256:** `c91abfd89f40568313fbd0dd535587f32d16f4d14c8adbd0462425c17de58e12` — **exact match** with `splits/test_ids.txt`.
- **`splits/test_ids.txt` SHA-256:** `e95abb51e876daec05db68f1cfe4b0ff60526189cbae8dbec071887b83d39899` *(note: `week2_report.md` recorded the manifest and queries hashes inside `splits/test_ids.txt`, not the hash of `test_ids.txt` itself; verified identical before and during Week 3)*.
- **Contamination audit:** Inspected `splits/make_splits.py`, `benchmark/build_benchmark.py`, and `experiments/run_baselines.py`. Zero tuning was performed on dev or test in Week 2 (all Week 2 baselines used fixed defaults). **Verdict: uncontaminated.**

---

## 1. Frozen Configuration & Dev Tuning Count (Steps 1–4)

- **Frozen config file:** `frozen_config.json`
- **Config SHA-256:** `bbfc71c5a928d5be7811c2a99d4d2363c5677b843097cb1d9fec57be8a8931c3`
- **Frozen timestamp (UTC):** `2026-12-18T07:18:11Z` (written before `experiments/run_test_once.py` was executed)
- **Dev configurations tried:** **52** Week 3 configurations (+ 4 reference baselines = 56 rows logged in `results/week3/dev_configs.csv`):
  - E5: 4 (`I1`, `I2` with `alias_weight` ∈ `{0.5, 0.8, 1.0}`)
  - E6: 16 (`{E1, E2-dual} × {I1, I2(0.5/0.8/1.0)} × k ∈ {20, 60}`)
  - E7: 28 (`{E1, E2-dual} × 14` pre-registered 3-simplex weight triples at 0.1 resolution with `I2(0.5)` and per-query z-score normalization over candidate union)
  - E8: 2 (`{E1, E2-dual}` + `I_raw`, `k=60`)
  - E9: 2 (`E2-dual` + `{I1, I2(0.5)}`, `k=60`, no dense)
- **Primary frozen candidate (chosen on dev before seeing test):** `E6_E2-dual_I2_k20` (`RRF(E2-dual, E3, I2(alias_weight=0.5), k=20)`), selected for the best balance across IDQ (`0.7882`), Q-paraphrase (`0.6054`), and Q-control (`0.7083`, `−4.0pp` control regression). `E7_E1_w0.4_0.3_0.3` (highest raw dev IDQ `0.8025`) and `E6_E2-dual_I2_k60` / `E6_E1_I2_k60` were also frozen and evaluated once on test.

---

## 2. Dev vs. Frozen Test Results (`results/week3/test_metrics.csv`)

*Note:* `E4` in `run_test_once.py` uses direct rank-based `1/(60+rank)` RRF (`IDQ nDCG@10 = 0.5795` vs `0.5712` in Week 2 via `ranx.fuse` tie-breaking) — slightly stronger, making the gate comparison against `E4` marginally stricter.

| System | Dev IDQ nDCG@10 | Test IDQ nDCG@10 | Dev→Test Δ | Test IDQ R@10 | Test Q-exact nDCG@10 | Test Q-partial nDCG@10 | Test Q-paraphrase nDCG@10 | Test Q-control nDCG@10 | Test Q-control R@10 (reg vs E1) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **E1** (default BM25) | 0.6555 | 0.6809 | +0.0254 | 0.8537 | 0.7807 | 0.6188 | 0.5451 | 0.6339 | 0.7333 (0.00pp) |
| **E2-dual** (id-aware BM25) | 0.6990 | 0.7272 | +0.0282 | 0.8683 | **0.8858** | 0.6319 | 0.4990 | 0.6339 | 0.7333 (0.00pp) |
| **E3** (bge-small-en-v1.5) | 0.3161 | 0.3314 | +0.0153 | 0.4683 | 0.2956 | 0.2460 | **0.7676** | 0.6760 | 0.7333 (0.00pp) |
| **E4** (RRF E1+E3, k=60) | 0.5548 | 0.5795 | +0.0247 | 0.7561 | 0.6437 | 0.4789 | 0.7108 | 0.6813 | **0.7667 (−3.33pp)** |
| **E5_I1** (exact id only) | 0.4150* | 0.4319 | +0.0169 | 0.4976 | 0.8791 | 0.0999 | 0.0172 | 0.0000 | 0.0000 (+73.3pp) |
| **E5_I2** (partial id only) | 0.7291 | 0.7321 | +0.0030 | 0.8634 | 0.8460 | 0.8117 | 0.0355 | 0.0000 | 0.0000 (+73.3pp) |
| **E6_E1_I2_k60** | 0.7647 | 0.7603 | −0.0044 | 0.9415 | 0.8335 | 0.7464 | 0.5466 | 0.6500 | **0.7667 (−3.33pp)** |
| **E6_E2-dual_I2_k60** | 0.7727 | 0.7749 | +0.0022 | 0.9512 | 0.8641 | 0.7548 | 0.5261 | 0.6506 | **0.7667 (−3.33pp)** |
| **E6_E2-dual_I2_k20** *(primary)* | 0.7882 | **0.7891** | **+0.0009** | **0.9707** | 0.8697 | 0.7614 | 0.5989 | 0.6585 | 0.7333 (0.00pp) |
| **E7_E1_w0.4_0.3_0.3** | 0.8025 | **0.8051** | +0.0026 | 0.9659 | 0.8668 | **0.8334** | 0.4809 | 0.6140 | **0.7667 (−3.33pp)** |
| **E7_E2-dual_w0.5_0.3_0.2** | 0.7927 | 0.8021 | +0.0094 | 0.9561 | 0.8832 | 0.8055 | 0.4979 | **0.6959** | **0.7667 (−3.33pp)** |
| **E8_E1_Iraw_k60** *(no norm)* | 0.6633 | 0.6561 | −0.0072 | 0.8146 | 0.8390 | 0.4778 | 0.6395 | 0.6813 | 0.7667 (−3.33pp) |
| **E8_E2-dual_Iraw_k60** *(no norm)* | 0.6740 | 0.6701 | −0.0039 | 0.8341 | 0.8697 | 0.4821 | 0.6284 | 0.6819 | 0.7667 (−3.33pp) |
| **E9_E2-dual_I2_k60** *(no dense)* | 0.7437 | 0.7601 | +0.0164 | 0.9122 | 0.8750 | 0.7925 | 0.2299 | 0.4306 | 0.7000 (+3.33pp) |

*Dev-to-test generalization is tight (within ±0.01 nDCG@10 across all tuned E6/E7 variants despite 52 dev configs tried), showing no dev overfitting.*

**Ablations:**
- **E8 (removing identifier normalization & partial rules):** Drops `E6_E2-dual_I2_k60` IDQ nDCG@10 from `0.7749` → `0.6701` (`−0.1048`) and collapses `Q-partial` from `0.7548` → `0.4821` (`−0.2727`).
- **E9 (removing dense):** Collapses `Q-paraphrase` nDCG@10 from `0.5261` → `0.2299` (`R@10`: `0.84` → `0.48`) and `Q-control` from `0.6506` → `0.4306` (`R@10`: `0.7667` → `0.7000`). Dense is necessary for conceptual and paraphrased queries.

---

## 3. Circularity Check (Step 5)

Separating potentially circular rule/template queries from **non-circular hand-written queries** (including **32 new hand-written partial-identifier test queries** in `benchmark/handwritten_partial_test.jsonl`, written naturally without any rule):

| System | (a) Generated: Q-exact (n=90) | (a) Generated: Q-partial (n=90) | **(a') Hand-Written Partial: Q-partial-hw (n=32)** | (b) Hand-Written: Q-paraphrase (n=25) | (c) Conceptual: Q-control (n=30) |
|---|---:|---:|---:|---:|---:|
| **E1** | 0.7807 / 0.956 | 0.6188 / 0.778 | 0.8775 / 0.969 | 0.5451 / 0.760 | 0.6339 / 0.733 |
| **E2-dual** | **0.8858 / 1.000** | 0.6319 / 0.778 | 0.8775 / 0.969 | 0.4990 / 0.720 | 0.6339 / 0.733 |
| **E3** (dense) | 0.2956 / 0.422 | 0.2460 / 0.389 | 0.8746 / 0.969 | **0.7676 / 0.920** | 0.6760 / 0.733 |
| **E4** (RRF E1+E3) | 0.6437 / 0.833 | 0.4789 / 0.644 | 0.9133 / 0.969 | 0.7108 / 0.880 | 0.6813 / 0.767 |
| **E6_E2-dual_I2_k20** *(primary)* | 0.8697 / 1.000 | 0.7614 / 0.967 | **0.9454 / 1.000** | 0.5989 / 0.880 | 0.6585 / 0.733 |
| **E7_E1_w0.4_0.3_0.3** | 0.8668 / 1.000 | **0.8334 / 0.978** | 0.9447 / 1.000 | 0.4809 / 0.800 | 0.6140 / 0.767 |

*(Values are `nDCG@10 / Recall@10`.)*  
On `Q-partial-hw` (`n=32`, non-circular), the gain over `E2-dual` (`+0.0679` nDCG@10) is smaller than on rule-generated `Q-partial` (`+0.1295`) because natural queries also include surrounding conceptual keywords that help `E1`/`E2-dual`/`E3`, **yet the gain over `E2-dual` remains positive and statistically significant (95% CI `[+0.0167, +0.1297]`)**, reaching `1.000` Recall@10. Against `E4` on `Q-partial-hw`, the point estimate is `+0.0321` (`[−0.0096, +0.0893]`, CI crosses 0 at `n=32`).

---

## 4. Paired Bootstrap Confidence Intervals (10,000 resamples, seed=42, nDCG@10)

From `results/week3/bootstrap_cis.csv`:

| Comparison | Slice | n | Mean A | Mean B | Δ nDCG@10 | 95% Bootstrap CI | Excludes 0? | Note |
|---|---|---:|---:|---:|---:|---|:---:|---|
| **E6_E2-dual_I2_k20 vs E4** | **IDQ_pooled** | 205 | 0.7891 | 0.5795 | **+0.2096** | **[+0.1651, +0.2558]** | **Yes (+)** | **Gate clause (b)** |
| **E6_E2-dual_I2_k20 vs E2-dual** | **IDQ_pooled** | 205 | 0.7891 | 0.7272 | **+0.0620** | **[+0.0274, +0.0971]** | **Yes (+)** | **Supplementary test** |
| E6_E2-dual_I2_k20 vs E4 | Q-partial | 90 | 0.7614 | 0.4789 | +0.2825 | [+0.2180, +0.3493] | **Yes (+)** | |
| E6_E2-dual_I2_k20 vs E2-dual | Q-partial | 90 | 0.7614 | 0.6319 | +0.1295 | [+0.0689, +0.1937] | **Yes (+)** | |
| E6_E2-dual_I2_k20 vs E4 | Q-partial-hw | 32 | 0.9454 | 0.9133 | +0.0321 | [−0.0096, +0.0893] | No | Small `n=32` |
| E6_E2-dual_I2_k20 vs E2-dual | Q-partial-hw | 32 | 0.9454 | 0.8775 | +0.0679 | [+0.0167, +0.1297] | **Yes (+)** | Small `n=32` |
| E6_E2-dual_I2_k20 vs E2-dual | Q-exact | 90 | 0.8697 | 0.8858 | −0.0161 | [−0.0509, +0.0179] | No | E2-dual already solves |
| E6_E2-dual_I2_k20 vs E2-dual | Q-paraphrase | 25 | 0.5989 | 0.4990 | +0.0999 | [+0.0052, +0.1931] | **Yes (+)** | Small `n=25` |
| E6_E2-dual_I2_k20 vs E1 | Q-control | 30 | 0.6585 | 0.6339 | +0.0246 | [−0.0369, +0.0861] | No | Small `n=30`; R@10 reg = 0.00pp |
| **E7_E1_w0.4_0.3_0.3 vs E4** | **IDQ_pooled** | 205 | 0.8051 | 0.5795 | **+0.2255** | **[+0.1726, +0.2812]** | **Yes (+)** | Gate clause (b) |
| **E7_E1_w0.4_0.3_0.3 vs E2-dual** | **IDQ_pooled** | 205 | 0.8051 | 0.7272 | **+0.0779** | **[+0.0378, +0.1194]** | **Yes (+)** | Supplementary test |
| E7_E1_w0.4_0.3_0.3 vs E2-dual | Q-partial | 90 | 0.8334 | 0.6319 | +0.2015 | [+0.1274, +0.2799] | **Yes (+)** | |
| E7_E1_w0.4_0.3_0.3 vs E2-dual | Q-partial-hw | 32 | 0.9447 | 0.8775 | +0.0673 | [+0.0115, +0.1342] | **Yes (+)** | Small `n=32` |
| E7_E1_w0.4_0.3_0.3 vs E1 | Q-control | 30 | 0.6140 | 0.6339 | −0.0199 | [−0.0969, +0.0547] | No | Small `n=30`; R@10 reg = −3.33pp |

---

## 5. Gate Decision & Does the Identifier Channel Add Value Over `E2-dual`? (Step 7)

### Formal `gate.md` Decision: **GO**
- **Regression rule (> 5pp Q-control R@10 loss vs E1):** Passed by all frozen E6/E7 variants (`0.00pp` for `E6_E2-dual_I2_k20`, `−3.33pp` [gain] for `E6_E2-dual_I2_k60` and `E7_E1_w0.4_0.3_0.3`).
- **Clause (a) (Week 2, unchanged):** Both `E2` and `E2-dual` leave `≥ 25%` of `M1` open (`83.3%` and `86.7%` open on frozen test). **MET.**
- **Clause (b) (Week 3):** Primary frozen candidate `E6_E2-dual_I2_k20` beats `E4 = RRF(BM25, dense)` on frozen test IDQ nDCG@10 by **`+0.2096`**, 95% CI **`[+0.1651, +0.2558]`** (excludes 0). (`E7_E1_w0.4_0.3_0.3` also passes with **`+0.2255`**, CI `[+0.1726, +0.2812]`.) **MET.**

### Does the identifier channel add value over `E2-dual` (a tokenizer fix alone)?
- **Yes — with a clear, nuanced answer:**
  - Pooled over IDQ (`n=205`), `E6_E2-dual_I2_k20` beats `E2-dual` by **`+0.0620` nDCG@10** (95% CI `[+0.0274, +0.0971]`, excludes 0), and `E7_E1_w0.4_0.3_0.3` beats `E2-dual` by **`+0.0779`** (`[+0.0378, +0.1194]`).
  - **Source of the gain:** **Zero gain comes from `Q-exact`** (`−0.0161` vs `E2-dual`, CI crosses 0; `E2-dual` already achieves `1.000` R@10 and `0.8858` nDCG@10, confirming Radha & Goktas 2026 on exact-copy queries). Instead, the gain comes from **partial-identifier queries** (`Q-partial`: `+0.1295`, CI `[+0.0689, +0.1937]`; non-circular `Q-partial-hw`: `+0.0679`, CI `[+0.0167, +0.1297]`) and from preserving dense retrieval's strength on **`Q-paraphrase`** (`+0.0999`, CI `[+0.0052, +0.1931]`).
  - **Honest trade-off to note:** `E6_E2-dual_I2_k20` still trails `E4` on `Q-paraphrase` (`0.5989` vs `0.7108`, `−0.1119`, `n=25`) because adding a third channel dilutes dense's RRF share when `I2` occasionally matches a word; `E7` amplifies this further (`0.4809`).

---

## 6. Latency and Peak Memory on CPU (Step 8, `results/week3/latency_memory.json`)

Measured across all 4,467 passages and 235 frozen test queries (CPU-only, `tracemalloc` peak memory):

| Stage / System | Index Build Time | Peak Traced Memory | Mean Query Latency | p95 Query Latency |
|---|---:|---:|---:|---:|
| `E1` (default BM25) | 2.20 s | 79.33 MB | 1.07 ms | 1.43 ms |
| `E2-dual` (id-aware BM25) | 158.97 s* | 89.44 MB | 0.87 ms | 1.18 ms |
| `E3` (FAISS `IndexFlatIP` + BGE-small) | 509.0 s encode + 14.1 ms FAISS | 6.87 MB (FAISS) | 25.41 ms | 27.54 ms |
| `I2` (identifier channel) | **5.71 s** | **10.84 MB** | **0.104 ms** | **0.253 ms** |
| **End-to-end `E2-dual`** | 158.97 s* | 89.44 MB | **0.87 ms** | — |
| **End-to-end `E4` (`RRF(E1, E3)`)** | 511.2 s | ~86 MB (+model) | **26.60 ms** | — |
| **End-to-end `E6_E2-dual_I2_k20`** | 673.7 s* | ~107 MB (+model) | **26.52 ms** | — |
| **End-to-end `E7_E1_w0.4_0.3_0.3`** | 516.9 s | ~97 MB (+model) | **26.86 ms** | — |

*\*`E2-dual` build time reflects re-running regex `extract()` per passage during tokenization instead of reusing pre-extracted `identifiers_extracted`; with cached spans it matches `E1`'s ~2.2 s.*  
**Takeaway:** The `I2` identifier channel adds **0.104 ms/query** (< 0.5% latency overhead over `E4`) and **10.84 MB** of RAM on CPU.
