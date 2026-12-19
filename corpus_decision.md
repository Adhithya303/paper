# Corpus Decision — Paper A, Week 1

## Chosen corpora

| Corpus | Role | License | Pinned version | Passages (section split, 100–400 whitespace tokens) |
|---|---|---|---|---|
| **FastAPI documentation** (`docs/en/docs/**/*.md`, English only) | **Pilot corpus (used in Step 3)**; main corpus | MIT (repo `LICENSE`, © Sebastián Ramírez) | github.com/fastapi/fastapi, commit `be154114d8e42cb8700f6da5e674581ee45acca0` (tag `0.168.3`, committed 2026-12-17) | **786 passages from 159 pages, measured** by `pilot/tokenizer_pilot.py`. Includes release notes and community pages; those are kept as distractors but never used to generate queries. |
| **Python documentation** (`Doc/**/*.rst`, CPython) | Second corpus (more functions and snake_case, library reference) | PSF License Agreement for the docs; code examples also under the 0BSD-style "Zero-Clause BSD" grant (check `Doc/license.rst` at the pinned tag) | github.com/python/cpython, tag `v3.13.9`, commit `8183fa5e3f78ca6ab862de7fb8b14f3d929421e0` (from `git ls-remote`) | **Not measured yet.** Rough estimate is about 10k–20k passages. It needs an `.rst` heading splitter; measure in Week 2. |
| **IETF RFCs:** RFC 9110 (HTTP Semantics), RFC 9111 (Caching), RFC 9457 (Problem Details) | Third corpus (dense in status codes and header names; mostly conceptual prose) | IETF Trust Legal Provisions (TLP); code components under Revised BSD | RFCs never change once published. Pin by number plus the canonical text at `https://www.rfc-editor.org/rfc/rfc9110.txt` (and so on), with a SHA-256 of each downloaded file | **Not measured yet.** Rough estimate is a few hundred passages per RFC, about 1k total. |

**Not chosen:** MDN (CC-BY-SA 2.5 for prose). It is a good fit for HTTP and URL content, but share-alike plus the size of the repository make it the most expensive option to redistribute.

## Licensing concerns about redistribution

- **FastAPI (MIT):** Low risk. You may redistribute passages if you keep the copyright and license notice.
- **Python docs (PSF):** Low risk. Redistribution is allowed if the PSF license text is included. Check the exact wording of `Doc/license.rst` at the pinned tag (not checked here).
- **RFCs (IETF TLP §3):** **Possible concern.** You may copy and redistribute RFCs freely *in full and unmodified*. The right to make derivative works of *non-code* text outside the IETF process is limited. A chunked or re-split passage file could count as a derivative work. **Safer:** release the download script, the passage offsets, and the file hashes, not the chunked text.
- **MDN (if used later):** CC-BY-SA. Any redistributed passage set must be CC-BY-SA with attribution, which "infects" a combined dataset release.
- **General:** The queries are generated from the documents. A query file that quotes identifiers only is a minimal excerpt and should be fine, but **I have not checked this legally; it is an assumption**.

## Data obtained for the pilot

`data/fastapi` is a sparse, depth-1 clone of the commit above with only `docs/en/docs` checked out. The `docs_src/` code files included through `{* ... *}` directives were **not** fetched, so code blocks that are pulled in by include are missing from the passages. The pilot therefore measures prose plus inline code only.
