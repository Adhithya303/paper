# Week 4 Report — Robustness & External Validity (Paper A)

**Date:** 2026-12-18  
**Hardware:** CPU-only (16 GB RAM), Python 3.11 (`.venv`).  
**Rule compliance:** Zero retuning of `frozen_config.json`, zero new identifier rules or fusion methods added, `claims.md` pre-registered before running Steps 1–6. All Week 4 runs loaded `results/frozen_week3/frozen_config.json` (read-only copy).

---

## 0. Frozen-Config Integrity Check (Step 0)

- **`frozen_config.json` canonical config SHA-256:** `bbfc71c5a928d5be7811c2a99d4d2363c5677b843097cb1d9fec57be8a8931c3` — **exact match** with `week3_report.md`.
- **`splits/test_ids.txt` SHA-256:** `e95abb51e876daec05db68f1cfe4b0ff60526189cbae8dbec071887b83d39899` — **unchanged**.
- **Read-only archive:** Copied `frozen_config.json` and all 5 Week 3 result files into `results/frozen_week3/` and marked all 6 files `ReadOnly=True`.

---

## 1. Independent Query Set (Step 1 — `benchmark/independent_partial.jsonl`, n=60)

60 new hand-written partial-identifier queries on FastAPI + Python (15 `status_code`, 15 `path`, 15 `function_or_class`, 15 `acronym_or_config`), written directly from passages without viewing Week 3 queries (`author: agent_week4`, `2026-12-18T07:32:00Z`). Results from `results/week4/step1_independent_metrics.csv` and `step1_independent_cis.csv`:

| System | Overall (n=60) nDCG@10 / R@10 | status_code (15) | path (15) | function_or_class (15) | acronym_or_config (15) |
|---|---:|---:|---:|---:|---:|
| **E1** | 0.7872 / 0.900 | 0.7481 | 0.8877 | 0.7547 | 0.7585 |
| **E2-dual** | 0.7600 / 0.883 | 0.6416 | 0.8867 | 0.7535 | 0.7583 |
| **E3** (BGE-small) | **0.8620 / 0.967** | **0.8667** | **0.9325** | 0.8036 | **0.8453** |
| **E4** (RRF E1+E3) | 0.8505 / 0.950 | 0.8333 | 0.9087 | **0.8345** | 0.8252 |
| **E5_I2** (id only) | 0.4566 / 0.617 | 0.4263 | 0.5754 | 0.3480 | 0.4768 |
| **E6_k20** *(frozen)* | 0.8122 / 0.950 | 0.8280 | 0.8032 | 0.7852 | 0.8325 |
| **E6_k60** | 0.7950 / 0.933 | 0.8184 | 0.8005 | 0.7598 | 0.8012 |

- **`E6_k20 vs E2-dual` (`n=60`):** `Δ = +0.0522`, 95% CI `[−0.0205, +0.1234]`, $p_{\text{uncorr}} = 0.1684$ — **not significant**.
- **`E6_k20 vs E4` (`n=60`):** `Δ = −0.0382`, 95% CI `[−0.0913, +0.0133]`, $p_{\text{uncorr}} = 0.1619$ — **reversed direction (`E4` and `E3` beat `E6_k20`)**.
- **Diagnosis:** These independent queries are rich natural-language sentences (10–14 words with full topic context), so dense `E3` already achieves `0.8620` nDCG@10 (`0.967` R@10). In contrast, Week 3's `Q-partial` (`E3 = 0.2460`) consisted of terse 3–6 word symbol lookups where dense encoders fail.

---

## 2. Partial-Identifier Stress Test (Step 2 — `benchmark/stress_test.jsonl`, n=20 × 5 perturbations)

From `results/week4/step2_stress_test.csv` (drop relative to unperturbed `E5_I2 = 0.6268 / 0.80`, `E6_k20 = 0.9127 / 1.00`):

