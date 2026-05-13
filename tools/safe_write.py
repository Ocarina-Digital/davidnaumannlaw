#!/usr/bin/env python3
"""Atomic write with pre/post validation. Importable + CLI.

Importable:
    from tools.safe_write import safe_write
    safe_write("assets/css/styles.css", new_content, kind="css")
    safe_write("index.html", new_content, kind="html")
    safe_write("assets/js/main.js", new_content, kind="js")
    safe_write("llms.txt", new_content, kind="text")

CLI:
    python tools/safe-write.py <path> [--kind css|html|js|text] < newcontent.txt
    (kind is auto-detected from extension if omitted.)

Refuses to write known-bad content (empty, brace imbalance, mid-rule truncation,
missing closing tags, invalid JSON-LD, syntax errors). Validates BEFORE write,
writes atomically (mkstemp + os.replace), then re-reads from disk and validates
AGAIN. If any step fails, raises SafeWriteError and leaves no partial file.
"""
from __future__ import annotations
import argparse, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

class SafeWriteError(RuntimeError):
    pass

# ---------- helpers ----------
def _strip_css_strings_and_comments(s: str) -> str:
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.DOTALL)
    s = re.sub(r'"(?:\\.|[^"\\])*"', '""', s)
    s = re.sub(r"'(?:\\.|[^'\\])*'", "''", s)
    return s

_SCRIPT_OPEN_RE  = re.compile(r"<script\b([^>]*)>", re.IGNORECASE)
_SCRIPT_CLOSE_RE = re.compile(r"</script\s*>", re.IGNORECASE)
_LDJSON_TYPE_RE  = re.compile(r'type\s*=\s*["\']application/ld\+json["\']', re.IGNORECASE)

def _iter_jsonld_blocks(raw: str):
    pos = 0
    while True:
        m = _SCRIPT_OPEN_RE.search(raw, pos)
        if not m: return
        attrs = m.group(1)
        body_start = m.end()
        cm = _SCRIPT_CLOSE_RE.search(raw, body_start)
        if not cm: return
        body_end = cm.start()
        if _LDJSON_TYPE_RE.search(attrs):
            yield raw[body_start:body_end]
        pos = cm.end()

# ---------- validators ----------
def validate_css(content: str) -> list[str]:
    errs = []
    if not content.strip():
        errs.append("CSS is empty")
        return errs
    stripped = _strip_css_strings_and_comments(content)
    o, c = stripped.count("{"), stripped.count("}")
    if o != c:
        errs.append(f"CSS brace imbalance: {{={o}, }}={c}, delta={o-c}")
    tail = content.rstrip()
    if not tail:
        errs.append("CSS has no non-whitespace content")
        return errs
    last = tail[-1]
    if last not in ("}", "/"):  # */ comment ends with /
        errs.append(f"CSS does not end at a rule boundary; tail={tail[-80:]!r}")
    # Known truncation signatures we've seen previously
    truncation_sigs = [
        "{transform:rotate", "{display:grid", "{position:", "{content:",
        ".sol-result-cta{display", "@keyframes fabIconShake",
    ]
    for sig in truncation_sigs:
        if tail.endswith(sig):
            errs.append(f"CSS tail matches known-truncation signature {sig!r}")
            break
    # Catch dangling at-rule openers
    if re.search(r"@(?:media|keyframes|supports|font-face|import)\b[^{]*$", tail):
        errs.append("CSS ends mid at-rule")
    return errs

def validate_html(content: str) -> list[str]:
    errs = []
    if not content.strip():
        errs.append("HTML is empty")
        return errs
    tail = content.rstrip()
    if not re.search(r"</html\s*>$", tail, flags=re.IGNORECASE):
        errs.append(f"HTML does not end with </html>; tail={tail[-80:]!r}")
    lower = content.lower()
    for tag in ("<head", "</head>", "<body", "</body>"):
        if tag not in lower:
            errs.append(f"HTML missing {tag}")
    # JSON-LD blocks must parse
    for i, blob in enumerate(_iter_jsonld_blocks(content)):
        b = blob.strip()
        if not b: continue
        try:
            json.loads(b)
        except Exception as e:
            errs.append(f"JSON-LD block #{i} invalid: {e}")
    return errs

