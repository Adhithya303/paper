"""Identifier extractor v2 (Paper A, Week 2).

Changes vs Week 1 (pilot/tokenizer_pilot.py):
- span-based with priority + overlap removal (status > path > function > snake > camel > acronym),
  so "HTTP 409" no longer also yields acronym "HTTP", and app.get() is not also snake/acronym;
- status codes: "HTTP 409", "status code 409", "status_code=409", "409 status", and "<code> <Reason Phrase>"
  using the official phrases from http.HTTPStatus (e.g. "409 Conflict", "404 (Not Found)");
- functions: name() / name(args) / dotted qualified names (json.dumps, app.get) with or without ();
- camelCase AND PascalCase (>=2 humps), SCREAMING_SNAKE and dunders count as snake_case;
- acronym stoplist: HTTP methods, OK, RFC-2119 keywords, admonition words, roman numerals, single letters;
- explicit normalisation `normalize(type, surface)` -> key; read_root and read_root() -> "read_root".
"""
from __future__ import annotations

import re
from http import HTTPStatus

TYPES = ["status_code", "path", "function", "snake_case", "camelCase", "acronym"]

_PHRASES = {s.value: s.phrase for s in HTTPStatus}
_PHRASE_ALT = "|".join(sorted({re.escape(p) for p in _PHRASES.values()}, key=len, reverse=True))

RE_STATUS = re.compile(
    r"\bHTTP[ _/-]?(?P<a>[1-5]\d\d)\b"
    r"|\bstatus[ _]codes?\s*(?:is\s+|of\s+|=\s*|:\s*)?`?(?P<b>[1-5]\d\d)\b"
    r"|\bstatus\s+(?P<c>[1-5]\d\d)\b"
    r"|\b(?P<d>[1-5]\d\d)\s+status\b"
    rf"|\b(?P<e>[1-5]\d\d)\s+\(?(?P<ph>{_PHRASE_ALT})\)?", re.I)

URL_HOST = re.compile(r"(https?://[\w.\-]+(?::\d+)?)(?=/)")
EXTERNAL_HOST_BEFORE = re.compile(r"https?://(?!localhost|127\.0\.0\.1|0\.0\.0\.0|example)[\w.\-]+(?::\d+)? $")
RE_PATH = re.compile(r"(?<![\w:/.\-<>])(/(?:\{\w+\}|[A-Za-z_][\w.\-]*)(?:/(?:\{\w+(?::\w+)?\}|[\w.\-]+))*/?)")
FILE_EXT = ("py", "md", "txt", "json", "html", "css", "js", "com", "org", "io", "net", "toml", "yaml", "yml",
            "cfg", "png", "jpg", "jpeg", "gif", "svg", "rst", "ini", "sh", "exe", "dev", "edu", "gov")
RE_FUNC = re.compile(r"(?<![\w.])([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)(\((?:[^()\n]{0,60})\))")
RE_DOTTED = re.compile(r"(?<![\w.])([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+)(?![\w(])")
RE_SNAKE = re.compile(r"(?<![\w.])(_{0,2}[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)+_{0,2}|__[a-z][a-z0-9_]*__)(?![\w(])")
RE_CAMEL = re.compile(r"(?<![\w.])([a-z]+(?:[A-Z][a-z0-9]+)+|(?:[A-Z][a-z0-9]+){2,}|[A-Z]{2,}[a-z]{2,}[A-Za-z0-9]*|[A-Z][a-z]+[A-Z]{2,}[A-Za-z0-9]*)(?![\w(])")
RE_ACR = re.compile(r"(?<![\w/.\-])([A-Z][A-Z0-9]{1,6})(s?)(?![\w/\-])")

ACR_STOP = {
    "GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS", "TRACE", "CONNECT", "OK",
    "MUST", "SHOULD", "MAY", "NOT", "REQUIRED", "SHALL", "RECOMMENDED", "OPTIONAL",
    "NOTE", "TODO", "TIP", "INFO", "WARNING", "DANGER", "CHECK", "AND", "OR", "THE", "IF", "IS", "IT",
    "II", "III", "IV", "VI", "VII", "VIII", "IX", "XI", "XII", "US", "ID", "IDS",
}
DOTTED_STOP = {"e.g", "i.e", "etc", "vs", "a.k.a", "u.s"}
CAMEL_STOP = {"FastAPI", "JavaScript", "TypeScript", "GitHub", "GitLab", "PyPI", "PyCharm", "YouTube",
              "LinkedIn", "MacOS", "iOS", "PostgreSQL", "MySQL", "SQLite", "MongoDB", "WebSocket",
              "WebSockets", "OpenAPI", "JupyterLab", "VSCode", "PowerShell", "McDonald"}
FUNC_PROSE_STOP = re.compile(r"^\((?:s|es|ies|or|and|e\.g\..*|i\.e\..*|see .*)\)$", re.I)


