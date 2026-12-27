# Paper A — Pre-Registered Claims (`claims.md`)

> **Integrity repair note (Week 5, Step 0):** During Week 4, `claims.md` was originally written at `2026-12-18T07:27:00Z` *before* `experiments/run_week4.py` executed, and was later overwritten in place at `07:36:00Z` with Week 4 results. Because this workspace is not a git repository and no separate read-only copy of the `07:27:00Z` file was saved on disk, **no on-disk archive of the original pre-registered file existed**. Below is the verbatim restoration of the `07:27:00Z` pre-registered table from the conversation record, plus the newly pre-registered **C9** (written *before* running Week 5 Step 1, archived read-only in `results/week5/claims_prereg_c9.md`). All post-Week-4 edits are separated into the **Post-hoc amendments** section below. Because the Week 4 pre-registration was not backed by an immutable on-disk copy prior to Week 4 execution, all Week 4 Holm-Bonferroni p-values are labeled **[EXPLORATORY]**.

---

## Pre-Registered Main-Claim Family (C1–C8 from Week 4 + C9 Pre-Registered for Week 5)

**Original C1–C8 pre-registration timestamp (UTC):** `2026-12-18T07:27:00Z`  
**C9 pre-registration timestamp (UTC):** `2026-12-18T07:42:00Z` (**written BEFORE running Week 5 Step 1**)  
**Frozen configuration locked in:** `results/frozen_week3/frozen_config.json` (`config_sha256 = bbfc71c5a928d5be7811c2a99d4d2363c5677b843097cb1d9fec57be8a8931c3`).

| Claim ID | Exact Claim Wording (Pre-Registered) | Pre-Registered Test Comparison | Primary Evidence File | Scope | Status |
|---|---|---|---|---|---|
| **C1** | On pooled identifier-heavy technical documentation queries (IDQ), adding a dedicated normalized partial-aware identifier channel in 3-way RRF (`E6_E2-dual_I2_k20`) outperforms standard 2-way hybrid search `E4 = RRF(BM25, dense)` on nDCG@10. | `E6_E2-dual_I2_k20 vs E4` on Frozen Test `IDQ_pooled` (`n=205`) | `results/frozen_week3/bootstrap_cis.csv` | FastAPI + Python + RFCs; `bge-small-en-v1.5` | PENDING Step 5 final decision |
| **C2** | Adding the identifier channel in 3-way RRF (`E6_E2-dual_I2_k20`) outperforms an identifier-aware BM25 tokenizer alone (`E2-dual`) on pooled IDQ nDCG@10. | `E6_E2-dual_I2_k20 vs E2-dual` on Frozen Test `IDQ_pooled` (`n=205`) | `results/frozen_week3/bootstrap_cis.csv` | FastAPI + Python + RFCs; `bge-small-en-v1.5` | PENDING Step 5 final decision |
| **C3** | The gain of `E6_E2-dual_I2_k20` over `E2-dual` comes from partial-identifier queries (`Q-partial`) rather than exact-copy queries (`Q-exact`), which `E2-dual` already solves. | `E6_E2-dual_I2_k20 vs E2-dual` on Frozen Test `Q-partial` (`n=90`) | `results/frozen_week3/bootstrap_cis.csv` | Rule-generated `Q-partial` | PENDING Step 5 final decision |
| **C4** | The gain of `E6_E2-dual_I2_k20` over `E2-dual` generalizes to independently written, non-circular partial-identifier queries (`independent_partial.jsonl`, `n=60`) on FastAPI and Python docs. | `E6_E2-dual_I2_k20 vs E2-dual` on `independent_partial` (`n=60`) | `results/week4/step1_independent_cis.csv` | Assistant-written partial queries (mislabeled independent in W4) | PENDING Step 5 final decision |
| **C5** | On independently written partial-identifier queries (`n=60`), `E6_E2-dual_I2_k20` also outperforms 2-way hybrid `E4`. | `E6_E2-dual_I2_k20 vs E4` on `independent_partial` (`n=60`) | `results/week4/step1_independent_cis.csv` | Assistant-written partial queries | PENDING Step 5 final decision |
| **C6** | Without retuning, `E6_E2-dual_I2_k20` transfers to an untuned RFC corpus (`rfc_transfer_partial.jsonl`, `n=20` across RFC 9110, 9111, 9457) and outperforms `E2-dual` (and `E4`). | `E6_E2-dual_I2_k20 vs E2-dual` on `rfc_transfer` (`n=20`) | `results/week4/step4_rfc_transfer_cis.csv` | Untuned IETF RFCs (9110, 9111, 9457) | PENDING Step 5 final decision |
| **C7** | The `E6_E2-dual_I2_k20` gains over `E4` and `E2-dual` on frozen test IDQ (`n=205`) are robust to replacing the dense encoder (`bge-small-en-v1.5` → `all-MiniLM-L6-v2`). | `E6(MiniLM) vs E2-dual` (and `vs E4(MiniLM)`) on Frozen Test `IDQ_pooled` (`n=205`) | `results/week4/step5_minilm_cis.csv` | `all-MiniLM-L6-v2` dense encoder | PENDING Step 5 final decision |
| **C8** | Adding the identifier channel does not degrade conceptual queries (`Q-control`, `n=30`, ≤ 5pp R@10 regression vs `E1`) and does not spuriously boost irrelevant passages when queries contain invented identifiers not in the corpus (`negative_control`, `n=30`). | `Q-control` regression vs `E1` + `negative_control` top-1 fuzzy-match rate | `results/frozen_week3/gate_week3.json`, `results/week4/step3_negative_control.json` | Conceptual queries + out-of-corpus identifiers | PENDING Step 5 final decision |
| **C9** | **The identifier channel adds value beyond normalized BM25 plus dense fusion.** | **`E6_E2-dual_I2_k20` vs `RRF(E2-dual, E3)` (`k=20` and `k=60`) on Frozen Test `IDQ_pooled` (`n=205`) AND `Q-partial` (`n=90`). Decision rule: C9 survives ONLY if the 95% paired bootstrap CI excludes 0 on `Q-partial` AND on `IDQ_pooled`.** | `results/week5/c9_bootstrap_cis.csv` | FastAPI + Python + RFC 9110; `bge-small-en-v1.5` | **PRE-REGISTERED (not yet run)** |

