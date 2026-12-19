# Tokenizer Pilot — Summary (go/no-go gate)

## Assumptions

1. **Corpus:** FastAPI English docs at commit `be15411` (see `corpus_decision.md`). Code included through `{* *}` directives (`docs_src/`) is not included.
2. **Splitting:** Pages are split at `#`–`####` headings (headings inside fenced code are ignored). Sections under 100 whitespace tokens are merged forward, and sections over 400 are cut into 400-token windows. "Token" means a whitespace token, not a model token.
3. **Query sources:** Queries are taken only from passages whose identifier string occurs in **≤ 3 passages** (a substring count). Otherwise the single-relevant-document label is meaningless. This favours rare identifiers, which is an easy case for BM25.
4. **Excluded sources:** Release notes and community or "people" pages, plus paths that come from external links (GitHub PRs, user profiles), are not used as query sources. They stay in the index as distractors. In an earlier run, PR URLs dominated the "path" type.
5. **Generic identifiers removed:** a hand stoplist (`get()`, `id`, `/items`, `API`, `HTTP`, …), identifiers under 4 characters, and "acronyms" whose lowercase form is an ordinary corpus word (for example `TEXT`).
6. **Status codes:** Matched by `HTTP \d{3}` **or** `status code(s) \d{3}`, normalised to `HTTP NNN`. So the query string may not appear literally in the passage (`id_df = 0`).
7. **Quotas and templates:** The target was 10 queries per type over 5 types. The final counts are status 6, path 12, function 12, snake/camel 11, acronym 9; status-code passages were scarce, so the shortfall was filled round-robin. Templates are chosen at random from {"what does {x} mean", "find {x}", "how to use {x}", "where is {x} documented"}. Seed = 13. The run is deterministic: two runs produced byte-identical outputs.
8. **E1:** Replicates the bm25s default (lowercase, `\b\w\w+\b`, bm25s English stopwords). Note that this **already keeps `get_user_by_id` as one token**, because `\w` includes `_`. It splits `HTTP 409` and `/users/{id}`.
9. **E2:** Turns status codes, URL paths, `name()` calls, and snake/camel identifiers into one lowercased token each (`http_409`, `/users/{id}`, `get_user_by_id`). Ordinary words are handled as in E1. The **same** function tokenizes the corpus and the queries.
10. **E2-dual:** A supplementary configuration I added. It emits the E2 whole token **plus** its sub-words. It is not part of the gate rule.
11. Recall@10 and nDCG@10 use exactly one relevant passage per query. Scoring is BM25 (bm25s 0.2.14 defaults: k1 = 1.5, b = 0.75, Lucene variant).

## Results — main run (`results/pilot/`)

| Slice | n | E1 R@10 | E2 R@10 | E1 nDCG@10 | E2 nDCG@10 | E2-dual R@10 | E2-dual nDCG@10 |
|---|---|---|---|---|---|---|---|
| **overall** | 50 | **0.860** | **0.800** | 0.681 | 0.628 | 0.820 | 0.647 |
| status_code | 6 | 0.833 | 0.667 | 0.525 | 0.605 | 0.667 | 0.565 |
| path | 12 | 1.000 | 0.833 | 0.857 | 0.630 | 1.000 | 0.726 |
| function | 12 | 0.667 | 0.833 | 0.468 | 0.536 | 0.583 | 0.375 |
| snake_camel | 11 | 1.000 | 0.818 | 0.876 | 0.773 | 1.000 | 0.887 |
| acronym | 9 | 0.778 | 0.778 | 0.599 | 0.585 | 0.778 | 0.665 |

- **E1 misses: 7 of 50.** E2 closes **2 of 7 (28.6%)** and still misses **5 of 7 (71.4%)**.
- **E2 regressions** (E1 hit, E2 miss): **5**. E2 misses 10 queries in total.
- **Why E2 regresses:** surface-form mismatch. For example, `read_root` is written as `read_root()` in the passage, which E2 turns into a different token. Also, `/static/styles.css` no longer gets partial credit from its sub-words.

