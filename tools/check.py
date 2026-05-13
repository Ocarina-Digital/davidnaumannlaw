#!/usr/bin/env python3
"""Unified validator for naumann-law.

Runs every static check the codebase needs in a fixed order, prints a clean
status table, and exits 0 (all green) or non-zero (failures). Suitable for a
pre-commit hook.

Supersedes tools/qa-sweep.py — the underlying checks come from the same
codebase. qa-sweep.py is kept for backwards compatibility and still works.

Usage:
    python3 tools/check.py            # run all checks, print summary
    python3 tools/check.py --verbose  # dump full list of issues per category
"""
from __future__ import annotations
import argparse, json, os, re, subprocess, sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ROOT_HTML = sorted(REPO.glob("*.html"))
BLOG_HTML = sorted((REPO / "blog").glob("*.html")) if (REPO / "blog").exists() else []
ALL_HTML  = ROOT_HTML + BLOG_HTML
CSS_FILES = [REPO / "assets/css/styles.css", REPO / "assets/css/article.css"]
JS_FILES  = [REPO / "assets/js/main.js",     REPO / "assets/js/search-index.js"]
REQUIRED_TXT = [REPO / "llms.txt", REPO / "sitemap.xml", REPO / "robots.txt"]
CHROME_HOOKS = {
    "nav":     'class="nav-primary"',
    "footer":  'class="site-footer"',
    "loader":  'id="page-loader"',
    "search":  'id="search-modal"',
}
SAFE_CLASSES = {
    "speakable","sr-only","visually-hidden","skip-link",
    "is-open","is-active","is-visible","is-hidden","is-loading",
    "has-error","active","open","loaded","visible","hidden",
    "page-loader","page-loader-bar","page-loader-skip",
    "schema","microdata","term-related","term-link",
    "mob-cta","mob-nav-open","no-scroll",
    "tabs","tab","tab-panel","print-only","no-print","trust-row",
    "anchor","external","noopener",
}

# ---- shared regex ----
SCRIPT_STYLE_RE = re.compile(r"<(script|style)\b[^>]*>.*?</\1>", re.DOTALL | re.IGNORECASE)
COMMENT_RE      = re.compile(r"<!--.*?-->", re.DOTALL)
CLASS_DEF_RE    = re.compile(r"\.([_a-zA-Z][\w-]*)", re.MULTILINE)
CLASS_USE_RE    = re.compile(r'class\s*=\s*"([^"]+)"')
HREF_RE         = re.compile(r'(?:href|src)\s*=\s*"([^"]+)"', re.IGNORECASE)
SCRIPT_OPEN_RE  = re.compile(r"<script\b([^>]*)>", re.IGNORECASE)
SCRIPT_CLOSE_RE = re.compile(r"</script\s*>", re.IGNORECASE)
LDJSON_TYPE_RE  = re.compile(r'type\s*=\s*["\']application/ld\+json["\']', re.IGNORECASE)
SKIP_HREF_PREFIXES = ("http://","https://","tel:","mailto:","sms:","javascript:","data:","#","cowork-file:","//","ftp:")

def strip_css_strings_and_comments(s):
    s = re.sub(r"/\*.*?\*/","",s,flags=re.DOTALL)
    s = re.sub(r'"(?:\\.|[^"\\])*"','""',s)
    s = re.sub(r"'(?:\\.|[^'\\])*'","''",s)
    return s

def iter_jsonld_blocks(raw):
    pos = 0
    while True:
        m = SCRIPT_OPEN_RE.search(raw, pos)
        if not m: return
        attrs = m.group(1)
        body_start = m.end()
        cm = SCRIPT_CLOSE_RE.search(raw, body_start)
        if not cm: return
        body_end = cm.start()
        if LDJSON_TYPE_RE.search(attrs):
            yield raw[body_start:body_end]
        pos = cm.end()

# ---- container ----
class Step:
    def __init__(self, label):
        self.label = label
        self.issues = []  # list of (kind, msg)
        self.note  = ""
    def add(self, kind, msg): self.issues.append((kind, msg))
    @property
    def ok(self): return not self.issues
    def status(self):
        return "OK" if self.ok else f"FAIL ({len(self.issues)})"

# ---- checks ----
def step_1_file_integrity(s: Step):
    for p in ALL_HTML + CSS_FILES + JS_FILES:
        if not p.exists():
            s.add("missing", f"{p.relative_to(REPO)} missing"); continue
        b = p.read_bytes()
        if b"\x00" in b:
            s.add("nullbyte", f"{p.relative_to(REPO)} contains NUL bytes")
    s.note = f"({len(ALL_HTML)} HTML, {len([p for p in CSS_FILES if p.exists()])} CSS, {len([p for p in JS_FILES if p.exists()])} JS)"

def step_2_html_closing(s: Step):
    ok = 0
    for p in ALL_HTML:
        txt = p.read_text(encoding="utf-8", errors="replace").rstrip()
        if re.search(r"</html\s*>$", txt, flags=re.IGNORECASE):
            ok += 1
        else:
            s.add("html-truncated", f"{p.relative_to(REPO)}: tail={txt[-80:]!r}")
    s.note = f"({ok}/{len(ALL_HTML)} end with </html>)"

def step_3_css_braces(s: Step):
    totals = []
    for p in CSS_FILES:
        if not p.exists(): continue
        txt = strip_css_strings_and_comments(p.read_text(encoding="utf-8", errors="replace"))
        o, c = txt.count("{"), txt.count("}")
        totals.append((o, c))
        if o != c:
            s.add("css-brace", f"{p.relative_to(REPO)}: {{={o}, }}={c}")
    if totals:
        s.note = "(" + ", ".join(f"{o}/{c}" for o,c in totals) + ")"

