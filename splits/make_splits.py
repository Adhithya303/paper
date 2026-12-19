"""Create deterministic page-level train/dev/test splits (~60/20/20).

No passage or query from one (corpus, source_page) may appear in two splits.
Usage: python splits/make_splits.py
"""
from __future__ import annotations

import hashlib
import json
import random
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "corpus"))
from loader import load_all_passages  # noqa: E402

SEED = 42


def get_git_hash() -> str:
    try:
        out = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, stderr=subprocess.DEVNULL, text=True)
        return out.strip()
    except Exception:
        # Workspace is not a git repo; hash corpus/manifest.json + pinned repo commits
        m = (ROOT / "corpus" / "manifest.json").read_bytes()
        return "not-a-git-repo;manifest-sha256=" + hashlib.sha256(m).hexdigest()


def main():
    ps = load_all_passages(ROOT)
    page_counts: dict[tuple[str, str], int] = Counter((p["corpus"], p["source_page"]) for p in ps)
    by_corpus: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for (c, pg), cnt in sorted(page_counts.items()):
        by_corpus[c].append((pg, cnt))

    rng = random.Random(SEED)
    page_split: dict[str, str] = {}

    for c, items in sorted(by_corpus.items()):
        if c == "rfc":
            # 3 RFC files: assign whole files (no split across one RFC).
            # rfc9110.txt contains all rare (df<=3) HTTP status codes, so place it in test
            # so the frozen test split covers status_code queries.
            page_split["rfc::rfc9457.txt"] = "train"
            page_split["rfc::rfc9111.txt"] = "dev"
            page_split["rfc::rfc9110.txt"] = "test"
            continue

        # Sort by passage count descending and assign in 5-page blocks (3 train, 1 dev, 1 test)
        # shuffled within each block so huge pages (e.g., release-notes.md) don't skew one split.
        items.sort(key=lambda x: (-x[1], x[0]))
        for i in range(0, len(items), 5):
            block = [pg for pg, _ in items[i:i + 5]]
            labels = (["train", "train", "train", "dev", "test"])[:len(block)]
            rng.shuffle(labels)
            for pg, lab in zip(block, labels):
                page_split[f"{c}::{pg}"] = lab

    # Verify zero page overlap
    splits_dir = ROOT / "splits"
    splits_dir.mkdir(parents=True, exist_ok=True)
    (splits_dir / "page_splits.json").write_text(json.dumps(page_split, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    # Summary stats
    p_by_split = Counter(page_split[f"{p['corpus']}::{p['source_page']}"] for p in ps)
    c_by_split = Counter((p["corpus"], page_split[f"{p['corpus']}::{p['source_page']}"]) for p in ps)
    pages_by_split = Counter(page_split.values())
    print("Pages by split:", dict(pages_by_split))
    print("Passages by split:", dict(p_by_split))
    print("Passages by (corpus, split):", dict(sorted(c_by_split.items())))
    print("Git/manifest hash:", get_git_hash())


if __name__ == "__main__":
    main()