| Perturbation (n=20) | `E5_I2` nDCG@10 (Δ) | `E5_I2` R@10 (Δ) | `E6_k20` nDCG@10 (Δ) | `E6_k20` R@10 (Δ) |
|---|---:|---:|---:|---:|
| `unperturbed` | 0.6268 (0.0000) | 0.80 (0.00) | 0.9127 (0.0000) | 1.00 (0.00) |
| `wrong_case` | 0.5656 (−0.0611) | 0.75 (−0.05) | 0.8710 (−0.0417) | 1.00 (0.00) |
| `typo_1edit` | 0.6268 (0.0000) | 0.80 (0.00) | 0.9133 (+0.0006) | 1.00 (0.00) |
| `line_break` | 0.4531 (−0.1737) | 0.55 (−0.25) | 0.8752 (−0.0374) | 1.00 (0.00) |
| `prose_synonym` | **0.1741 (−0.4527)** | **0.30 (−0.50)** | **0.7136 (−0.1991)** | **0.90 (−0.10)** |
| `non_english_order` | 0.5268 (−0.1000) | 0.70 (−0.10) | 0.8894 (−0.0233) | 1.00 (0.00) |

- **Takeaway:** `E6_k20` absorbs `wrong_case`, `typo_1edit`, `line_break`, and `non_english_order` with zero Recall@10 loss and ≤ 0.042 nDCG@10 drop, because `E2-dual` + `E3` backstop `I2`. However, **`prose_synonym` breaks `I2`** (`−0.4527` nDCG@10) and drags `E6_k20` down by **`−0.1991`**.

---

## 3. Negative Control: Out-of-Corpus Identifiers (Step 3 — `benchmark/negative_control.jsonl`, n=30)

30 queries containing invented identifiers verified to have **0 occurrences** across all 4,467 passages (`results/week4/step3_negative_control.json`):
- **Top-1 fuzzy match of invented identifier:** **`0 / 30 (0.0%)`** — `I2` never fabricated a fuzzy match for an invented identifier.
- **`I2` firing rate:** **`26 / 30 (86.7%)`** — `I2` still fired on incidental real context tokens present in the query (e.g., `http`, `oauth2`, `ssl`, `tcp`, `fastapi`), causing `E6_k20`'s top-1 passage to differ from `E4` on **`13 / 30 (43.3%)`** of queries. This is a precision limitation worth documenting.

---

## 4. Corpus Transfer to Untuned RFCs (Step 4 — `benchmark/rfc_transfer_partial.jsonl`, n=20)

From `results/week4/step4_rfc_transfer_metrics.csv` and `step4_rfc_transfer_cis.csv`:

| System | Combined (n=20) | RFC 9110 (n=8) | RFC 9111 (n=6) | RFC 9457 (n=6) |
|---|---:|---:|---:|---:|
| **E1** | 0.9565 | 0.9539 | 1.0000 | 0.9167 |
| **E2-dual** | 0.9315 | 0.8914 | 1.0000 | 0.9167 |
| **E3** (BGE-small) | **0.9815** | 0.9539 | **1.0000** | **1.0000** |
| **E4** (RRF E1+E3) | **0.9815** | **1.0000** | **1.0000** | 0.9385 |
| **E5_I2** | 0.1684 | 0.3672 | 0.0718 | 0.0000 |
| **E6_k20** *(frozen)* | 0.9262 | 0.9077 | 0.9385 | 0.9385 |

- **`E6_k20 vs E2-dual` (combined, `n=20`):** `Δ = −0.0054`, CI `[−0.0923, +0.0881]`, $p = 1.000$.
- **`E6_k20 vs E4` (combined, `n=20`):** `Δ = −0.0554`, CI `[−0.1292, +0.0185]`, $p = 0.3785$.
- **Failure mode:** RFC 9111 and RFC 9457 are prose specifications with almost no code symbols (`snake_case`, `camelCase`, routes, functions); `E5_I2` scores `0.0718` on RFC 9111 and `0.0000` on RFC 9457, while dense `E3`/`E4` already saturate at `0.9815`.

---

## 5. Embedding Model Sensitivity (Step 5 — `all-MiniLM-L6-v2` on Frozen Test)

Replacing `bge-small-en-v1.5` with `all-MiniLM-L6-v2` only (`results/week4/step5_minilm_metrics.csv`, `step5_minilm_cis.csv`):