def step_4_jsonld(s: Step):
    total = 0
    for p in ALL_HTML:
        raw = p.read_text(encoding="utf-8", errors="replace")
        for i, blob in enumerate(iter_jsonld_blocks(raw)):
            b = blob.strip()
            if not b: continue
            total += 1
            try:
                json.loads(b)
            except Exception as e:
                s.add("jsonld-invalid", f"{p.relative_to(REPO)} block #{i}: {e}")
    s.note = f"({total} blocks parsed)"

def collect_defined_classes():
    defined = set()
    for p in CSS_FILES:
        if not p.exists(): continue
        txt = strip_css_strings_and_comments(p.read_text(encoding="utf-8", errors="replace"))
        for m in CLASS_DEF_RE.finditer(txt):
            defined.add(m.group(1))
    return defined

def collect_used_classes():
    used = defaultdict(set)
    for p in ALL_HTML:
        raw = p.read_text(encoding="utf-8", errors="replace")
        for m in CLASS_USE_RE.finditer(raw):
            for c in m.group(1).split():
                if c: used[c.strip()].add(str(p.relative_to(REPO)))
    return used

def is_intentional_skip(cls):
    if cls.startswith("page-loader"): return True
    if cls in SAFE_CLASSES: return True
    if cls.startswith("glos-"): return True
    return False

def step_5_undefined_classes(s: Step):
    defined = collect_defined_classes()
    used    = collect_used_classes()
    structural = ("-grid","-card","-section","-cta","-row","-list","-block",
                  "-wrap","-inner","-col","-item","-box","-bar","-strip","-stack")
    undef = 0
    for cls in sorted(used):
        if cls in defined: continue
        if is_intentional_skip(cls): continue
        pages = used[cls]
        if len(pages) >= 2 or any(cls.endswith(suf) for suf in structural):
            undef += 1
            s.add("undefined-class",
                  f"'.{cls}' on {len(pages)} page(s); sample: {sorted(pages)[0]} — "
                  f"define it in src/css/40-components.css or src/css/90-utilities.css")
    s.note = f"({undef} undefined references)"

def step_6_local_hrefs(s: Step):
    broken = 0
    for p in ALL_HTML:
        base  = p.parent
        raw   = p.read_text(encoding="utf-8", errors="replace")
        clean = SCRIPT_STYLE_RE.sub("", COMMENT_RE.sub("", raw))
        for m in HREF_RE.finditer(clean):
            href = m.group(1).strip()
            if not href or href.startswith(SKIP_HREF_PREFIXES): continue
            tgt = href.split("#",1)[0].split("?",1)[0]
            if not tgt: continue
            try:
                resolved = (base / tgt).resolve()
            except Exception:
                broken += 1
                s.add("broken-href", f"{p.relative_to(REPO)} -> {href} (unresolvable)")
                continue
            if not resolved.exists():
                broken += 1
                s.add("broken-href", f"{p.relative_to(REPO)} -> {href}")
    s.note = f"({broken} broken)"

def step_7_required_chrome(s: Step):
    by_page = {}
    for p in ALL_HTML:
        raw = p.read_text(encoding="utf-8", errors="replace")
        missing = [n for n, hook in CHROME_HOOKS.items() if hook not in raw]
        if missing:
            s.add("chrome-missing", f"{p.relative_to(REPO)} missing: {', '.join(missing)}")
        by_page[p] = missing
    ok = sum(1 for v in by_page.values() if not v)
    s.note = f"(all {ok}/{len(ALL_HTML)} have nav, footer, loader, search)"

def step_8_required_files(s: Step):
    present = 0
    for p in REQUIRED_TXT:
        if p.exists() and p.stat().st_size > 0:
            present += 1
        else:
            s.add("missing-required", f"{p.relative_to(REPO)} missing or empty")
    s.note = f"({present}/{len(REQUIRED_TXT)} present)"

STEPS = [
    ("File integrity",                step_1_file_integrity),
    ("HTML closing tags",             step_2_html_closing),
    ("CSS brace balance",             step_3_css_braces),
    ("JSON-LD validity",              step_4_jsonld),
    ("Defined CSS classes",           step_5_undefined_classes),
    ("Local href resolution",         step_6_local_hrefs),
    ("Required chrome elements",      step_7_required_chrome),
    ("llms.txt + sitemap.xml + robots.txt present", step_8_required_files),
]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verbose", "-v", action="store_true",
                    help="Print all issues, not just the first few per category")
    args = ap.parse_args()

    print(f"Running checks across naumann-law/\n")
    total_failed = 0
    results = []
    n = len(STEPS)
    for i, (label, fn) in enumerate(STEPS, 1):
        step = Step(label)
        try:
            fn(step)
        except Exception as e:
            step.add("crash", f"{type(e).__name__}: {e}")
        results.append((i, label, step))
        status = step.status()
        marker = " " if step.ok else "X"
        line = f"[{i}/{n}] {label:36s} {status:8s} {step.note}"
        if not step.ok: total_failed += 1
        print(line)
    print()
    # Detailed dump for any failures
    if total_failed:
        print("=" * 64)
        print("Details:")
        for i, label, step in results:
            if step.ok: continue
            print(f"\n  [{i}/{n}] {label}")
            by_kind = defaultdict(list)
            for k, m in step.issues: by_kind[k].append(m)
            for kind, msgs in by_kind.items():
                print(f"    [{kind}] {len(msgs)}")
                cap = 1_000_000 if args.verbose else 25
                for m in msgs[:cap]: print(f"      - {m}")
                if len(msgs) > cap:
                    print(f"      ... and {len(msgs)-cap} more (use --verbose to see all)")
        print(f"\n{total_failed}/{n} checks failed. Site is NOT in a known-good state.")
        return 1
    print("All checks passed. Site is in a known-good state.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
