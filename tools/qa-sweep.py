#!/usr/bin/env python3
"""Comprehensive static-analysis QA sweep for naumann-law."""
from __future__ import annotations
import json, os, re, subprocess, sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ROOT_HTML = sorted(REPO.glob("*.html"))
BLOG_HTML = sorted((REPO / "blog").glob("*.html"))
ALL_HTML  = ROOT_HTML + BLOG_HTML
CSS_FILES = [REPO / "assets/css/styles.css", REPO / "assets/css/article.css"]
JS_FILES  = [REPO / "assets/js/main.js",     REPO / "assets/js/search-index.js"]

BALANCED_TAGS = ["div","section","article","main","header","footer","ul","ol","li","a"]
VOID_TAGS = {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}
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
LOADER_STYLE_ID = "page-loader-css"
LOADER_DIV_ID   = "page-loader"
SEARCH_MODAL_ID = "search-modal"
BANNED_TRUST_TERMS = ["Two States","Illinois","Two-State"]

class Issues:
    def __init__(self): self.cats = defaultdict(list)
    def add(self,c,m): self.cats[c].append(m)
    def total(self): return sum(len(v) for v in self.cats.values())
    def report(self):
        if not self.total(): print("  (no issues)"); return
        for c,msgs in self.cats.items():
            print(f"  [{c}] {len(msgs)}")
            for m in msgs[:25]: print(f"    - {m}")
            if len(msgs)>25: print(f"    ... and {len(msgs)-25} more")

TAG_RE          = re.compile(r"<(/?)([a-zA-Z][a-zA-Z0-9]*)\b[^>]*?(/?)>", re.DOTALL)
COMMENT_RE      = re.compile(r"<!--.*?-->", re.DOTALL)
SCRIPT_STYLE_RE = re.compile(r"<(script|style)\b[^>]*>.*?</\1>", re.DOTALL | re.IGNORECASE)
CLASS_DEF_RE    = re.compile(r"\.([_a-zA-Z][\w-]*)", re.MULTILINE)
CLASS_USE_RE    = re.compile(r'class\s*=\s*"([^"]+)"')
HREF_RE         = re.compile(r'(?:href|src)\s*=\s*"([^"]+)"', re.IGNORECASE)
ANCHOR_TAG_RE   = re.compile(r'<a\s+([^>]*?)href\s*=\s*"#([^"]+)"([^>]*)>', re.IGNORECASE | re.DOTALL)
ID_ATTR_RE      = re.compile(r'\bid\s*=\s*"([^"]+)"')
NAV_PRIMARY_RE  = re.compile(r'class="nav-primary"[^>]*>(.*?)</nav>', re.DOTALL)
SCRIPT_OPEN_RE  = re.compile(r'<script\b([^>]*)>', re.IGNORECASE)
SCRIPT_CLOSE_RE = re.compile(r'</script\s*>', re.IGNORECASE)
LDJSON_TYPE_RE  = re.compile(r'type\s*=\s*["\']application/ld\+json["\']', re.IGNORECASE)
SKIP_HREF_PREFIXES = ("http://","https://","tel:","mailto:","sms:","javascript:","data:","#","cowork-file:","//","ftp:")
SAFE_ANCHORS = {"main","top"}
JS_HOOK_ATTRS = ("data-cat","data-filter","data-tab","data-target","data-toggle","data-action","onclick=")

def strip_noise(html):
    return SCRIPT_STYLE_RE.sub("", COMMENT_RE.sub("", html))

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

# ---- 1. file integrity ----
def check_file_integrity(issues):
    for p in ALL_HTML:
        b = p.read_bytes()
        if b"\x00" in b:
            issues.add("file-nullbyte", f"{p.relative_to(REPO)}: contains NUL bytes")
        txt = b.decode("utf-8",errors="replace").rstrip()
        if not txt.endswith("</html>"):
            issues.add("html-truncated", f"{p.relative_to(REPO)}: !</html> tail={txt[-80:]!r}")
    for p in CSS_FILES:
        b = p.read_bytes()
        if b"\x00" in b:
            issues.add("file-nullbyte", f"{p.relative_to(REPO)}: contains NUL bytes")
        txt = b.decode("utf-8",errors="replace").rstrip()
        if not txt.endswith("}"):
            issues.add("css-truncated", f"{p.relative_to(REPO)}: !}} tail={txt[-80:]!r}")
    for p in JS_FILES:
        b = p.read_bytes()
        if b"\x00" in b:
            issues.add("file-nullbyte", f"{p.relative_to(REPO)}: contains NUL bytes")
        txt = b.decode("utf-8",errors="replace").rstrip()
        if not (txt.endswith(";") or txt.endswith("}") or txt.endswith(")")):
            issues.add("js-truncated", f"{p.relative_to(REPO)}: tail={txt[-80:]!r}")

