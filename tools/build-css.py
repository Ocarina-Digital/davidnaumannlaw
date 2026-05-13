#!/usr/bin/env python3
"""Atomic CSS builder for naumann-law.

Reads src/css/*.css in filename order (numeric prefix → natural sort) and
concatenates them, prepended by a GENERATED-FILE marker, into
assets/css/styles.css using tempfile.mkstemp + os.replace.

Usage:
    python3 tools/build-css.py
    python3 tools/build-css.py --check   # build to tmp, diff vs current, don't write

Failure modes that are caught:
- Brace imbalance ({ count vs } count) — refuses to write.
- Empty content — refuses to write.
- Tail not ending in '}' or '*/' (typical Edit-tool truncation signature) —
  refuses to write.

A successful build prints the resulting size, brace count, and module list.
"""
from __future__ import annotations
import argparse, os, re, sys, tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SRC_DIR = REPO / "src" / "css"
OUT     = REPO / "assets" / "css" / "styles.css"

MARKER = """/* === GENERATED FILE — DO NOT EDIT DIRECTLY ===
 * This file is concatenated from src/css/*.css by tools/build-css.py
 * To make CSS changes, edit a source module then run:
 *   python3 tools/build-css.py
 * Editing this file directly will be overwritten on the next build.
 */
"""

def strip_css_strings_and_comments(s: str) -> str:
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.DOTALL)
    s = re.sub(r'"(?:\\.|[^"\\])*"', '""', s)
    s = re.sub(r"'(?:\\.|[^'\\])*'", "''", s)
    return s

def gather_modules() -> list[Path]:
    if not SRC_DIR.is_dir():
        sys.exit(f"ERROR: source dir not found: {SRC_DIR}")
    mods = sorted(p for p in SRC_DIR.glob("*.css") if p.is_file())
    if not mods:
        sys.exit(f"ERROR: no *.css modules in {SRC_DIR}")
    return mods

def build_content(modules: list[Path]) -> str:
    parts = [MARKER]
    for m in modules:
        body = m.read_text(encoding="utf-8")
        # Trim only a trailing newline so module joins don't multiply blank lines
        body = body.rstrip("\n")
        parts.append(f"\n/* === {m.name} === */\n{body}\n")
    return "".join(parts)

def validate_css(content: str) -> list[str]:
    errs = []
    if not content.strip():
        errs.append("CSS is empty")
    stripped = strip_css_strings_and_comments(content)
    o, c = stripped.count("{"), stripped.count("}")
    if o != c:
        errs.append(f"Brace imbalance: {{={o}, }}={c}, delta={o-c}")
    tail = content.rstrip()
    if tail and tail[-1] not in ("}", "/"):  # */ ends with /
        errs.append(f"Tail does not end at a rule boundary: ...{tail[-60:]!r}")
    # Heuristic truncation markers we have seen before
    bad_tails = [
        "{transform:rotate", "{display:grid", "{position:", "{content:",
        ".sol-result-cta{display", ".foot-legal", "@keyframes fabIconShake",
    ]
    for sig in bad_tails:
        if tail.endswith(sig) or tail.endswith(sig + "}"):
            # The bare signature without closure is a problem; closed form is OK.
            if tail.endswith(sig):
                errs.append(f"Tail matches known-truncation pattern: ...{tail[-80:]!r}")
    return errs

def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-build-", suffix=".css",
                                dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(content)
        os.replace(tmp, path)
    except Exception:
        try: os.unlink(tmp)
        except FileNotFoundError: pass
        raise

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="Don't write; just confirm build would succeed.")
    args = ap.parse_args()

    modules = gather_modules()
    content = build_content(modules)
    errs = validate_css(content)
    if errs:
        print("BUILD FAILED — refusing to write:", file=sys.stderr)
        for e in errs: print(f"  - {e}", file=sys.stderr)
        return 1

    if args.check:
        if OUT.exists():
            cur = OUT.read_text(encoding="utf-8")
            same = cur == content
            print(f"check: would-build size={len(content)}, on-disk size={len(cur)}, identical={same}")
            return 0 if same else 2
        print("check: would-build size", len(content), "(no existing file)")
        return 0

    atomic_write(OUT, content)
    # Post-write re-validation
    on_disk = OUT.read_text(encoding="utf-8")
    if on_disk != content:
        print("ERROR: post-write content mismatch.", file=sys.stderr)
        return 3
    post_errs = validate_css(on_disk)
    if post_errs:
        print("ERROR: post-write validation failed:", file=sys.stderr)
        for e in post_errs: print(f"  - {e}", file=sys.stderr)
        return 4

    stripped = strip_css_strings_and_comments(on_disk)
    braces = stripped.count("{")
    print(f"BUILD OK")
    print(f"  output : {OUT.relative_to(REPO)}")
    print(f"  size   : {len(on_disk)} bytes ({len(on_disk.splitlines())} lines)")
    print(f"  braces : {{={braces} }}={stripped.count('}')}")
    print(f"  modules: {len(modules)}")
    for m in modules:
        size = m.stat().st_size
        print(f"    - {m.name:28s} {size:6d} bytes")
    return 0

if __name__ == "__main__":
    sys.exit(main())