def normalize(typ: str, s: str) -> str:
    """Explicit, tested normalisation rule. Keys are what E2 indexes and what gold labels compare on."""
    if typ == "status_code":
        return "http_" + re.search(r"[1-5]\d\d", s).group(0)
    if typ == "path":
        return s.lower().rstrip("./") or "/"
    if typ == "function":
        return re.sub(r"\(.*\)$", "", s).lower()
    if typ == "acronym":
        return re.sub(r"s$", "", s).lower() if len(s) > 2 and s[-1] == "s" and s[:-1].isupper() else s.lower()
    return s.lower()


def expose_paths(text: str) -> str:
    return URL_HOST.sub(r"\1 ", text)


def extract(text: str, drop_external_paths: bool = True):
    """Return list of dicts {type, surface, key, start, end} (offsets into `text`)."""
    taken = []  # list of (start, end)
    out = []

    def free(a, b):
        return all(b <= s or a >= e for s, e in taken)

    def add(typ, a, b, surface):
        if not free(a, b):
            return
        taken.append((a, b))
        out.append({"type": typ, "surface": surface, "key": normalize(typ, surface), "start": a, "end": b})

    for m in RE_STATUS.finditer(text):
        code = next(g for g in (m.group("a"), m.group("b"), m.group("c"), m.group("d"), m.group("e")) if g)
        if m.group("e") and _PHRASES.get(int(code), "").lower() != (m.group("ph") or "").lower():
            continue
        add("status_code", m.start(), m.end(), m.group(0))

    # paths: run on a host-exposed copy, map offsets back (expose only inserts spaces after hosts)
    exposed = expose_paths(text)
    shift_map, j = [], 0
    for i, ch in enumerate(exposed):  # map exposed index -> original index
        shift_map.append(j)
        if j < len(text) and text[j] == ch:
            j += 1
    for m in RE_PATH.finditer(exposed):
        s = m.group(1).rstrip(".,;:")
        a = shift_map[m.start(1)]
        if len(s) < 3 or re.fullmatch(r"/[\d/]+", s) or s.lower().endswith(tuple("." + e for e in FILE_EXT if e not in ("json", "css", "js", "html"))):
            continue
        if drop_external_paths and EXTERNAL_HOST_BEFORE.search(exposed[max(0, m.start(1) - 80):m.start(1)]):
            continue
        add("path", a, a + len(s), s)

    for m in RE_FUNC.finditer(text):
        name, args = m.group(1), m.group(2)
        if FUNC_PROSE_STOP.match(args) or name.lower() in DOTTED_STOP:
            continue
        if args != "()" and not (("_" in name) or ("." in name) or re.search(r"[a-z][A-Z]", name)
                                 or re.fullmatch(r"\(\s*[\w\"'.,=\s\[\]{}*]*\)", args)):
            continue
        if args != "()" and re.search(r"\s{2,}|\b(the|a|an|which|that|or|and|see)\b", args):
            continue  # prose parenthetical, e.g. "server (see below)"
        add("function", m.start(1), m.end(1) + (2 if args == "()" else 0),
            name + ("()" if args == "()" else ""))

    for m in RE_DOTTED.finditer(text):
        s = m.group(1)
        last = s.rsplit(".", 1)[-1].lower()
        if s.lower() in DOTTED_STOP or last in FILE_EXT or re.fullmatch(r"[\d.]+", s) or s[0].isdigit():
            continue
        if re.fullmatch(r"(?:[A-Z][a-z]+\.)+[A-Z][a-z]+", s):  # "Hello.World" sentence-ish
            continue
        add("function", m.start(1), m.end(1), s)

    for m in RE_SNAKE.finditer(text):
        add("snake_case", m.start(1), m.end(1), m.group(1))

    for m in RE_CAMEL.finditer(text):
        s = m.group(1)
        if s in CAMEL_STOP:
            continue
        add("camelCase", m.start(1), m.end(1), s)

    for m in RE_ACR.finditer(text):
        core = m.group(1)
        if core in ACR_STOP or not re.search(r"[A-Z].*[A-Z]", core) or core.isdigit():
            continue
        add("acronym", m.start(1), m.end(2), core + m.group(2))

    out.sort(key=lambda d: d["start"])
    return out


# ---------------------------------------------------------------- tokenizers (shared by corpus + queries)
WORD = re.compile(r"(?u)\b\w\w+\b")


def tok_default(text: str, stop: set) -> list[str]:
    """E1: bm25s default-equivalent (lowercase, \\b\\w\\w+\\b, stopwords)."""
    return [w for w in WORD.findall(text.lower()) if w not in stop]


def tok_identifier(text: str, stop: set, dual: bool = False) -> list[str]:
    """E2 / E2-dual: identifier spans -> one normalised key token (+ sub-words if dual)."""
    toks, last = [], 0
    for d in extract(text, drop_external_paths=False):
        toks += tok_default(text[last:d["start"]], stop)
        toks.append(d["key"])
        if dual:
            toks += tok_default(d["surface"], stop)
        last = d["end"]
    toks += tok_default(text[last:], stop)
    return toks
