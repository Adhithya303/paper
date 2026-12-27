"""Build Step 2 (stress_test.jsonl) and Step 3 (negative_control.jsonl) for Week 4."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "corpus"))
from loader import load_all_passages  # noqa: E402


def swap_case_weird(s: str) -> str:
    return "".join(c.upper() if i % 2 == 0 else c.lower() for i, c in enumerate(s))


def typo_1edit_longest(query: str) -> str:
    """Introduce a single 1-character transposition/deletion into the longest content token (>=5 chars)."""
    toks = query.split()
    best_i = max(range(len(toks)), key=lambda i: len(toks[i]))
    w = toks[best_i]
    if len(w) >= 4:
        # transpose middle two characters (1 edit: transposition/sub)
        m = len(w) // 2
        w_err = w[:m - 1] + w[m] + w[m - 1] + w[m + 1:]
        if w_err == w:
            w_err = w[:-1]  # fallback deletion
        toks[best_i] = w_err
    return " ".join(toks)


def split_linebreak(query: str) -> str:
    """Split the query's identifier/content phrase across a newline (simulating PDF/terminal copy-paste)."""
    toks = query.split()
    mid = max(1, len(toks) // 2)
    # Split a token in half with a newline too
    w = toks[mid]
    if len(w) >= 4:
        toks[mid] = w[:len(w) // 2] + "\n" + w[len(w) // 2:]
        return " ".join(toks)
    return " ".join(toks[:mid]) + "\n" + " ".join(toks[mid:])


PROSE_SYNONYMS = {
    "hw_p01": "the 422 error versus the 426 upgrade error",
    "hw_p02": "the 203 error when a proxy alters the response",
    "hw_p03": "returning the 410 error instead of the 404 error",
    "hw_p04": "retry header sent alongside the 503 error",
    "hw_p05": "the 505 error for unsupported major http protocol version",
    "hw_p06": "fastapi oauth2 bearer endpoint for issuing version one tokens",
    "hw_p07": "subprocess discarding output to null device and process failure exception",
    "hw_p08": "fastapi behind reverse proxy with stripped version one app prefix",
    "hw_p09": "pathlib concrete path subclass for system hosts file",
    "hw_p10": "itertools recipe for alternating elements across several iterables",
    "hw_p11": "passing file descriptors over unix socket using socket level control rights",
    "hw_p12": "traefik proxy configuration without stripped prefix for web services",
    "hw_p13": "itertools batching and flattening nested iterables",
    "hw_p14": "pure path replacing the filename base without changing suffix",
    "hw_p15": "python exception chaining flag to hide prior context",
    "hw_p16": "pathlib directory listing and following symbolic links recursively",
    "hw_p17": "inspecting callable parameters via the special signature attribute",
    "hw_p18": "fastapi optional union of form models discriminated by contact kind",
    "hw_p19": "hashlib listing supported hash names and creating sha256 digest",
    "hw_p20": "sys monitoring callback triggered on python function return event",
}


def non_english_order(query: str) -> str:
    """Reorder tokens into SOV / reversed-modifier order (e.g., Japanese/Hindi-influenced English query order)."""
    toks = query.split()
    if len(toks) <= 2:
        return " ".join(reversed(toks))
    # Move head words to the end (topic-object-verb)
    k = len(toks) // 2
    return " ".join(toks[k:] + toks[:k])


NEGATIVE_CONTROLS = [
    # Fake HTTP status codes (6)
    ("neg_01", "status_code", "HTTP 499", "what does HTTP 499 client closed request mean in fastapi"),
    ("neg_02", "status_code", "HTTP 461", "how to handle HTTP 461 status error in python http client"),
    ("neg_03", "status_code", "HTTP 519", "returning 519 status when upstream quorum times out"),
    ("neg_04", "status_code", "HTTP 478", "when does a proxy send HTTP 478 status code"),
    ("neg_05", "status_code", "HTTP 532", "handling 532 status overload in rfc 9110"),
    ("neg_06", "status_code", "HTTP 444", "nginx style HTTP 444 no response handling"),
    # Invented functions / methods (8)
    ("neg_07", "function", "fastapi.mount_quantum()", "how to use fastapi.mount_quantum() for sub applications"),
    ("neg_08", "function", "os.path.znormalize()", "normalizing unicode paths with os.path.znormalize()"),
    ("neg_09", "function", "asyncio.wait_quorum()", "waiting for majority tasks using asyncio.wait_quorum()"),
    ("neg_10", "function", "hashlib.blake9x()", "computing digests with hashlib.blake9x() in python"),
    ("neg_11", "function", "socket.set_warp_opt()", "configuring low latency sockets via socket.set_warp_opt()"),
    ("neg_12", "function", "ctypes.load_nebula()", "loading shared libraries using ctypes.load_nebula()"),
    ("neg_13", "function", "Path.is_portal()", "checking filesystem mount points with Path.is_portal()"),
    ("neg_14", "function", "itertools.hyperzip()", "combining uneven iterators with itertools.hyperzip()"),
    # Invented URL paths (6)
    ("neg_15", "path", "/v9/telemetry/warp/{zone}", "routing requests to /v9/telemetry/warp/{zone} in fastapi"),
    ("neg_16", "path", "/internal/flux/capacitor", "protecting /internal/flux/capacitor with oauth2 bearer"),
    ("neg_17", "path", "/api/v7/quasar/{orbit_id}", "declaring path parameter on /api/v7/quasar/{orbit_id}"),
    ("neg_18", "path", "/sys/proc/hyperion", "reading process info from /sys/proc/hyperion on linux"),
    ("neg_19", "path", "/graphql/v9/chronos", "streaming responses from /graphql/v9/chronos endpoint"),
    ("neg_20", "path", "/metrics/tachyon/dump", "exporting opentelemetry metrics to /metrics/tachyon/dump"),
    # Invented config / snake_case keys (6)
    ("neg_21", "snake_case", "MAX_HYPER_RETRIES", "setting MAX_HYPER_RETRIES for backoff retries"),
    ("neg_22", "snake_case", "enable_flux_cache", "how does enable_flux_cache affect http caching"),
    ("neg_23", "snake_case", "socket_warp_timeout", "configuring socket_warp_timeout on tcp connections"),
    ("neg_24", "snake_case", "pydantic_astral_mode", "enabling pydantic_astral_mode for strict validation"),
    ("neg_25", "snake_case", "uvicorn_photon_workers", "tuning uvicorn_photon_workers in container deployment"),
    ("neg_26", "snake_case", "ssl_quantum_ciphers", "configuring ssl_quantum_ciphers in python ssl context"),
    # Invented acronyms (4)
    ("neg_27", "acronym", "QTPX", "configuring QTPX transport framing in http"),
    ("neg_28", "acronym", "ZGRPC", "serving ZGRPC endpoints alongside fastapi routes"),
    ("neg_29", "acronym", "XASN9", "parsing XASN9 certificates in python ssl"),
    ("neg_30", "acronym", "VQLB", "using VQLB load balancing with proxy root path"),
]


def main():
    # 1) Build stress_test.jsonl from first 20 hand-written partial test queries
    hw = [json.loads(ln) for ln in (ROOT / "benchmark" / "handwritten_partial_test.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()][:20]
    stress_rows = []
    for item in hw:
        base_q = item["query"]
        qid = item["query_id"]
        variants = [
            ("unperturbed", base_q),
            ("wrong_case", swap_case_weird(base_q)),
            ("typo_1edit", typo_1edit_longest(base_q)),
            ("line_break", split_linebreak(base_q)),
            ("prose_synonym", PROSE_SYNONYMS[qid]),
            ("non_english_order", non_english_order(base_q)),
        ]
        for ptype, qtext in variants:
            stress_rows.append({
                "query_id": f"{qid}__{ptype}",
                "base_query_id": qid,
                "perturbation": ptype,
                "relevant_passage_id": item["relevant_passage_id"],
                "id_type": item["id_type"],
                "query": qtext,
            })

    with (ROOT / "benchmark" / "stress_test.jsonl").open("w", encoding="utf-8") as f:
        for r in stress_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"Wrote {len(stress_rows)} rows to benchmark/stress_test.jsonl (20 base x 6)")

    # 2) Verify every negative-control invented identifier has ZERO occurrences in all 4,467 passages
    ps = load_all_passages(ROOT)
    corpus_lower = "\n".join(p["text"].lower() for p in ps)
    neg_rows = []
    for qid, itype, inv_id, qtext in NEGATIVE_CONTROLS:
        # Check the invented identifier does not appear in corpus
        needle = inv_id.rstrip("()").lower()
        assert needle not in corpus_lower, f"Invented identifier {inv_id} unexpectedly found in corpus!"
        neg_rows.append({
            "query_id": qid,
            "id_type": itype,
            "invented_identifier": inv_id,
            "query": qtext,
        })
    with (ROOT / "benchmark" / "negative_control.jsonl").open("w", encoding="utf-8") as f:
        for r in neg_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"Wrote {len(neg_rows)} verified out-of-corpus queries to benchmark/negative_control.jsonl")


if __name__ == "__main__":
    main()
