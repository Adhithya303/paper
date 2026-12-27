"""Build Week 2 corpora: FastAPI (with docs_src inlining), CPython v3.13.9 (.rst), and RFCs (offsets only).

Usage: python corpus/build_corpus.py
"""
from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "extraction"))
from extractor import extract  # noqa: E402
from download_rfcs import PINNED_RFCS, ensure_rfcs  # noqa: E402

SEED = 42
MIN_TOK = 100
MAX_TOK = 400
PYTHON_PASSAGE_CAP = 10000

# ---------------------------------------------------------------- helpers
def window_sections(sections: list[tuple[str, int, int]], raw: str) -> list[tuple[str, int, int]]:
    """Merge sections < MIN_TOK forward and window sections > MAX_TOK, preserving exact char offsets into `raw`."""
    merged: list[tuple[str, int, int]] = []
    cur_h, cur_s, cur_e = None, None, None
    for h, s, e in sections:
        if not raw[s:e].strip():
            continue
        if cur_s is None:
            cur_h, cur_s, cur_e = h, s, e
        else:
            cur_e = e
        if len(raw[cur_s:cur_e].split()) >= MIN_TOK:
            merged.append((cur_h, cur_s, cur_e))
            cur_h, cur_s, cur_e = None, None, None
    if cur_s is not None:
        if merged and len(raw[cur_s:cur_e].split()) < MIN_TOK:
            ph, ps, _ = merged[-1]
            merged[-1] = (ph, ps, cur_e)
        else:
            merged.append((cur_h, cur_s, cur_e))

    out: list[tuple[str, int, int]] = []
    for h, s, e in merged:
        seg = raw[s:e]
        tok_spans = [m.span() for m in re.finditer(r"\S+", seg)]
        if len(tok_spans) <= MAX_TOK:
            out.append((h, s, e))
        else:
            for i in range(0, len(tok_spans), MAX_TOK):
                chunk = tok_spans[i:i + MAX_TOK]
                if len(chunk) < 25 and out:
                    ph, ps, _ = out[-1]
                    out[-1] = (ph, ps, s + chunk[-1][1])
                    continue
                cs = s + chunk[0][0]
                ce = s + chunk[-1][1]
                out.append((h, cs, ce))
    return out


# ---------------------------------------------------------------- FastAPI
INCLUDE_RE = re.compile(r"\{\*\s*([^\s*]+)(.*?)\*\}")
MD_HEADING = re.compile(r"^(#{1,4})\s+(.*)$")


def inline_fastapi_includes(text: str, repo_root: Path) -> tuple[str, list[str]]:
    """Resolve {* ../../docs_src/... *} directives, returning (resolved_text, inlined_files)."""
    inlined: list[str] = []

    def repl(m: re.Match) -> str:
        rel_raw = m.group(1)
        opts = m.group(2) or ""
        idx = rel_raw.find("docs_src/")
        if idx == -1:
            return ""
        rel_clean = rel_raw[idx:]
        fpath = repo_root / rel_clean
        if not fpath.exists():
            return ""
        code_lines = fpath.read_text(encoding="utf-8", errors="ignore").splitlines()
        ln_m = re.search(r"ln\[(\d+):(\d+)\]", opts)
        if ln_m:
            a, b = int(ln_m.group(1)), int(ln_m.group(2))
            code_lines = code_lines[max(0, a - 1):b]
        inlined.append(rel_clean)
        ext = fpath.suffix.lstrip(".") or "python"
        return f"\n```{ext}\n" + "\n".join(code_lines) + "\n```\n"

    # strip YAML frontmatter & inline HTML tags while keeping code blocks intact
    text = re.sub(r"^---\n.*?\n---\n", "", text, flags=re.S)
    resolved = INCLUDE_RE.sub(repl, text)
    return resolved, sorted(set(inlined))


def build_fastapi(repo_root: Path) -> tuple[list[dict], dict]:
    docs_root = repo_root / "docs" / "en" / "docs"
    passages = []
    pages = sorted(docs_root.rglob("*.md"))
    total_inlined_blocks = 0

    for page_path in pages:
        rel = page_path.relative_to(docs_root).as_posix()
        raw = page_path.read_text(encoding="utf-8", errors="ignore")
        resolved, inlined_files = inline_fastapi_includes(raw, repo_root)
        total_inlined_blocks += len(inlined_files)

        # find heading char offsets
        lines = resolved.splitlines(keepends=True)
        offsets = []
        pos = 0
        in_code = False
        for ln in lines:
            if ln.strip().startswith("```"):
                in_code = not in_code
            m = None if in_code else MD_HEADING.match(ln)
            if m:
                offsets.append((m.group(2).strip(), pos))
            pos += len(ln)

        sections = []
        if not offsets:
            sections.append((rel, 0, len(resolved)))
        else:
            if offsets[0][1] > 0:
                sections.append((rel, 0, offsets[0][1]))
            for i, (h, start) in enumerate(offsets):
                end = offsets[i + 1][1] if i + 1 < len(offsets) else len(resolved)
                sections.append((h, start, end))

        for idx, (h, cs, ce) in enumerate(window_sections(sections, resolved)):
            txt = resolved[cs:ce].strip()
            if not txt:
                continue
            ids = extract(txt)
            passages.append({
                "passage_id": f"fastapi::{rel}::p{idx:03d}",
                "corpus": "fastapi",
                "source_page": rel,
                "section_heading": h,
                "char_start": cs,
                "char_end": ce,
                "n_tokens": len(txt.split()),
                "inlined_files": inlined_files,
                "text": txt,
                "identifiers_extracted": ids,
            })

    stats = {
        "pages": len(pages),
        "passages": len(passages),
        "pages_with_inlined_code": sum(1 for p in {x["source_page"] for x in passages if x["inlined_files"]}),
        "total_unique_inlined_per_page": total_inlined_blocks,
    }
    return passages, stats


