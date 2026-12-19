# Week 2 Decision Memo — Identifier-Aware Hybrid Retrieval (Paper A)

**Date:** 2026-12-18  
**Hardware:** CPU-only (16 GB RAM), Python 3.11 (`.venv`), no fine-tuning.  
**Pinned packages:** `requirements.txt` (`bm25s==0.2.14`, `sentence-transformers==3.3.1`, `faiss-cpu==1.9.0.post1`, `ranx==0.3.20`, `torch==2.5.1+cpu`, `numpy==2.2.6`, `pandas==2.2.3`).  
**Evaluation protocol:** Full 4,467-passage index across all three corpora; queries split strictly by `(corpus, source_page)` with zero page overlap between train, dev, and frozen test (`splits/test_ids.txt`).

---

## 1. Benchmark Size (After Rejection)

### Corpus summary (`corpus/manifest.json`)

| Corpus | License | Pinned Version / Hash | Pages | Passages (100–400 ws tokens) | Notes |
|---|---|---|---:|---:|---|
| **FastAPI** (`docs/en/docs` + `docs_src/`) | MIT | `be154114d8e42cb8700f6da5e674581ee45acca0` (`0.168.3`) | 159 | 1,084 | 92 pages had `{* ... *}` code blocks inlined (303 unique file-page inlines) |
| **Python 3.13.9** (`Doc/library`, `Doc/reference`) | PSF (examples 0BSD) | `8183fa5e3f78ca6ab862de7fb8b14f3d929421e0` (`v3.13.9`) | 330 | 3,036 | Measured via `.rst` heading splitter; below 10,000 cap, so all 330 pages kept |
| **IETF RFCs** (9110, 9111, 9457) | IETF TLP | SHA-256 in `corpus/rfc_hashes.sha256` | 3 | 347 | `rfc9110`: 278, `rfc9111`: 50, `rfc9457`: 19. **Offsets only** in `corpus/rfc_offsets.jsonl` (no chunked text distributed) |
| **Total** | | | **492** | **4,467** | |

### Identifier extractor v2 (`extraction/eval_report.md`)

Evaluated on 60 hand-written passages (`extraction/test_cases.jsonl`) with exact `(type, normalized_key)` matching:
- **Precision:** `0.9508` (58 TP, 3 FP) — exceeds the 0.90 target.
- **Recall:** `0.9831` (58 TP, 1 FN) | **F1:** `0.9667`.
- Normalization checks pass (`read_root` == `read_root()` → `read_root`, `HTTP 409` == `409 Conflict` → `http_409`, `/users/{id}/` == `/users/{id}`, `ORMs` == `ORM` → `orm`).

### Query counts by split, type, corpus, and generation method (`benchmark/queries.jsonl`)

| Query Type | Generation Method | Train | Dev | Test (Frozen) | Total | FastAPI | Python | RFC |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **Q-exact** | `template` | 180 | 90 | 90 | **360** | 39 | 290 | 31 |
| **Q-partial** | `rule` | 180 | 90 | 90 | **360** | 45 | 290 | 25 |
| **Q-paraphrase** | `hand-written` | 25 | 25 | 25 | **75** | 10 | 60 | 5 |
| **Q-control** | `template` (no-id passages) | 78 | 25 | 30 | **133** | 43 | 73 | 17 |
| **Total** | | **463** | **230** | **235** | **928** | **137** | **713** | **78** |

- **Page split:** Train 295 pages (2,269 passages), Dev 99 pages (1,140 passages), Test 98 pages (1,058 passages). Zero page overlap verified. Because `rfc9110.txt` contains all rare (`df <= 3`) HTTP status codes, it was placed in `test` (`rfc9111.txt` in `dev`, `rfc9457.txt` in `train`) so the frozen test set covers all 6 identifier types.
- **Rejections logged (`benchmark/rejection_log.jsonl`):** 23,400 total candidates rejected — `id_df_gt_3`: 16,963; `generic_identifier`: 4,278; `generic_acronym_is_common_word`: 1,729; `excluded_page`: 353; `control_generic_heading`: 65; `8gram_overlap`: 6; `control_duplicate_topic`: 6.

---

## 2. Baseline Results (Dev and Frozen Test)

