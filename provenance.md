# Query Set Provenance (`provenance.md`)

This document records the exact provenance of every query set created across Weeks 1–5 of Paper A: who wrote it, when (UTC), with which tool/script, and whether the writer saw the target passage before writing the query.

> **Important provenance disclosure:** All "hand-written" query sets from Weeks 2–4 (`Q-paraphrase`, `handwritten_partial_test.jsonl`, `independent_partial.jsonl`, `rfc_transfer_partial.jsonl`) were authored by the **AI assistant (Antigravity)** while inspecting the target passages, **NOT** by the human paper author (Adhithya) and **NOT** by independent external developers. They are therefore **not** independent human-authored sets for claim purposes. Only `benchmark/human_partial.jsonl` (Week 5, Step 2) is author-written.

| Query Set File | Slice / Count | Author | Timestamp (UTC) | Tool / Script | Saw Target Passage Before Writing? | Independent / Human-Authored? |
|---|---:|---|---|---|---|---|
| `pilot/queries.csv` | Week 1 pilot (`n=50`) | Automated script | `2026-12-18T06:31Z` | `pilot/tokenizer_pilot.py` (templates + regex) | N/A (automated) | No (synthetic template) |
| `benchmark/queries.jsonl` (`Q-exact`) | `n=360` (180/90/90) | Automated script | `2026-12-18T06:49Z` | `benchmark/build_benchmark.py` (`template`) | N/A (automated) | No (synthetic template) |
| `benchmark/queries.jsonl` (`Q-partial`) | `n=360` (180/90/90) | Automated script | `2026-12-18T06:49Z` | `benchmark/build_benchmark.py` (`rule`) | N/A (automated) | No (rule-generated, shares extractor logic) |
| `benchmark/queries.jsonl` (`Q-paraphrase`) | `n=75` (25/25/25) | AI assistant (`Antigravity`) | `2026-12-18T06:48Z` | Written manually into `benchmark/handwritten_paraphrases.json` | **Yes** (read 400-char snippet) | **No** (assistant-written) |
| `benchmark/queries.jsonl` (`Q-control`) | `n=133` (78/25/30) | Automated script | `2026-12-18T06:49Z` | `benchmark/build_benchmark.py` (`template` on section headings of no-id passages) | N/A (automated) | No (synthetic template) |
| `benchmark/handwritten_partial_test.jsonl` | `Q-partial-hw` (`n=32`) | AI assistant (`Antigravity`) | `2026-12-18T07:16Z` | Written directly from 35 sampled test passages | **Yes** (read 350-char snippet) | **No** (assistant-written) |
| `benchmark/independent_partial.jsonl` | Week 4 FastAPI+Python (`n=60`) | AI assistant (`Antigravity`) | `2026-12-18T07:32Z` | Written directly from 60 sampled passages without viewing W3 queries | **Yes** (read 420-char snippet) | **No** (assistant-written; mislabeled "independent" in W4) |
| `benchmark/rfc_transfer_partial.jsonl` | Week 4 RFCs (`n=20`: 8/6/6) | AI assistant (`Antigravity`) | `2026-12-18T07:32Z` | Written directly from 20 sampled RFC passages | **Yes** (read 420-char snippet) | **No** (assistant-written) |
| `benchmark/stress_test.jsonl` | Week 4 stress (`n=120`: 20×6) | Automated perturbation + AI assistant (`prose_synonym`) | `2026-12-18T07:33Z` | `benchmark/build_week4_sets.py` perturbing `handwritten_partial_test.jsonl` | Yes (derived from W3 partial set) | No (derived perturbations) |
| `benchmark/negative_control.jsonl` | Week 4 neg-ctrl (`n=30`) | AI assistant (`Antigravity`) | `2026-12-18T07:33Z` | `benchmark/build_week4_sets.py` (verified 0 corpus hits) | No (invented out-of-corpus IDs) | No (synthetic negative control) |
| `benchmark/negative_control_v2.jsonl` | Week 5 new neg-ctrl (`n=30`) | AI assistant (`Antigravity`) | `2026-12-18T07:45Z` | `experiments/step3_neg_fix.py` (written *after* Step 3 filter frozen; verified 0 corpus hits) | No (invented out-of-corpus IDs) | No (synthetic negative control) |
| `benchmark/human_partial.jsonl` | Week 5 human set (up to `n=40`) | **Human author (Adhithya)** | *Pending Step 2* | Written by Adhithya from `benchmark/step2_passages_for_author.md` (no queries provided) | **Yes** (reads passage first) | **Yes (author-written)** |