# ---- 2. tag balance ----
def check_tag_balance(issues):
    for p in ALL_HTML:
        clean = strip_noise(p.read_text(encoding="utf-8",errors="replace"))
        counts = {t:[0,0] for t in BALANCED_TAGS}
        for m in TAG_RE.finditer(clean):
            closing = m.group(1)=="/"
            name    = m.group(2).lower()
            self_cl = m.group(3)=="/"
            if name in VOID_TAGS or self_cl: continue
            if name in counts: counts[name][1 if closing else 0] += 1
        for t,(o,c) in counts.items():
            if o != c:
                issues.add("tag-imbalance", f"{p.relative_to(REPO)}: <{t}> open={o} close={c}")

# ---- 3. undefined classes ----
def collect_defined_classes():
    defined = set()
    for p in CSS_FILES:
        txt = strip_css_strings_and_comments(p.read_text(encoding="utf-8",errors="replace"))
        for m in CLASS_DEF_RE.finditer(txt):
            defined.add(m.group(1))
    return defined

def collect_used_classes():
    used = defaultdict(set)
    for p in ALL_HTML:
        raw = p.read_text(encoding="utf-8",errors="replace")
        for m in CLASS_USE_RE.finditer(raw):
            for c in m.group(1).split():
                if c: used[c.strip()].add(str(p.relative_to(REPO)))
    return used

def is_intentional_skip(cls):
    if cls.startswith("page-loader"): return True
    if cls in SAFE_CLASSES: return True
    if cls.startswith("glos-"): return True
    return False

def check_undefined_classes(issues):
    defined = collect_defined_classes()
    used    = collect_used_classes()
    structural = ("-grid","-card","-section","-cta","-row","-list","-block",
                  "-wrap","-inner","-col","-item","-box","-bar","-strip","-stack")
    for cls in sorted(used):
        if cls in defined: continue
        if is_intentional_skip(cls): continue
        pages = used[cls]
        if len(pages) >= 2 or any(cls.endswith(s) for s in structural):
            issues.add("undefined-class",
                       f"'.{cls}' on {len(pages)} page(s); sample: {sorted(pages)[0]}")

# ---- 4. broken hrefs ----
def check_broken_hrefs(issues):
    for p in ALL_HTML:
        base  = p.parent
        raw   = p.read_text(encoding="utf-8",errors="replace")
        clean = SCRIPT_STYLE_RE.sub("", COMMENT_RE.sub("", raw))
        for m in HREF_RE.finditer(clean):
            href = m.group(1).strip()
            if not href or href.startswith(SKIP_HREF_PREFIXES): continue
            tgt = href.split("#",1)[0].split("?",1)[0]
            if not tgt: continue
            try:
                resolved = (base / tgt).resolve()
            except Exception:
                issues.add("broken-href", f"{p.relative_to(REPO)}: -> {href} (unresolvable)")
                continue
            if not resolved.exists():
                issues.add("broken-href", f"{p.relative_to(REPO)}: -> {href}")

# ---- 5. includes ----
def check_includes(issues):
    for p in ALL_HTML:
        raw = p.read_text(encoding="utf-8",errors="replace")
        if "styles.css" not in raw:
            issues.add("missing-include", f"{p.relative_to(REPO)}: no styles.css")
        if "main.js" not in raw:
            issues.add("missing-include", f"{p.relative_to(REPO)}: no main.js")

# ---- 6. JSON-LD validity ----
def check_jsonld(issues):
    for p in ALL_HTML:
        raw = p.read_text(encoding="utf-8",errors="replace")
        for i, blob in enumerate(iter_jsonld_blocks(raw)):
            blob = blob.strip()
            if not blob: continue
            try:
                json.loads(blob)
            except Exception as e:
                issues.add("jsonld-invalid", f"{p.relative_to(REPO)} block #{i}: {e}")

# ---- 7. CSS brace balance ----
def check_css_braces(issues):
    for p in CSS_FILES:
        txt = strip_css_strings_and_comments(p.read_text(encoding="utf-8",errors="replace"))
        o,c = txt.count("{"), txt.count("}")
        if o != c:
            issues.add("css-brace", f"{p.relative_to(REPO)}: {{={o} }}={c} delta={o-c}")

# ---- 8. JS syntax via node ----
def check_js_syntax(issues):
    for p in JS_FILES:
        try:
            r = subprocess.run(["node","-c",str(p)], capture_output=True, text=True, timeout=15)
            if r.returncode != 0:
                last = (r.stderr.strip().splitlines() or ["fail"])[-1]
                issues.add("js-syntax", f"{p.relative_to(REPO)}: {last}")
        except FileNotFoundError:
            txt = p.read_text(encoding="utf-8",errors="replace")
            t   = strip_css_strings_and_comments(txt)
            o,c = t.count("{"), t.count("}")
            if o != c:
                issues.add("js-syntax", f"{p.relative_to(REPO)}: brace imbalance {{={o} }}={c}")
        except subprocess.TimeoutExpired:
            issues.add("js-syntax", f"{p.relative_to(REPO)}: node -c timed out")

# ---- 9. footer structure ----
FOOTER_REQUIRED = ['class="site-footer"','foot-areas-cols','foot-areas-all','foot-brand-cta']
def check_footer(issues):
    for p in ALL_HTML:
        raw = p.read_text(encoding="utf-8",errors="replace")
        if 'class="site-footer"' not in raw:
            issues.add("footer-missing", f"{p.relative_to(REPO)}: no .site-footer")
            continue
        miss = [m for m in FOOTER_REQUIRED if m not in raw]
        if miss:
            issues.add("footer-shape", f"{p.relative_to(REPO)}: missing {miss}")