# ---------------------------------------------------------------- Python (.rst)
RST_ADORN = set("=-~^\"'#*+`:.")


def is_rst_adorn(line: str) -> str | None:
    s = line.strip()
    if len(s) >= 3 and len(set(s)) == 1 and s[0] in RST_ADORN:
        return s[0]
    return None


def split_rst_sections(raw: str, default_heading: str) -> list[tuple[str, int, int]]:
    """Split a Sphinx/reStructuredText document by underline and overline+underline headings."""
    lines = raw.splitlines(keepends=True)
    starts = []
    pos = 0
    for ln in lines:
        starts.append(pos)
        pos += len(ln)

    headings: list[tuple[str, int]] = []
    i = 0
    n = len(lines)
    while i < n:
        # Case 1: overline + title + underline
        if i + 2 < n and is_rst_adorn(lines[i]) and lines[i + 1].strip() and is_rst_adorn(lines[i + 2]) == is_rst_adorn(lines[i]):
            if len(lines[i].strip()) >= len(lines[i + 1].strip()):
                headings.append((lines[i + 1].strip(), starts[i]))
                i += 3
                continue
        # Case 2: title + underline (previous line blank or start of file, title not indented)
        if i + 1 < n and lines[i].strip() and not lines[i][0].isspace() and is_rst_adorn(lines[i + 1]):
            if len(lines[i + 1].strip()) >= len(lines[i].strip()) and (i == 0 or not lines[i - 1].strip()):
                headings.append((lines[i].strip(), starts[i]))
                i += 2
                continue
        i += 1

    sections = []
    if not headings:
        sections.append((default_heading, 0, len(raw)))
    else:
        if headings[0][1] > 0:
            sections.append((default_heading, 0, headings[0][1]))
        for j, (h, s) in enumerate(headings):
            e = headings[j + 1][1] if j + 1 < len(headings) else len(raw)
            sections.append((h, s, e))
    return sections


def build_python_docs(cpython_root: Path) -> tuple[list[dict], dict]:
    doc_root = cpython_root / "Doc"
    pages = sorted(list((doc_root / "library").glob("*.rst")) + list((doc_root / "reference").glob("*.rst")))
    by_page: dict[str, list[dict]] = {}
    raw_total = 0

    for page_path in pages:
        rel = page_path.relative_to(doc_root).as_posix()
        raw = page_path.read_text(encoding="utf-8", errors="ignore")
        secs = split_rst_sections(raw, rel)
        page_passages = []
        for idx, (h, cs, ce) in enumerate(window_sections(secs, raw)):
            txt = raw[cs:ce].strip()
            if not txt:
                continue
            page_passages.append({
                "passage_id": f"python::{rel}::p{idx:03d}",
                "corpus": "python",
                "source_page": rel,
                "section_heading": h,
                "char_start": cs,
                "char_end": ce,
                "n_tokens": len(txt.split()),
                "text": txt,
            })
        if page_passages:
            by_page[rel] = page_passages
            raw_total += len(page_passages)

    # Cap at ~PYTHON_PASSAGE_CAP by sampling whole pages (deterministic)
    page_names = sorted(by_page.keys())
    sampled = False
    if raw_total > PYTHON_PASSAGE_CAP:
        sampled = True
        rng = random.Random(SEED)
        rng.shuffle(page_names)
        kept_pages = []
        count = 0
        for pn in page_names:
            if count + len(by_page[pn]) > PYTHON_PASSAGE_CAP and count > 0:
                continue
            kept_pages.append(pn)
            count += len(by_page[pn])
            if count >= PYTHON_PASSAGE_CAP - 50:
                break
        kept_pages.sort()
    else:
        kept_pages = page_names

    passages = []
    for pn in kept_pages:
        for p in by_page[pn]:
            p["identifiers_extracted"] = extract(p["text"])
            passages.append(p)

    stats = {
        "total_pages_parsed": len(pages),
        "raw_passages_measured": raw_total,
        "sampled_whole_pages": sampled,
        "kept_pages": len(kept_pages),
        "kept_passages": len(passages),
    }
    return passages, stats