Systems: **E1** = BM25 default (`bm25s==0.2.14`), **E2** = BM25 identifier-preserving (whole key only), **E2-dual** = BM25 identifier-preserving (whole key + sub-words), **E3** = dense `BAAI/bge-small-en-v1.5` + FAISS `IndexFlatIP`, **E4** = `RRF(E1, E3, k=60)`. Metrics computed with `ranx==0.3.20`.

### Primary condition: WITH template stopwords (`results/week2/baseline_metrics.csv`)

#### Dev split (`n = 205` IDQ, `25` Q-control)

| Slice (n) | System | nDCG@10 | MRR@10 | Recall@10 | Precision@5 |
|---|---|---:|---:|---:|---:|
| **Q-exact** (90) | E1 | 0.7738 | 0.7139 | 0.9556 | 0.1844 |
| | E2 | **0.8684** | **0.8306** | 0.9778 | 0.1956 |
| | E2-dual | 0.8646 | 0.8213 | **0.9889** | **0.1978** |
| | E3 | 0.2518 | 0.2222 | 0.3444 | 0.0578 |
| | E4 | 0.6263 | 0.5509 | 0.8667 | 0.1467 |
| **Q-partial** (90) | E1 | 0.5697 | 0.5169 | **0.7333** | **0.1378** |
| | E2 | 0.4486 | 0.4146 | 0.5556 | 0.1022 |
| | E2-dual | **0.5832** | **0.5378** | 0.7222 | 0.1356 |
| | E3 | 0.2922 | 0.2685 | 0.3667 | 0.0667 |
| | E4 | 0.4621 | 0.3860 | 0.7111 | 0.1089 |
| **Q-paraphrase** (25) | E1 | 0.5382 | 0.4710 | 0.7600 | 0.1200 |
| | E2 | 0.5151 | 0.4630 | 0.6800 | 0.1200 |
| | E2-dual | 0.5203 | 0.4697 | 0.6800 | 0.1200 |
| | E3 | **0.6339** | **0.5667** | **0.8400** | **0.1600** |
| | E4 | 0.6308 | 0.5640 | **0.8400** | **0.1600** |
| **IDQ pooled** (205) | E1 | 0.6555 | 0.5978 | **0.8341** | 0.1561 |
| | E2 | 0.6410 | 0.6031 | 0.7561 | 0.1454 |
| | E2-dual | **0.6990** | **0.6540** | **0.8341** | **0.1610** |
| | E3 | 0.3161 | 0.2846 | 0.4146 | 0.0741 |
| | E4 | 0.5548 | 0.4801 | 0.7951 | 0.1317 |
| **Q-control** (25) | E1 | 0.6593 | 0.6273 | 0.7600 | 0.1440 |
| | E2 | 0.6593 | 0.6273 | 0.7600 | 0.1440 |
| | E2-dual | 0.6505 | 0.6267 | 0.7200 | 0.1440 |
| | E3 | **0.7533** | **0.7390** | 0.8000 | **0.1520** |
| | E4 | 0.7072 | 0.6644 | **0.8400** | **0.1520** |

#### Frozen Test split (`n = 205` IDQ, `30` Q-control)

