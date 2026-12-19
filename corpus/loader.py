"""Load all passages across FastAPI, Python, and RFCs (reconstructing RFC text on the fly from offsets)."""
from __future__ import annotations

import json
from pathlib import Path

from download_rfcs import ensure_rfcs


def load_all_passages(root: Path = Path(".")) -> list[dict]:
    corpus_dir = root / "corpus"
    out: list[dict] = []
    for fname in ("fastapi_passages.jsonl", "python_passages.jsonl"):
        with (corpus_dir / fname).open("r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    out.append(json.loads(line))

    rfc_paths = ensure_rfcs(root / "data" / "rfc")
    rfc_raw = {k: p.read_text(encoding="utf-8", errors="ignore") for k, p in rfc_paths.items()}
    with (corpus_dir / "rfc_offsets.jsonl").open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            raw = rfc_raw[rec["source_page"]]
            rec["text"] = raw[rec["char_start"]:rec["char_end"]].strip()
            out.append(rec)
    return out