# ---------------------------------------------------------------- RFCs (offsets only)
RFC_HEADING = re.compile(r"^(?:(\d+(?:\.\d+)*\.)\s{1,3}(\S.*)|(Appendix\s+[A-Z]\.)\s{1,3}(\S.*))$")


def build_rfcs(rfc_dir: Path) -> tuple[list[dict], dict]:
    paths = ensure_rfcs(rfc_dir)
    offsets_records = []
    per_rfc = {}

    for fname in sorted(paths.keys()):
        fpath = paths[fname]
        raw = fpath.read_text(encoding="utf-8", errors="ignore")
        lines = raw.splitlines(keepends=True)
        starts = []
        pos = 0
        for ln in lines:
            starts.append(pos)
            pos += len(ln)

        # Skip Table of Contents: TOC lines have dot leaders like ".... 12"
        headings = []
        for i, ln in enumerate(lines):
            if "...." in ln:
                continue
            m = RFC_HEADING.match(ln.rstrip("\r\n"))
            if m:
                h = ln.strip()
                headings.append((h, starts[i]))

        sections = []
        if not headings:
            sections.append((fname, 0, len(raw)))
        else:
            for j, (h, s) in enumerate(headings):
                e = headings[j + 1][1] if j + 1 < len(headings) else len(raw)
                sections.append((h, s, e))

        # Stop before References / Authors' Addresses boilerplate if desired? Keep all numbered sections.
        rfc_count = 0
        for idx, (h, cs, ce) in enumerate(window_sections(sections, raw)):
            txt = raw[cs:ce].strip()
            if not txt:
                continue
            ids = extract(txt)
            # NO text field stored in rfc_offsets.jsonl (IETF TLP)
            offsets_records.append({
                "passage_id": f"rfc::{fname}::p{idx:03d}",
                "corpus": "rfc",
                "source_page": fname,
                "section_heading": h,
                "char_start": cs,
                "char_end": ce,
                "n_tokens": len(txt.split()),
                "identifiers_extracted": ids,
            })
            rfc_count += 1
        per_rfc[fname] = rfc_count

    stats = {"files": len(paths), "passages_per_rfc": per_rfc, "passages": len(offsets_records)}
    return offsets_records, stats


def main():
    out_dir = ROOT / "corpus"
    out_dir.mkdir(parents=True, exist_ok=True)

    print("Building FastAPI corpus (with docs_src inlining)...")
    fa_passages, fa_stats = build_fastapi(ROOT / "data" / "fastapi")
    with (out_dir / "fastapi_passages.jsonl").open("w", encoding="utf-8") as f:
        for p in fa_passages:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    print("  FastAPI:", fa_stats)

    print("Building Python v3.13.9 corpus...")
    py_passages, py_stats = build_python_docs(ROOT / "data" / "cpython")
    with (out_dir / "python_passages.jsonl").open("w", encoding="utf-8") as f:
        for p in py_passages:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    print("  Python:", py_stats)

    print("Building RFC offsets (NO chunked text stored)...")
    rfc_offsets, rfc_stats = build_rfcs(ROOT / "data" / "rfc")
    with (out_dir / "rfc_offsets.jsonl").open("w", encoding="utf-8") as f:
        for p in rfc_offsets:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    print("  RFCs:", rfc_stats)

    manifest = {
        "seed": SEED,
        "min_tokens": MIN_TOK,
        "max_tokens": MAX_TOK,
        "python_passage_cap": PYTHON_PASSAGE_CAP,
        "corpora": {
            "fastapi": {
                "license": "MIT",
                "repo": "https://github.com/fastapi/fastapi",
                "commit": "be154114d8e42cb8700f6da5e674581ee45acca0",
                "tag": "0.168.3",
                "output_file": "corpus/fastapi_passages.jsonl",
                "stats": fa_stats,
            },
            "python": {
                "license": "PSF License Agreement (code examples 0BSD)",
                "repo": "https://github.com/python/cpython",
                "commit": "8183fa5e3f78ca6ab862de7fb8b14f3d929421e0",
                "tag": "v3.13.9",
                "output_file": "corpus/python_passages.jsonl",
                "stats": py_stats,
            },
            "rfc": {
                "license": "IETF Trust Legal Provisions (TLP); chunked text NOT redistributed",
                "source": "https://www.rfc-editor.org/rfc/rfc{9110,9111,9457}.txt",
                "sha256": PINNED_RFCS,
                "output_file": "corpus/rfc_offsets.jsonl",
                "download_script": "corpus/download_rfcs.py",
                "stats": rfc_stats,
            },
        },
        "total_passages": len(fa_passages) + len(py_passages) + len(rfc_offsets),
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("Total passages across all 3 corpora:", manifest["total_passages"])


if __name__ == "__main__":
    main()
