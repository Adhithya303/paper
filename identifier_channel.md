# Identifier Channel Design & Dev-Set Justification (Paper A, Week 3)

**Constraint:** Every rule below was derived strictly from **dev-set** failure inspection (`results/week2/per_query_with_template_stopwords.csv`, `split == "dev"`). No frozen test queries were inspected during design or tuning.

## Overview

We build an inverted index over identifiers extracted by extractor v2 (`extraction/extractor.py`) across all 4,467 corpus passages. Each indexed key `k` has an IDF weight:
$$\text{idf}(k) = \ln\left(\frac{N + 1}{\text{df}(k) + 1}\right) + 1.0$$
where $N = 4467$ is the corpus size and $\text{df}(k)$ is the number of passages containing key $k$. A passage $p$'s identifier score for query $q$ is the sum of IDF weights (or alias-weighted IDF) of matched keys.

## Variant I1 (Exact Normalized Identifier Channel)

- **Index:** Inverted index over normalized keys `d["key"]` from extractor v2. Because `normalize()` strips `()`, trailing `/`, and lowercases, `read_root` and `read_root()` map to the identical key `read_root`, and `HTTP 409` / `409 Conflict` / `status 409` map to `http_409`.
- **Query:** Run extractor v2 on the query text; collect unique normalized keys $Q_{\text{exact}}$.
- **Scoring:** $\text{score}_{I1}(q, p) = \sum_{k \in Q_{\text{exact}} \cap P_{\text{exact}}} \text{idf}(k)$.

## Variant I2 (Partial-Aware Identifier Channel)

I2 retains the exact index of I1 (weight `1.0`) and adds a **canonicalized partial-alias inverted index** (weight $w_{\text{alias}} \in \{0.5, 0.8, 1.0\}$, tuned on dev) constructed by **five explicit rules**. At query time, after removing template stopwords, we match extracted query identifiers plus contiguous word n-grams (length 1–5) and slash-separated tokens from the query against the alias table.

| Rule | Transformation (Indexed Passage Identifier → Partial Alias) | Dev-Set Failure Justification (E1 / E2 / E2-dual ranks on dev) |
|---|---|---|
| **R1: Path canonicalization** | Strip leading/trailing `/` and `{...}` braces; emit both slash-joined and space-joined forms (e.g., `/send-notification/{email}` → `send-notification/email`, `send-notification email`; `/bin/echo` → `bin/echo`, `bin echo`). | `q0546` (`what does bin/echo mean`: E1=22, E2=miss, E2-dual=22); `q0544` (`proc/pid/ns`: E2=22); `q0551` (`send-notification email`: E2=38). |
| **R2: Function & dotted-name folding** | Strip trailing `()` (already in `normalize()`); for dotted names (`a.b.c`), emit space-joined form (`a b c`) and, if length ≥ 5 and not generic, the terminal leaf (`c`). | `q0557` (`what does epsilon mean` → `sys.float_info.epsilon`: E2=miss); `q0562` (`find connection_lost` → `protocol.connection_lost()`: E2=miss); `q0569` (`SQLModel metadata create_all`: E2=miss). |
| **R3: `snake_case` space-folding** | For any `snake_case` or `function` identifier with `_`, strip outer underscores and emit the space-joined lowercase phrase (e.g., `timerfd_gettime` → `timerfd gettime`; `SCHED_RESET_ON_FORK` → `sched reset on fork`). | `q0567` (`timerfd gettime`: E1/E2/E2-dual all miss); `q0568` (`print list`: 59/58/76); `q0571` (`period squared`: all miss); `q0572` (`set boundary`: 17/17/17); `q0576` (`si code`: all miss); `q0577` (`for stmt`: all miss); `q0579` (`sched reset on fork`: 97/84/miss); `q0581` (`st reparse tag`: all miss); `q0582` (`f ulock`: all miss); `q0584` (`signed number`: 27/27/26); `q0565` (`S ISSOCK`: all miss). |
| **R4: `camelCase` / `PascalCase` hump-splitting** | Case-insensitive matching (lowercase key `baseheader`) plus hump-split lowercase phrase (e.g., `BaseHeader` → `base header`; `SimpleTypeVarTuple` → `simple type var tuple`). | `q0590` (`find base header`: E1/E2/E2-dual all miss); `q0593` (`how to use simple type var tuple`: E1/E2/E2-dual all miss). |
| **R5: Status code shorthand** | Map `"code NNN"`, `"status NNN"`, `"NNN status"`, `"HTTP NNN"` to canonical key `http_NNN`. | Handles status-code shorthand variants (e.g., `"409 status"`, `"code 409"`) uniformly with RFC/FastAPI status-code passages. |

### Precision guard against conceptual queries (`Q-control`)
- Single-token aliases (from R1 single-segment paths like `/mbox` → `mbox` or R2 leaves like `connection_lost`) are indexed **only** if they are not common English words (specifically, `len(alias) >= 5` and corpus lowercase document frequency `<= 50`), preventing false-positive firing on conceptual queries.
- Multi-word phrase aliases (R3, R4, multi-segment R1/R2) require an **exact contiguous n-gram match** in the query, keeping precision high and ensuring zero regression on `Q-control`.

## Ablation Variant `I_raw` (for E8 — no normalization)

- Indexes raw `d["surface"]` strings as extracted (case-sensitive, keeping `()`, trailing `/`, and unnormalized status phrases like `"409 Conflict"` vs `"HTTP 409"`). No partial-alias rules are applied.
