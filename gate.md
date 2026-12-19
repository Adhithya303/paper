# Gate — Paper A (identifier channel go/no-go)

**Status: FIXED.** Written 2026-12-18, before any Week 2 result was computed. Do not edit the thresholds below; changes go only in the dated *Amendments* section at the bottom, with the reason.

## Definitions (pre-registered)

- **Split used for the decision:** the frozen **test** split (`splits/test_ids.txt`). Dev is used only for sanity checks.
- **Identifier-query set (IDQ):** all test queries of type Q-exact, Q-partial and Q-paraphrase, pooled. Per-type numbers are reported but do not drive the decision.
- **Control set:** all test Q-control queries.
- **Miss:** the single relevant passage is not in the top 10 (recall@10 = 0).
- **E1 misses (M1):** IDQ queries missed by E1 (BM25, default tokenizer).
- **Closure(X):** the fraction of M1 that configuration X retrieves in its top 10.
- **"The identifier-preserving tokenizer (E2)":** evaluated separately as **E2** (whole-token) and **E2-dual** (whole token plus sub-words). *Pre-registered choice:* the NO-GO clause triggers if **either** satisfies it. Either one would be a cheap tokenization fix that makes a separate channel unnecessary; this is the Radha & Goktas (arXiv:2605.18561) hypothesis carried over to documentation.
- **Primary condition:** template words (`what, does, mean, find, how, use, where, documented, is, to`) are removed as stopwords, because Week 1 showed they cause noise. The condition *without* that list is reported alongside as a secondary condition.
- **Control regression of X:** R@10_control(E1) − R@10_control(X), in percentage points.

## Decision rule

1. **Regression rule (applied first, to every configuration, including Week 3 ones):** any configuration that loses **more than 5 points** of control recall@10 against E1 is **rejected**, whatever its identifier gains.
2. **NO-GO:** if E2 or E2-dual reaches **Closure ≥ 80%** on M1 **and** has no conceptual-query regression (see Conflict C1 below). Then: drop the identifier channel and reframe as a tokenization study.
3. **GO:** if (a) **both** E2 and E2-dual leave **≥ 25% of M1 open** (Closure ≤ 75%), **and** (b) the best Week 3 identifier channel beats RRF(BM25, dense) on IDQ nDCG@10, with the 95% paired-bootstrap CI (10,000 resamples) excluding zero, and is not rejected by rule 1.
4. **MARGINAL:** everything else. The report must list the specific evidence needed.

The thresholds no longer overlap: Closure ≥ 80% leads to NO-GO, Closure ≤ 75% can lead to GO, and 75–80% is always MARGINAL.

## Conflicts and ambiguities found while writing this (reported, not silently resolved)

- **C1. "Without any conceptual-query regression" vs. the 5-point tolerance.**
  - *Literal reading (primary):* NO-GO needs control R@10 of the tokenizer ≥ control R@10 of E1, a difference of 0 or better.
  - *Lenient reading (secondary):* a difference of up to 5 points is acceptable.
  - Both are reported. If the two readings disagree, the outcome is **MARGINAL** and is flagged.
- **C2. GO depends on a Week 3 result.** In Week 2, GO clause (b) cannot be evaluated. So the strongest possible Week 2 outcome is **"GO clause (a) met; (b) pending"**, which is formally **MARGINAL** until Week 3.
- **C3. Small denominators.** If |M1| < 10, the Closure estimate is unreliable. The rule is still applied as written, but the report must flag the decision as low-confidence.

## Week 1 result, recorded under this rule

**MARGINAL, leaning NO-GO.**
- **Main run:** E1 missed 7 of 50 queries; E2 fixed 2 of 7 (Closure 28.6%), leaving 71% open. That meets GO clause (a); clause (b) was untested, so the result is MARGINAL.
- **Why it leans NO-GO:**
  1. 6 of 7 E1 misses came from template words matching a page titled "What Does Deployment Mean", not from identifier problems.
  2. E2 was worse than E1 overall (R@10 0.80 vs 0.86), because `read_root` did not match `read_root()`.
  3. With template stopwords, E1 missed only 2 of 50, and E2-dual fixed 2 of 2 (Closure 100%) with no regressions. That is the NO-GO pattern, but on n = 2.
  4. There was no control set, so the regression clause could not be checked.
- **Consistency check:** The Week 1 summary reported "rule output: GO" under the *old* rule. That old rule had overlapping thresholds and an unreachable MARGINAL outcome. The new label is a re-evaluation under this rule, not a contradiction of the Week 1 numbers.

## Amendments

*(none)*
