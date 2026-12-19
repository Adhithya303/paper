"""Download IETF RFCs 9110, 9111, 9457 and verify pinned SHA-256 hashes.

Per IETF Trust Legal Provisions (TLP), we distribute this script, hashes, and
section offsets (`corpus/rfc_offsets.jsonl`), NOT chunked RFC text.
"""
from __future__ import annotations

import hashlib
import urllib.request
from pathlib import Path

PINNED_RFCS = {
    "rfc9110.txt": "21C1CDCE6AB0E5509B04D84A28000836C7A087CF786EFE6F04877EBFFF47232A",
    "rfc9111.txt": "AEB52ADB3279D5F23DAE34F68AF11BD5CEF0A0AFF7FFCD014C9CA93C5302CF3E",
    "rfc9457.txt": "F2B3DB92FB0BF3489CB3841A0DA0C0D88DFF40797B64D40B6123085183886C7B",
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def ensure_rfcs(out_dir: Path = Path("data/rfc")) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {}
    for fname, expected in PINNED_RFCS.items():
        dest = out_dir / fname
        if not dest.exists():
            url = f"https://www.rfc-editor.org/rfc/{fname}"
            urllib.request.urlretrieve(url, dest)
        actual = sha256_file(dest)
        if actual != expected:
            raise ValueError(f"SHA-256 mismatch for {fname}: got {actual}, expected {expected}")
        paths[fname] = dest
    return paths


if __name__ == "__main__":
    p = ensure_rfcs()
    for k, v in p.items():
        print(f"OK {k} ({v.stat().st_size} bytes) {PINNED_RFCS[k]}")