| Slice (n) | E2-dual | E3 (MiniLM) | E4 (MiniLM) | E6_k20 (MiniLM) | E6 vs E4 Δ [95% CI] | E6 vs E2-dual Δ [95% CI] |
|---|---:|---:|---:|---:|---|---|
| **IDQ_pooled** (205) | 0.7272 | 0.2813 | 0.5498 | **0.7796** | **+0.2299 [+0.1842, +0.2768]** ($p=0.0001$) | **+0.0525 [+0.0120, +0.0943]** ($p_{\text{uncorr}}=0.0129$) |
| **Q-exact** (90) | **0.8858** | 0.2302 | 0.5894 | 0.8434 | +0.2540 | −0.0424 |
| **Q-partial** (90) | 0.6319 | 0.2406 | 0.4736 | **0.7752** | **+0.3016 [+0.2363, +0.3713]** ($p=0.0001$) | **+0.1433 [+0.0715, +0.2184]** ($p=0.0002$) |
| **Q-paraphrase** (25) | 0.4990 | 0.6120 | **0.6814** | 0.5663 | −0.1151 | +0.0673 |
| **Q-control** (30) | 0.6339 | 0.6481 | **0.6831** | **0.6831** | 0.0000 [0.0000, 0.0000] | +0.0493 [−0.0023, +0.1062] |

- **Verdict:** Direction and uncorrected significance are **unchanged** for both `E6 vs E4` and `E6 vs E2-dual` on `IDQ_pooled` and `Q-partial` (with `E6 vs E2-dual` on pooled IDQ becoming marginal at $p_{\text{Holm}}=0.0645$ after 8-way correction).

---

## 6. Frozen `E6_E2-dual_I2_k20` Ablations (Step 6 — `results/week4/step6_ablations.csv`)