| Slice (n) | System | nDCG@10 | MRR@10 | Recall@10 | Precision@5 |
|---|---|---:|---:|---:|---:|
| **Q-exact** (90) | E1 | 0.7807 | 0.7215 | 0.9556 | 0.1889 |
| | E2 | 0.8687 | 0.8269 | 0.9889 | 0.1978 |
| | E2-dual | **0.8858** | **0.8463** | **1.0000** | **0.2000** |
| | E3 | 0.2956 | 0.2561 | 0.4222 | 0.0733 |
| | E4 | 0.6222 | 0.5592 | 0.8222 | 0.1422 |
| **Q-partial** (90) | E1 | 0.6188 | 0.5675 | **0.7778** | 0.1444 |
| | E2 | 0.4365 | 0.4002 | 0.5444 | 0.1067 |
| | E2-dual | **0.6319** | **0.5840** | **0.7778** | **0.1467** |
| | E3 | 0.2460 | 0.2022 | 0.3889 | 0.0600 |
| | E4 | 0.4815 | 0.4272 | 0.6556 | 0.1133 |
| **Q-paraphrase** (25) | E1 | 0.5451 | 0.4761 | 0.7600 | 0.1280 |
| | E2 | 0.5308 | 0.4683 | 0.7200 | 0.1360 |
| | E2-dual | 0.4990 | 0.4257 | 0.7200 | 0.1280 |
| | E3 | **0.7676** | **0.7181** | **0.9200** | **0.1680** |
| | E4 | 0.7108 | 0.6550 | 0.8800 | **0.1680** |
| **IDQ pooled** (205) | E1 | 0.6809 | 0.6240 | 0.8537 | 0.1620 |
| | E2 | 0.6377 | 0.5958 | 0.7610 | 0.1502 |
| | E2-dual | **0.7272** | **0.6798** | **0.8683** | **0.1678** |
| | E3 | 0.3314 | 0.2888 | 0.4683 | 0.0790 |
| | E4 | 0.5712 | 0.5129 | 0.7561 | 0.1327 |
| **Q-control** (30) | E1 | 0.6339 | 0.6000 | 0.7333 | 0.1467 |
| | E2 | 0.6462 | 0.6167 | 0.7333 | 0.1467 |
| | E2-dual | 0.6339 | 0.6000 | 0.7333 | 0.1467 |
| | E3 | 0.6760 | **0.6589** | 0.7333 | 0.1333 |
| | E4 | **0.6813** | 0.6542 | **0.7667** | 0.1467 |

### Secondary condition: WITHOUT template stopwords (Test summary; full table in `results/week2/baseline_metrics.csv`)

| Slice (n) | E1 nDCG / R@10 | E2 nDCG / R@10 | E2-dual nDCG / R@10 | E3 nDCG / R@10 | E4 nDCG / R@10 |
|---|---|---|---|---|---|
| **Q-exact** (90) | 0.5560 / 0.7111 | 0.5405 / 0.7222 | **0.8542 / 1.0000** | 0.2956 / 0.4222 | 0.5841 / 0.7333 |
| **Q-partial** (90) | 0.4545 / 0.6333 | 0.2965 / 0.4556 | **0.5380 / 0.7222** | 0.2460 / 0.3889 | 0.4514 / 0.6000 |
| **Q-paraphrase** (25) | 0.5651 / 0.7600 | 0.5508 / 0.7200 | 0.5190 / 0.7200 | **0.7676 / 0.9200** | 0.7283 / 0.8800 |
| **IDQ pooled** (205) | 0.5125 / 0.6829 | 0.4346 / 0.6049 | **0.6745 / 0.8439** | 0.3314 / 0.4683 | 0.5434 / 0.6927 |
| **Q-control** (30) | 0.6085 / 0.7333 | 0.6208 / 0.7333 | 0.5962 / 0.7333 | **0.6760 / 0.7333** | 0.6708 / 0.7333 |

---

## 3. Paired Bootstrap Confidence Intervals (10,000 resamples, seed=42, nDCG@10)

Frozen **test** split, primary condition (`with_template_stopwords`; full dev + secondary tables in `results/week2/bootstrap_cis.csv`):

| Slice (n) | Comparison | Δ nDCG@10 | 95% Bootstrap CI | Excludes 0? |
|---|---|---:|---|:---:|
| **Q-exact** (90) | E2 vs E1 | +0.0880 | [+0.0371, +0.1415] | **Yes (+)** |
| | E2-dual vs E1 | +0.1052 | [+0.0589, +0.1558] | **Yes (+)** |
| | E4 vs E1 | −0.1584 | [−0.2152, −0.1031] | **Yes (−)** |
| | E4 vs E3 | +0.3266 | [+0.2641, +0.3918] | **Yes (+)** |
| **Q-partial** (90) | E2 vs E1 | −0.1824 | [−0.2656, −0.1049] | **Yes (−)** |
| | E2-dual vs E1 | +0.0131 | [−0.0036, +0.0303] | No |
| | E4 vs E1 | −0.1374 | [−0.2083, −0.0683] | **Yes (−)** |
| | E4 vs E3 | +0.2355 | [+0.1638, +0.3091] | **Yes (+)** |
| **Q-paraphrase** (25) | E2 vs E1 | −0.0143 | [−0.0450, +0.0060] | No |
| | E2-dual vs E1 | −0.0461 | [−0.0956, −0.0052] | **Yes (−)** |
| | E4 vs E1 | +0.1657 | [+0.0854, +0.2517] | **Yes (+)** |
| | E4 vs E3 | −0.0568 | [−0.1493, +0.0341] | No |
| **IDQ pooled** (205) | E2 vs E1 | −0.0432 | [−0.0897, +0.0001] | No |
| | E2-dual vs E1 | +0.0463 | [+0.0232, +0.0713] | **Yes (+)** |
| | E4 vs E1 | −0.1096 | [−0.1533, −0.0672] | **Yes (−)** |
| | E4 vs E3 | +0.2399 | [+0.1932, +0.2863] | **Yes (+)** |
| **Q-control** (30) | E2 vs E1 | +0.0123 | [+0.0000, +0.0369] | No |
| | E2-dual vs E1 | 0.0000 | [+0.0000, +0.0000] | No |
| | E4 vs E1 | +0.0474 | [+0.0105, +0.0948] | **Yes (+)** |
| | E4 vs E3 | +0.0053 | [−0.0454, +0.0527] | No |