# ---- 10. anchor targets ----
def check_anchor_targets(issues):
    for p in ALL_HTML:
        raw   = p.read_text(encoding="utf-8",errors="replace")
        clean = SCRIPT_STYLE_RE.sub("", raw)
        ids   = set(ID_ATTR_RE.findall(clean))
        for m in ANCHOR_TAG_RE.finditer(clean):
            attrs = (m.group(1)+" "+m.group(3)).lower()
            tgt   = m.group(2)
            if tgt in SAFE_ANCHORS or tgt in ids: continue
            if any(h in attrs for h in JS_HOOK_ATTRS): continue
            issues.add("orphan-anchor", f"{p.relative_to(REPO)}: href=#{tgt}")

# ---- 11. style residue ----
STYLE_RESIDUE_PATTERNS = [
    (re.compile(r'style\s*=\s*""'),                 "empty style attr"),
    (re.compile(r'style\s*=\s*"undefined"'),        "style=undefined"),
    (re.compile(r'style\s*=\s*"[^"]*:\s*undefined'),"undefined value"),
    (re.compile(r'style\s*=\s*"[^"]*\bnull\b[^"]*"'),"contains null"),
]
def check_style_residue(issues):
    for p in ALL_HTML:
        raw = p.read_text(encoding="utf-8",errors="replace")
        for pat,label in STYLE_RESIDUE_PATTERNS:
            for m in pat.finditer(raw):
                issues.add("style-residue", f"{p.relative_to(REPO)}: {label} -> {m.group(0)[:80]}")

# ---- 12. page loader ----
def check_page_loader(issues):
    for p in ALL_HTML:
        raw = p.read_text(encoding="utf-8",errors="replace")
        if f'id="{LOADER_STYLE_ID}"' not in raw:
            issues.add("page-loader", f"{p.relative_to(REPO)}: missing <style id=\"{LOADER_STYLE_ID}\">")
        if f'id="{LOADER_DIV_ID}"' not in raw:
            issues.add("page-loader", f"{p.relative_to(REPO)}: missing <div id=\"{LOADER_DIV_ID}\">")

# ---- 13. search modal ----
def check_search_modal(issues):
    for p in ALL_HTML:
        raw = p.read_text(encoding="utf-8",errors="replace")
        if f'id="{SEARCH_MODAL_ID}"' not in raw:
            issues.add("search-modal", f"{p.relative_to(REPO)}: missing #search-modal")
        if "search-index.js" not in raw:
            issues.add("search-modal", f"{p.relative_to(REPO)}: missing search-index.js")

# ---- 14. nav contact ----
def check_nav_contact(issues):
    for p in ALL_HTML:
        raw = p.read_text(encoding="utf-8",errors="replace")
        m = NAV_PRIMARY_RE.search(raw)
        if not m:
            issues.add("nav-contact", f"{p.relative_to(REPO)}: no .nav-primary block")
            continue
        if 'contact.html' not in m.group(1):
            issues.add("nav-contact", f"{p.relative_to(REPO)}: nav-primary missing contact.html")

# ---- 15. trust-row wording ----
def check_trust_row(issues):
    for p in ALL_HTML:
        raw = p.read_text(encoding="utf-8",errors="replace")
        if "trust-row" not in raw: continue
        idx = raw.find("trust-row")
        window = raw[max(0,idx-200):idx+2000]
        for term in BANNED_TRUST_TERMS:
            if term in window:
                issues.add("trust-row", f"{p.relative_to(REPO)}: banned '{term}' near trust-row")

def run_all(label):
    issues = Issues()
    print(f"\n=== QA pass: {label} ===")
    check_file_integrity(issues)
    check_tag_balance(issues)
    check_undefined_classes(issues)
    check_broken_hrefs(issues)
    check_includes(issues)
    check_jsonld(issues)
    check_css_braces(issues)
    check_js_syntax(issues)
    check_footer(issues)
    check_anchor_targets(issues)
    check_style_residue(issues)
    check_page_loader(issues)
    check_search_modal(issues)
    check_nav_contact(issues)
    check_trust_row(issues)
    issues.report()
    return issues

def main():
    issues = run_all("scan")
    by = issues.cats
    truncs = (len(by.get("html-truncated",[])) + len(by.get("css-truncated",[])) +
              len(by.get("js-truncated",[])) + len(by.get("file-nullbyte",[])))
    summary = (f"QA: {len(ALL_HTML)} HTML files OK, {len(CSS_FILES)} CSS OK, "
               f"{len(JS_FILES)} JS OK, "
               f"{len(by.get('undefined-class',[]))} undefined classes, "
               f"{len(by.get('broken-href',[]))} broken hrefs, "
               f"{len(by.get('jsonld-invalid',[]))} JSON-LD errors, "
               f"{truncs} truncations.")
    print("\n" + summary)
    return 0 if issues.total() == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