| Ablation | IDQ nDCG@10 (Δ) | Q-partial nDCG@10 (Δ) | Q-paraphrase | Q-control | Flag |
|---|---:|---:|---:|---:|---|
| `FULL_E6_E2-dual_I2_k20` | 0.7891 (0.0000) | 0.7614 (0.0000) | 0.5989 | 0.6585 | baseline |
| `remove_dense (k=20)` *(cf. W3 E9 k=60: 0.7601 / 0.2299 / 0.4306)* | 0.7671 (−0.0220) | 0.7914 (+0.0299) | **0.2915** | **0.4577** | **active (dense needed for paraphrase/control)** |
| `no_snake_space` | 0.7551 (**−0.0341**) | 0.6838 (**−0.0776**) | 0.5989 | 0.6585 | **active (#1 driver)** |
| `no_case_insensitive` | 0.7653 (**−0.0238**) | 0.7010 (**−0.0604**) | 0.6119 | 0.6462 | **active (#2 driver)** |
| `no_camel_split` | 0.7733 (**−0.0159**) | 0.7248 (**−0.0367**) | 0.6006 | 0.6585 | **active (#3 driver)** |
| `no_drop_leading_slash` | 0.7813 (−0.0079) | 0.7435 (−0.0179) | 0.5989 | 0.6585 | active |
| `no_status_shorthand` | 0.7861 (−0.0031) | 0.7544 (−0.0070) | 0.5989 | 0.6585 | active (small) |
| `no_dotted_fold` | 0.7872 (−0.0019) | 0.7571 (−0.0044) | 0.5989 | 0.6585 | active (small) |
| `no_drop_braces` | 0.7882 (−0.0010) | 0.7592 (−0.0022) | 0.5989 | 0.6585 | active (near-negligible) |
| `no_drop_parens` | 0.7905 (+0.0013) | 0.7600 (−0.0015) | 0.6001 | 0.6585 | **negligible / near-dead** (net +0.0013 IDQ) |

- No rule had exact `0.0000` change, but `no_drop_braces` and `no_drop_parens` have negligible impact (< 0.002 on `Q-partial`), whereas **three rules (`snake_case` space-folding, case-insensitivity, and `camelCase` hump-splitting) account for almost the entire gain**.

---

## 7. Multiple Comparisons & Claims Summary (Steps 7–8)

- **Total comparisons reported across Weeks 2–4:** **239** (`week2: 80`, `week3: 126`, `week4: 33`).
- **Holm-Bonferroni across pre-registered main claims (`m = 8`, `results/week4/step7_holm_bonferroni.csv`):**

| Claim | Summary | Uncorr. $p$ | Holm $p$ | Verdict |
|---|---|---:|---:|---|
| **C1** | `E6_k20 vs E4` on Frozen Test IDQ (`n=205`, BGE) | 0.0001 | **0.0008** | **SURVIVED (scope narrowed to terse IDQ)** |
| **C2** | `E6_k20 vs E2-dual` on Frozen Test IDQ (`n=205`, BGE) | 0.0005 | **0.0030** | **SURVIVED (scope narrowed)** |
| **C3** | `E6_k20 vs E2-dual` on `Q-partial` (`n=90`) vs `Q-exact` (`n=90`) | 0.0001 | **0.0008** | **SURVIVED** |
| **C4** | `E6_k20 vs E2-dual` on Independent Partial (`n=60`) | 0.1684 | 0.6475 | **DROPPED** |
| **C5** | `E6_k20 vs E4` on Independent Partial (`n=60`) | 0.1619 | 0.6475 | **DROPPED** (reversed: E4 > E6) |
| **C6** | `E6_k20 vs E2-dual` on untuned RFCs (`n=20`) | 1.0000 | 1.0000 | **DROPPED** |
| **C7** | `E6_k20` robustness to `all-MiniLM-L6-v2` (`n=205`) | 0.0129 (vs E2d) / 0.0001 (vs E4) | 0.0645 (vs E2d) | **NARROWED** |
| **C8** | `Q-control` non-regression + `negative_control` precision | 0.6818 (ctrl) | 1.0000 | **NARROWED** (0% fuzzy top-1, but 86.7% firing on context words) |

---

## 8. Recommended Paper Claim (Evidence-Supported Scope)

> **Recommended main claim:** *In technical API/library documentation (FastAPI, CPython), identifier-aware tokenization (`E2-dual`) already solves exact-copy identifier queries (1.00 R@10), confirming Radha & Goktas (2026) on documentation, but still fails on 22% of terse partial-identifier lookups (unjoined `snake_case`, split `camelCase`, stripped paths) where dense encoders (`bge-small-en-v1.5`, `all-MiniLM-L6-v2`) collapse (nDCG@10 < 0.30). Adding a lightweight (0.10 ms/query, 10.8 MB RAM), training-free partial-aware identifier channel in 3-way RRF (`E6`) recovers large, Holm-Bonferroni-significant gains on terse IDQ over both 2-way `RRF(BM25, dense)` (+0.21 nDCG@10) and `E2-dual` (+0.062 pooled, +0.130 on `Q-partial`), with zero conceptual-query R@10 regression. Crucially, external-validity testing reveals a clear boundary condition: when queries carry rich natural-language context (`n=60` independent set) or target prose-heavy specifications (RFC 9111/9457), dense retrieval already achieves 0.86–0.98 nDCG@10 and an unweighted identifier channel adds no significant benefit.*

Framing this **positive result + explicit boundary condition** makes for a much stronger, honest, reviewer-proof 5–6 page IEEE conference paper than overclaiming universal gains.

---

## 9. What Is Still Missing for a Publishable Paper

1. **External human query authors (non-author evaluation):** All hand-written sets (`n=75` paraphrase, `n=32` W3 partial, `n=60` W4 independent, `n=20` RFC) were authored within this project; 2–3 external developers writing ~100 real search-bar queries (both terse and verbose) would eliminate single-author bias.
2. **Real search-log / StackOverflow-derived technical queries** (e.g., CSN-style or StackOverflow title-to-doc queries) to measure what fraction of real developer queries fall in the "terse lookup" regime vs. the "context-rich" regime.
3. **Stronger lexical/sparse baseline comparison:** Compare `E6` against a BM25 index that directly includes `snake_case`/`camelCase` sub-token splitting (T2 in Radha & Goktas 2026 — note that our `E2-dual` used `\b\w\w+\b`, which kept `snake_case` unsplit!), to verify whether the remaining `+0.13` `Q-partial` gain is due to the dedicated channel or can be matched by a sub-word-splitting BM25 tokenizer alone.
4. **Precision guard for `I2` on incidental context tokens:** Addressing the 86.7% firing rate in Step 3 (e.g., excluding high-df acronyms like `http`, `api`, `ssl` from `I2`) in a future iteration — kept out of Week 4 by the no-retuning rule.
5. **Expanded `Q-paraphrase` (`n=25`) and `Q-control` (`n=30`) sets** (to ≥ 100 each on test) to tighten the wide CIs on those slices.