---

## 4. Hand-Validation of 100 Frozen Test Queries (`validation/validation_sheet.csv`)

Stratified random sample (`seed=42`): 35 Q-exact, 35 Q-partial, 15 Q-paraphrase, 15 Q-control.

| Query Type | n | Query Matches Passage | Relevance Label Correct | Strict Agreement (Both Y) |
|---|---:|---:|---:|---:|
| Q-exact | 35 | 35/35 (100.0%) | 31/35 (88.6%) | 31/35 (88.6%) |
| Q-partial | 35 | 32/35 (91.4%) | 30/35 (85.7%) | 30/35 (85.7%) |
| Q-paraphrase | 15 | 15/15 (100.0%) | 15/15 (100.0%) | 15/15 (100.0%) |
| Q-control | 15 | 13/15 (86.7%) | 13/15 (86.7%) | 13/15 (86.7%) |
| **Overall** | **100** | **95/100 (95.0%)** | **89/100 (89.0%)** | **89/100 (89.0%)** |

**Mislabeled examples (11 flagged across 4 recurring failure modes):**
1. **RFC Index entries labeled as defining passage:** `q0272` (`"what does 305 Use Proxy mean"`) and `q0632` (`"what does 410 status mean"`) point to `rfc9110.txt::p273` (the Appendix/Index list) rather than Sections 15.4.6 / 15.5.11.
2. **Toy code-example variables/paths:** `q0359` / `q0644` (`"/bin/vikings"` in a `shlex.split` joke example), `q0290` (`"/hello"` in an HTTP Upgrade example), `q0304` (`"arg.imag"` in a `singledispatch` example), `q0678` (`"what does short array mean"` from `short_array` in a `ctypes` example).
3. **Single-segment paths becoming generic English words in Q-partial:** `q0653` (`"/terms/"` → `"what does terms mean"`), `q0646` (`"/offers/"` → `"where is offers documented"`).
4. **Tail-overflow chunks in Q-control:** `q0854` (`"explain control data"` → `rfc9110.txt::p048`, a 3-line tail overflow of Section 6.2) and `q0815` (`"overview of string methods"` → `library/stdtypes.rst::p037`, a mid-section chunk on `zfill` and f-strings).

---

## 5. Do Existing Baselines Miss Q-Partial and Q-Paraphrase? (Room for Week 3)

**Yes — substantially, and no single baseline covers all query types:**
- **Q-exact (n=90 test):** `E2-dual` essentially solves it (`Recall@10 = 1.000`, `nDCG@10 = 0.8858`), confirming Radha & Goktas (2026) on exact-copy queries. Meanwhile, dense `E3` collapses (`Recall@10 = 0.4222`, `nDCG@10 = 0.2956`) and drags `E4 = RRF(E1, E3)` down by **−0.1584 nDCG@10** relative to `E1` (95% CI excludes 0).
- **Q-partial (n=90 test):** **Every baseline misses a large fraction of Q-partial queries:**
  - `E1` misses **22.2%** (20/90, `R@10 = 0.7778`, `nDCG@10 = 0.6188`).
  - `E2` (whole-token only) misses **45.6%** (41/90, `R@10 = 0.5444`, `nDCG@10 = 0.4365`, **−0.1824 vs E1**).
  - `E2-dual` still misses **22.2%** (20/90, `R@10 = 0.7778`, `nDCG@10 = 0.6319`; `+0.0131` vs E1, CI crosses 0).
  - `E3` misses **61.1%** (55/90, `R@10 = 0.3889`).
  - `E4 = RRF(E1, E3)` misses **34.4%** (31/90, `R@10 = 0.6556`, `nDCG@10 = 0.4815`, **−0.1374 vs E1**).
