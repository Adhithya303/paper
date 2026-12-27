# Manuscript audit and correction record

The editable manuscript is based on the supplied revised DOCX. Word rendered six pages with the original two-column sections, native numbering, author block and editable tables. Fill the four email placeholders before submission. Conference-specific compliance beyond the provided template was not independently certified.

## Review checklist

1. Replaced Figure 2 with observed target ranks for q0631 (pair 15, E6 2) and q0672 (pair 3, E6 5). The figure, caption and discussion use the same rankings.
2. Corrected the matched-system reference to Table XIII. Table XIV reports contextual queries.
3. The provenance record identifies AI-authored queries. Twenty base queries came from the auxiliary 32 and produced 120 paired rows. No independently authored developer sample was present.
4. Recomputed both sides at each k. Partial differences changed from the unmatched +0.2790 to +0.2724 at k = 60. Pooled differences changed from +0.2060 to +0.1918. At k = 20 they remain +0.2286 and +0.1568.
5. Removed preregistration and first-use assertions. Dated files in one commit cannot demonstrate prospective registration. Earlier baseline scripts evaluate test data.
6. Removed editorial instructions and unsupported implementation commentary.
7. Documented shared rules, AI exposure to targets and incomplete relevance. Every qrel has one binary target. The paper previously described unimplemented graded judgments. Resampling by page preserves the main direction. RFC 9110 supplies 69 test queries.
8. Reported the higher partial score without dense retrieval (0.7914 versus 0.7614) and its paraphrase and control costs.
9. Preserved the original 26/30 activation rate. With the development-selected guard it fell to 14/30 and to 11/30 on set two. Relative to the matched two-channel system, first-rank changes fell from 11 to 7 and from 7 to 6. Earlier E4 counts mixed tokenizer and k changes with channel effects.
10. Corrected HTTP 499 and reinterpreted the probes as activation diagnostics.
11. Reran paired inference, checked ten matched contrasts from individual scores, verified the eight-test Holm calculation and added a page-cluster sensitivity analysis. Intervals are pointwise and the test family is exploratory.
12. Removed the noninferiority claim. The matched control difference was −0.0123 with interval [−0.0369, 0.0000]. The historical C8 label in the raw Week 4 export describes an ordinary two-sided comparison against E1.
13. Checked 928 target assignments, file hashes, split membership, query overlap and stress-set linkage. Reran the extractor, baselines, development sweep, frozen evaluation, robustness tests, matched controls and guard selection. Independently recovered all four metrics across 40 matched-run system/slice rows from saved rankings.
14. Anonymous GitHub API lookup returned [2443860](https://github.com/Adhithya303/paper/commit/2443860bdd5e6d4d077133a648a806a8c7156fcf). The corrected analysis is local and has not been published. The supplied embedding matrices passed dimension and norm checks. They were reused, so a clean rebuild of the source corpora and passage embeddings has not been demonstrated.
15. Regenerated all three figures with a single Word caption each.
16. Kept Table XVI in one column and checked pagination in Word.
17. Standardized scores, differences and interval endpoints to four decimals. Timing and percentages use separate precision.
18. Condensed discussion, limitations and conclusion.
19. Checked the nine original bibliographic records and added four sources. Links follow below.
20. Separated and labeled all four research questions.
21. Shortened the abstract and included adverse results.
22. Removed the conference submission line.
23. Retained four email placeholders at the author's request.
24. Framed the contribution as isolating the incremental effect of identifier evidence under matched fusion, including when the effect reverses.

## Replication notes

The Week 2 and Week 4 CSVs matched archived rows. Week 3 differences affected only weighted E7 variants (22 development rows, five test rows, 15 contrasts). The highlighted E7 changed from 0.8025 to 0.8024 on development IDQ and 0.8051 to 0.8047 on test IDQ. Its candidate union uses an unordered set. Hash seed 42 was fixed for this run. The exact cause of historical differences cannot be established from the archive. E6 was unchanged. CPU cost rows are new measurements. The dense build measures FAISS loading only. No encoder training was performed.

The original top-100 lexical lists can include zero scores. The additional positive-only run retained the partial gain (+0.2215). The frozen results remain separately labeled. The archive includes individual rankings, per-query scores, verification output, figure sources and corrected experiment scripts. Original tracked data and scripts remain untouched.

## Reference checks in manuscript order

[1. BM25](https://ir.webis.de/anthology/publications/rec%2Bjournals%2Bftir%2BRobertsonZ09) · [2. DPR](https://aclanthology.org/2020.emnlp-main.550/) · [3. RRF](https://ir.webis.de/anthology/publications/rec%2Bconf%2Bsigir%2BCormackCB09) · [4. Query-Adaptive Hybrid Search](https://www.mdpi.com/2504-4990/8/4/91) · [5. Adaptive-RAG](https://aclanthology.org/2024.naacl-long.389/) · [6. Multimodal fusion](https://www.ee.columbia.edu/ln/dvmm/publicationPage/Publi/kennedy2008qaf.html) · [7. Embeddings vs. Grep](https://arxiv.org/abs/2611.20455) · [8. Adaptive q-Log Odds](https://arxiv.org/abs/2605.18561) · [9. BEIR](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/65b9eea6e1cc6bb9f0cd2a47751a186f-Abstract-round2.html) · [10. InPars](https://arxiv.org/abs/2202.05144) · [11. Significance testing](https://aclanthology.org/P18-1128/) · [12. Holm](https://www.ime.usp.br/~abe/lista/pdf4R8xPVzCnX.pdf) · [13. Error 499](https://developers.cloudflare.com/support/troubleshooting/http-status-codes/4xx-client-error/error-499/).