def validate_js(content: str, path_hint: str = "<stdin>") -> list[str]:
    errs = []
    if not content.strip():
        errs.append("JS is empty")
        return errs
    # If node is on PATH, run node -c on the candidate
    node = shutil.which("node")
    if node:
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False,
                                          encoding="utf-8") as tf:
            tf.write(content); tmp = tf.name
        try:
            r = subprocess.run([node, "-c", tmp], capture_output=True,
                               text=True, timeout=15)
            if r.returncode != 0:
                last = (r.stderr.strip().splitlines() or ["fail"])[-1]
                errs.append(f"node -c failed for {path_hint}: {last}")
        except subprocess.TimeoutExpired:
            errs.append(f"node -c timed out for {path_hint}")
        finally:
            try: os.unlink(tmp)
            except FileNotFoundError: pass
    # IIFE closure check (or no IIFE start)
    iife_starts = len(re.findall(r"^\s*\(\s*function\b", content, flags=re.MULTILINE))
    iife_ends   = len(re.findall(r"\}\s*\)\s*\(\s*\)\s*;?\s*$", content, flags=re.MULTILINE))
    if iife_starts and iife_ends == 0:
        errs.append("JS has IIFE start but no closure at EOF")
    # Tail must be a sane terminator
    tail = content.rstrip()
    if tail and tail[-1] not in (";", "}", ")"):
        errs.append(f"JS tail looks truncated: {tail[-80:]!r}")
    return errs

def validate_text(content: str) -> list[str]:
    errs = []
    if not content:
        errs.append("Text is empty")
    try:
        content.encode("utf-8")
    except UnicodeEncodeError as e:
        errs.append(f"Text is not valid UTF-8: {e}")
    return errs

VALIDATORS = {
    "css":  lambda c, p: validate_css(c),
    "html": lambda c, p: validate_html(c),
    "js":   validate_js,
    "text": lambda c, p: validate_text(c),
}

EXT_TO_KIND = {
    ".css": "css", ".html": "html", ".htm": "html",
    ".js": "js", ".mjs": "js",
    ".txt": "text", ".md": "text", ".xml": "text", ".json": "text",
}

def detect_kind(path: str | os.PathLike) -> str:
    ext = Path(path).suffix.lower()
    return EXT_TO_KIND.get(ext, "text")

# ---------- public API ----------
def safe_write(path: str | os.PathLike, content: str,
               kind: str | None = None) -> Path:
    """Validate `content`, write atomically to `path`, re-validate from disk.
    Raises SafeWriteError on any failure.
    Returns the resolved Path on success.
    """
    p = Path(path).resolve()
    if kind is None:
        kind = detect_kind(p)
    if kind not in VALIDATORS:
        raise SafeWriteError(f"unknown kind {kind!r}")
    pre_errs = VALIDATORS[kind](content, str(p))
    if pre_errs:
        raise SafeWriteError(
            f"refusing to write {p}: pre-validation failed:\n  - "
            + "\n  - ".join(pre_errs))
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-safewrite-", suffix=p.suffix or "",
                                dir=p.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(content)
        os.replace(tmp, p)
    except Exception:
        try: os.unlink(tmp)
        except FileNotFoundError: pass
        raise
    # Post-validate from disk
    on_disk = p.read_text(encoding="utf-8")
    if on_disk != content:
        raise SafeWriteError(
            f"post-write mismatch at {p}: in-memory ({len(content)} chars) "
            f"!= on-disk ({len(on_disk)} chars)")
    post_errs = VALIDATORS[kind](on_disk, str(p))
    if post_errs:
        raise SafeWriteError(
            f"post-write validation failed at {p} (file written but corrupt):\n  - "
            + "\n  - ".join(post_errs))
    return p

# ---------- CLI ----------
def _cli() -> int:
    ap = argparse.ArgumentParser(description="Atomic write with validation.")
    ap.add_argument("path", help="Output file path")
    ap.add_argument("--kind", choices=list(VALIDATORS),
                    help="Validator kind (default: auto-detect from extension)")
    ap.add_argument("--from-file", help="Read content from this file instead of stdin")
    args = ap.parse_args()
    if args.from_file:
        with open(args.from_file, encoding="utf-8") as f:
            content = f.read()
    else:
        content = sys.stdin.read()
    try:
        out = safe_write(args.path, content, kind=args.kind)
    except SafeWriteError as e:
        print(f"safe-write: {e}", file=sys.stderr)
        return 1
    print(f"safe-write: wrote {out} ({len(content)} chars)")
    return 0

if __name__ == "__main__":
    sys.exit(_cli())