- **Q-paraphrase (n=25 test):** Sparse baselines miss **24–28%** (`E1` `R@10 = 0.76`, `E2` and `E2-dual` `R@10 = 0.72`; `E2-dual` significantly regresses vs `E1` by `−0.0461` nDCG@10, CI excludes 0), whereas dense `E3` achieves `R@10 = 0.92` (`nDCG@10 = 0.7676`) and `E4` achieves `R@10 = 0.88` (`nDCG@10 = 0.7108`, `+0.1657` vs `E1`).
- **Q-control (n=30 test):** `E4` achieves the highest `nDCG@10` (`0.6813`, `+0.0474` vs `E1`, CI excludes 0) and `R@10` (`0.7667`, +3.33pp over `E1`), with zero regression for `E2`/`E2-dual`.

**Implication for Week 3:** Simple tokenization (`E2` / `E2-dual`) does **not** close the gap on `Q-partial` (22.2% missed) or `Q-paraphrase` (28.0% missed), and naive `RRF(BM25, dense)` (`E4`) is severely degraded on `Q-exact` and `Q-partial` by dense failures. A dedicated identifier-matching channel with normalized/sub-component matching (mapping split humps, stripped paths, and bare status codes to canonical identifier keys) fused with BM25 and dense has clear empirical headroom to beat `E4` on IDQ without hurting `Q-control`.

---

## 6. Week 2 Gate Decision (Applied Strictly per `gate.md`)

Evaluated on the **frozen test split** (`splits/test_ids.txt`), primary condition (`with_template_stopwords`), `n_IDQ = 205`, `n_control = 30`:

| Gate Quantity | Primary (`with_template_stopwords`) | Secondary (`without_template_stopwords`) |
|---|---:|---:|
| `|M1|` (E1 Recall@10 misses on IDQ) | **30 / 205** (≥ 10, reliable) | 65 / 205 |
| `Closure(E2)` / open fraction | **5/30 = 16.7%** / **83.3% open** | 7/65 = 10.8% / 89.2% open |
| `Closure(E2-dual)` / open fraction | **4/30 = 13.3%** / **86.7% open** | 34/65 = 52.3% / 47.7% open |
| Control R@10 regression (`E1 − X`) | E2: `0.00pp`, E2-dual: `0.00pp` | E2: `0.00pp`, E2-dual: `0.00pp` |

**Rule application:**
1. **Regression rule (> 5pp loss on Q-control vs E1):** Neither `E2` nor `E2-dual` regresses (`0.00pp` on test). Passed.
2. **NO-GO rule (Closure ≥ 80% by E2 or E2-dual):** **NOT triggered** — max closure is `16.7%` (primary) and `52.3%` (secondary), far below `80%`. (Both literal and lenient readings of Conflict C1 agree.)
3. **GO rule:**
   - **Clause (a) — both E2 and E2-dual leave ≥ 25% of M1 open:** **MET** (`83.3%` and `86.7%` remain open under primary; `89.2%` and `47.7%` under secondary).
   - **Clause (b) — best Week 3 identifier channel beats `E4 = RRF(BM25, dense)` on IDQ nDCG@10 with 95% bootstrap CI excluding zero, without > 5pp Q-control regression:** **PENDING Week 3.**
4. **Formal Week 2 output (per `gate.md` Conflict C2):** **MARGINAL — GO clause (a) met; clause (b) pending Week 3.**

**Recommendation:** **Proceed to Week 3** to build the dedicated identifier-matching channel (targeting normalized + partial/sub-component identifier matching) and 3-way fusion, and evaluate GO clause (b) against `E4` on the frozen test split.