---

## Post-hoc amendments (after Week 4 results)

*Recorded `2026-12-18T07:36:00Z` (moved here from the main table during Week 5 Step 0 repair). All Week 4 Holm-Bonferroni p-values ($m=8$) are marked **[EXPLORATORY]**.*

- **C1 (Week 4 post-hoc):** Narrowed to *terse, identifier-focused* IDQ (`+0.2096 [+0.1651, +0.2558]`, $p_{\text{uncorr}}=0.0001$, $p_{\text{Holm}}=0.0008$ [EXPLORATORY]); does not hold on context-rich multi-clause queries (see C5).
- **C2 (Week 4 post-hoc):** Narrowed to terse IDQ with `bge-small-en-v1.5` (`+0.0620 [+0.0274, +0.0971]`, $p_{\text{uncorr}}=0.0005$, $p_{\text{Holm}}=0.0030$ [EXPLORATORY]).
- **C3 (Week 4 post-hoc):** Survived on `Q-partial` (`+0.1295 [+0.0689, +0.1937]`, $p_{\text{Holm}}=0.0008$ [EXPLORATORY]); `Q-exact` shows no gain (`−0.0161`).
- **C4 (Week 4 post-hoc):** **DROPPED** (`+0.0522 [−0.0205, +0.1234]`, $p_{\text{uncorr}}=0.1684$); also provenance audit confirmed the 60 queries were assistant-written, not independent.
- **C5 (Week 4 post-hoc):** **DROPPED** (reversed direction: `−0.0382 [−0.0913, +0.0133]`, `E4` > `E6`).
- **C6 (Week 4 post-hoc):** **DROPPED** (`−0.0054 [−0.0923, +0.0881]` vs `E2-dual`, `−0.0554` vs `E4`; `E5_I2` = `0.00` on RFC 9457).
- **C7 (Week 4 post-hoc):** **NARROWED** (`vs E4`: `+0.2299`, $p=0.0001$; `vs E2-dual`: `+0.0525 [+0.0120, +0.0943]`, $p_{\text{uncorr}}=0.0129$, $p_{\text{Holm}}=0.0645$ [EXPLORATORY]).
- **C8 (Week 4 post-hoc):** **NARROWED** (0.00pp `Q-control` R@10 regression and 0/30 fuzzy invented-ID top-1, but `I2` fired on 26/30 negative-control queries due to incidental real words, shifting top-1 vs `E4` on 13/30).