### E1 failures (only 7 exist, so this is not 10). Full text in `e1_worst_failures.csv`

| qid | Query | E1 rank | E2 rank | Expected page | E1 top-1 page |
|---|---|---|---|---|---|
| q00 | what does HTTP 404 mean | 45 | 25 | advanced/additional-responses.md | deployment/index.md |
| q19 | what does data.items() mean | 38 | 4 | tutorial/query-params-str-validations.md | deployment/index.md |
| q25 | where is close() documented | 30 | 3 | tutorial/request-files.md | advanced/advanced-dependencies.md |
| q24 | what does fetch() mean | 18 | 11 | advanced/strict-content-type.md | deployment/index.md |
| q39 | what does ORMs mean | 14 | 14 | tutorial/sql-databases.md | deployment/index.md |
| q22 | what does generate_stream() mean | 12 | 12 | advanced/advanced-dependencies.md | deployment/index.md |
| q37 | what does OTLP mean | 12 | 12 | advanced/opentelemetry.md | deployment/index.md |

**Diagnosis:** In 6 of 7 failures the top-1 is `deployment/index.md`, which contains "What Does Deployment Mean". The template words *what / does / mean* are not bm25s stopwords, so these failures are mostly **template noise, not identifier misses**.

## Sensitivity check — template words treated as stopwords (`results/pilot_sensitivity_template_stopwords/`)

| | E1 | E2 | E2-dual |
|---|---|---|---|
| overall R@10 | 0.96 | 0.80 | **1.00** |
| overall nDCG@10 | 0.840 | 0.628 | **0.894** |

- **E1 misses:** 2. E2 closes 1 of 2, with 9 regressions. **E2-dual closes 2 of 2, with 0 regressions.**

## Go/no-go rule (as specified) and its application

- **Rule A:** If E2 closes **more than 70%** of E1's recall@10 failures, the output is **NO-GO** (reframe as a tokenization study).
- **Rule B:** Otherwise, if E2 still misses **more than 20%** of E1's misses, the output is **GO**.
- **Rule C:** Otherwise, **MARGINAL**.

**Applied to the main run:** closure = 2/7 = 28.6% (not above 70%), and the remaining gap = 5/7 = 71.4% (above 20%). **Rule output: GO.**

> [!WARNING]
> **Problems with the rule itself:**
> - The thresholds overlap: closure between 70% and 80% satisfies both A and B.
> - MARGINAL can never be reached: closure ≤ 70% always leaves a gap of at least 30%, which is above 20%.
> - The rule ignores regressions and the size of the denominator. Here it is computed on n = 7 failures.

## Interpretation

The literal GO is **not robust**:
1. The remaining "gap" comes from template words and surface-form mismatch, not from identifiers that BM25 cannot match.
2. With an exact-identifier query, plain BM25 (E1) already reaches R@10 0.86 to 0.96, so there is very little headroom.
3. A dual-emission tokenizer (E2-dual) closes **100%** of the cleaned-up failures with no regressions. That is the condition the rule calls NO-GO.

This matches Radha & Goktas (arXiv:2605.18561): identifier-aware tokenization captures most of the identifier gain.

The pilot does **not** test the case where a separate identifier channel could matter: **paraphrased or partial identifier queries** (for example, "conflict status" meaning HTTP 409, or "user by id route") and **dense retrieval failures**. Auto-generated queries that copy the identifier exactly make lexical matching easy by construction.

**Evidence needed before committing to an identifier channel:**
- 50–100 human-written or paraphrased queries, including partial and fuzzy identifier mentions.
- A dense baseline, a CPU-friendly small encoder, and the fusion (E3/E4).
- A conceptual-query control set.
- A second corpus (Python docs or RFCs).
- Bootstrap confidence intervals.
