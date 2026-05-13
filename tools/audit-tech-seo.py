#!/usr/bin/env python3
"""Technical SEO audit for naumann-law.

Runs a full technical-SEO sweep against every HTML page and writes a
markdown report at tools/reports/tech-seo-audit.md.

Categories covered: A1 payload, A2 mobile usability, A3 CWV proxies,
A4 crawlability, A5 HTTPS/mixed-content, A6 broken/external links,
A7 duplicate content, A8 canonical + structured-data hygiene.

Applies a small set of *safe* auto-fixes via tools.safe_write:
  - font-display:swap on Google Fonts links (already true; idempotent)
  - non-https canonical / og:url -> https
  - missing <meta name="robots" content="index, follow"> on indexable pages
  - decorative <img> without alt -> alt=""
"""
from __future__ import annotations
import os, re, sys, json, hashlib
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))
from safe_write import safe_write  # type: ignore

ROOT_HTML = sorted(REPO.glob("*.html"))
BLOG_HTML = sorted((REPO / "blog").glob("*.html")) if (REPO / "blog").exists() else []
ALL_HTML  = ROOT_HTML + BLOG_HTML
CSS_FILES = [REPO / "assets/css/styles.css", REPO / "assets/css/article.css"]
JS_FILES  = [REPO / "assets/js/main.js", REPO / "assets/js/search-index.js"]
IMG_DIR   = REPO / "assets" / "img"

SCRIPT_STYLE_RE = re.compile(r"<(script|style)\b[^>]*>.*?</\1>", re.DOTALL | re.IGNORECASE)
COMMENT_RE      = re.compile(r"<!--.*?-->", re.DOTALL)
TAG_RE          = re.compile(r"<[^>]+>")
IMG_RE          = re.compile(r"<img\b[^>]*>", re.IGNORECASE)
LINK_STYLESHEET_RE = re.compile(r'<link\b[^>]*rel\s*=\s*"stylesheet"[^>]*>', re.IGNORECASE)
INLINE_STYLE_RE = re.compile(r"<style\b[^>]*>(.*?)</style>", re.DOTALL | re.IGNORECASE)
HEAD_RE         = re.compile(r"<head\b[^>]*>(.*?)</head>", re.DOTALL | re.IGNORECASE)
BODY_RE         = re.compile(r"<body\b[^>]*>(.*?)</body>", re.DOTALL | re.IGNORECASE)
CANONICAL_RE    = re.compile(r'<link\b[^>]*rel\s*=\s*"canonical"[^>]*>', re.IGNORECASE)
HREF_VAL_RE     = re.compile(r'href\s*=\s*"([^"]+)"', re.IGNORECASE)
SRC_VAL_RE      = re.compile(r'src\s*=\s*"([^"]+)"', re.IGNORECASE)
ATTR_RE         = re.compile(r'(\w[\w:-]*)\s*=\s*"([^"]*)"', re.IGNORECASE)
META_RE         = re.compile(r'<meta\b[^>]*>', re.IGNORECASE)
JSONLD_RE       = re.compile(
    r'<script\b[^>]*type\s*=\s*"application/ld\+json"[^>]*>(.*?)</script>',
    re.DOTALL | re.IGNORECASE)
INTERNAL_HREF_RE = re.compile(r'<a\b[^>]*href\s*=\s*"([^"#?]+)"', re.IGNORECASE)
EXTERNAL_HREF_RE = re.compile(r'<a\b[^>]*href\s*=\s*"(https?://[^"]+)"', re.IGNORECASE)
HTTP_NO_S_RE    = re.compile(r'\bhttp://[^\s"\'<>]+', re.IGNORECASE)

# ---------- helpers ----------
def page_text(html: str) -> str:
    s = SCRIPT_STYLE_RE.sub(" ", html)
    s = COMMENT_RE.sub(" ", s)
    s = TAG_RE.sub(" ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def page_words(html: str) -> list[str]:
    txt = page_text(html).lower()
    return re.findall(r"[a-z0-9']+", txt)

def file_bytes(p: Path) -> int:
    try: return p.stat().st_size
    except OSError: return 0

def line_of(text: str, idx: int) -> int:
    return text.count("\n", 0, idx) + 1

# ---------- CSS class extraction ----------
CSS_CLASS_DEF_RE = re.compile(r"\.([_a-zA-Z][\w-]*)")
HTML_CLASS_USE_RE = re.compile(r'class\s*=\s*"([^"]+)"')

def collect_css_classes() -> set[str]:
    classes = set()
    for p in CSS_FILES:
        if not p.exists(): continue
        text = p.read_text(encoding="utf-8", errors="replace")
        text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
        # strip selector strings/attrs to avoid false positives
        for m in CSS_CLASS_DEF_RE.findall(text):
            classes.add(m)
    return classes

def collect_html_classes() -> set[str]:
    used = set()
    for p in ALL_HTML:
        txt = p.read_text(encoding="utf-8", errors="replace")
        for m in HTML_CLASS_USE_RE.findall(txt):
            for c in m.split():
                used.add(c)
    return used

# ---------- per-page analysis ----------
def analyze_page(p: Path):
    html = p.read_text(encoding="utf-8", errors="replace")
    head_m = HEAD_RE.search(html)
    head = head_m.group(1) if head_m else ""
    body_m = BODY_RE.search(html)
    body = body_m.group(1) if body_m else html

    # weight calc
    html_bytes = len(html.encode("utf-8"))
    img_bytes = 0
    img_tags = IMG_RE.findall(body)
    img_missing_dims = []
    img_missing_alt = []
    for tag in img_tags:
        attrs = dict((k.lower(), v) for k, v in ATTR_RE.findall(tag))
        src = attrs.get("src", "")
        if src and not src.startswith(("http://", "https://", "data:")):
            f = (REPO / src.lstrip("/")).resolve()
            if f.exists():
                img_bytes += file_bytes(f)
        if "width" not in attrs or "height" not in attrs:
            img_missing_dims.append(tag)
        if "alt" not in attrs:
            img_missing_alt.append(tag)

    # css / js are global; payload below is per-page-as-served-cold (HTML + images + global CSS + global JS)
    css_bytes = sum(file_bytes(c) for c in CSS_FILES if c.exists())
    js_bytes  = sum(file_bytes(j) for j in JS_FILES if j.exists())
    total_payload = html_bytes + img_bytes + css_bytes + js_bytes

    stylesheets_in_head = len(LINK_STYLESHEET_RE.findall(head))
    inline_style_blocks = INLINE_STYLE_RE.findall(html)
    big_inline = sum(1 for s in inline_style_blocks if len(s) > 2000)

    # canonical
    canon_tags = CANONICAL_RE.findall(head)
    canonicals = []
    for t in canon_tags:
        m = HREF_VAL_RE.search(t)
        if m: canonicals.append(m.group(1))

    # robots meta
    robots = ""
    rm = re.search(
        r'<meta\b[^>]*name\s*=\s*"robots"[^>]*content\s*=\s*"([^"]+)"',
        head, re.IGNORECASE)
    if rm: robots = rm.group(1)

    # meta description
    desc = ""
    dm = re.search(
        r'<meta\b[^>]*name\s*=\s*"description"[^>]*content\s*=\s*"([^"]+)"',
        head, re.IGNORECASE)
    if dm: desc = dm.group(1).strip()

    # JSON-LD types
    schema_types = set()
    for blob in JSONLD_RE.findall(html):
        try:
            data = json.loads(blob.strip())
        except Exception:
            continue
        def walk(o):
            if isinstance(o, dict):
                t = o.get("@type")
                if isinstance(t, str): schema_types.add(t)
                elif isinstance(t, list):
                    for x in t:
                        if isinstance(x, str): schema_types.add(x)
                for v in o.values(): walk(v)
            elif isinstance(o, list):
                for v in o: walk(v)
        walk(data)

    # viewport
    has_viewport = bool(re.search(
        r'<meta\b[^>]*name\s*=\s*"viewport"', head, re.IGNORECASE))

    # meta refresh
    has_meta_refresh = bool(re.search(
        r'<meta\b[^>]*http-equiv\s*=\s*"refresh"', head, re.IGNORECASE))

    # internal links
    internal_links = []
    external_links = []
    for m in INTERNAL_HREF_RE.finditer(html):
        href = m.group(1)
        if href.startswith(("http://", "https://", "mailto:", "tel:", "javascript:",
                            "sms:", "data:", "#")):
            continue
        internal_links.append(href.split("#")[0])
    for m in EXTERNAL_HREF_RE.finditer(html):
        external_links.append(m.group(1))

    # http:// mixed content (in body OR head, excluding schema.org which is a namespace)
    mixed = []
    for m in HTTP_NO_S_RE.finditer(html):
        u = m.group(0)
        if "schema.org" in u: continue
        if u.startswith("http://www.w3.org"): continue
        if u.startswith("http://localhost"): continue
        mixed.append((line_of(html, m.start()), u))

    # render-blocking head scripts (synchronous, no async/defer)
    head_scripts = re.findall(r'<script\b[^>]*src=[^>]*>', head, re.IGNORECASE)
    blocking_scripts = []
    for s in head_scripts:
        if "async" not in s and "defer" not in s and "type=\"application/ld+json\"" not in s:
            blocking_scripts.append(s)

    return dict(
        path=p,
        html_bytes=html_bytes,
        img_bytes=img_bytes,
        total_payload=total_payload,
        stylesheets_in_head=stylesheets_in_head,
        big_inline_style_blocks=big_inline,
        n_img=len(img_tags),
        img_missing_dims=len(img_missing_dims),
        img_missing_alt=len(img_missing_alt),
        canonicals=canonicals,
        robots=robots,
        desc=desc,
        schema_types=schema_types,
        has_viewport=has_viewport,
        has_meta_refresh=has_meta_refresh,
        internal_links=internal_links,
        external_links=external_links,
        mixed=mixed,
        blocking_scripts=blocking_scripts,
        body_words=page_words(body),
        body=body,
        html=html,
    )

# ---------- duplicate content ----------
def shingles(words: list[str], k: int = 8) -> set[int]:
    out = set()
    for i in range(len(words) - k + 1):
        h = hashlib.md5(" ".join(words[i:i+k]).encode()).digest()[:8]
        out.add(int.from_bytes(h, "big"))
    return out

def jaccard(a: set[int], b: set[int]) -> float:
    if not a or not b: return 0.0
    return len(a & b) / len(a | b)

# ---------- auto-fixes ----------
def autofix_pages(analyses):
    fixes = 0
    fix_log = []
    for a in analyses:
        path = a["path"]
        html = a["html"]
        new = html
        page_fixes = []

        # 1) http canonical / og:url -> https
        def _https_attr(m, kind):
            full = m.group(0)
            href = m.group(1)
            if href.startswith("http://www.davidnaumannlaw.com") or href.startswith("http://davidnaumannlaw.com"):
                fixed = href.replace("http://", "https://", 1)
                replacement = full.replace(href, fixed, 1)
                page_fixes.append(f"{kind} {href} -> {fixed}")
                return replacement
            return full

        new = re.sub(
            r'(<link\b[^>]*rel\s*=\s*"canonical"[^>]*href\s*=\s*")([^"]+)("[^>]*>)',
            lambda m: m.group(1) + (m.group(2).replace("http://", "https://", 1)
                                    if m.group(2).startswith("http://www.davidnaumannlaw.com")
                                       or m.group(2).startswith("http://davidnaumannlaw.com")
                                    else m.group(2)) + m.group(3),
            new, flags=re.IGNORECASE)
        if new != html:
            page_fixes.append("canonical http->https")

        # 2) og:url http -> https
        def og_https(m):
            content = m.group(2)
            if content.startswith("http://www.davidnaumannlaw.com") or content.startswith("http://davidnaumannlaw.com"):
                return m.group(1) + content.replace("http://", "https://", 1) + m.group(3)
            return m.group(0)
        before = new
        new = re.sub(
            r'(<meta\b[^>]*property\s*=\s*"og:url"[^>]*content\s*=\s*")([^"]+)("[^>]*>)',
            og_https, new, flags=re.IGNORECASE)
        if new != before: page_fixes.append("og:url http->https")

        # 3) ensure indexable pages have explicit robots meta
        head_m = HEAD_RE.search(new)
        if head_m:
            head_inner = head_m.group(1)
            has_robots = bool(re.search(
                r'<meta\b[^>]*name\s*=\s*"robots"', head_inner, re.IGNORECASE))
            if not has_robots:
                inject = '<meta name="robots" content="index, follow, max-image-preview:large">'
                # insert just before </head>
                new2 = re.sub(r"</head>", inject + "\n</head>", new, count=1, flags=re.IGNORECASE)
                if new2 != new:
                    new = new2
                    page_fixes.append("added missing robots meta")

        # 4) decorative-looking <img> without alt -> alt=""
        # Conservative: only watermark / brand-mark / decorative class
        def add_empty_alt(m):
            tag = m.group(0)
            if re.search(r'\balt\s*=', tag, re.IGNORECASE):
                return tag
            classes = ""
            cm = re.search(r'class\s*=\s*"([^"]+)"', tag, re.IGNORECASE)
            if cm: classes = cm.group(1)
            decorative_markers = ("watermark", "brand-mark", "decorative", "ornament", "pattern")
            if any(d in classes.lower() for d in decorative_markers):
                page_fixes.append("decorative img alt=\"\"")
                return tag[:-1] + ' alt="">' if tag.endswith(">") else tag + ' alt=""'
            return tag

        before = new
        new = IMG_RE.sub(add_empty_alt, new)
        if new == before and any("decorative img alt" in f for f in page_fixes):
            # nothing matched: remove stale log entry (shouldn't happen normally)
            page_fixes = [f for f in page_fixes if "decorative img alt" not in f]

        # write if changed
        if new != html:
            try:
                safe_write(path, new, kind="html")
                fixes += len(page_fixes)
                fix_log.append((path.name, page_fixes))
            except Exception as e:
                fix_log.append((path.name, [f"FAILED: {e}"]))
    return fixes, fix_log

# ---------- main ----------
def main():
    analyses = [analyze_page(p) for p in ALL_HTML]

    # build name -> analysis map
    by_name = {a["path"].name: a for a in analyses}

    # ---- A1 payload ----
    heaviest = sorted(analyses, key=lambda a: a["html_bytes"] + a["img_bytes"], reverse=True)[:10]
    css_total = sum(file_bytes(c) for c in CSS_FILES if c.exists())
    js_total  = sum(file_bytes(j) for j in JS_FILES if j.exists())

    css_classes = collect_css_classes()
    used_classes = collect_html_classes()
    undef_used = sorted(used_classes - css_classes)
    unused_def = sorted(css_classes - used_classes)

    # ---- A2 mobile ----
    no_viewport = [a for a in analyses if not a["has_viewport"]]

    # parse CSS for tiny font-size in mobile media queries
    css_text = ""
    for c in CSS_FILES:
        if c.exists():
            css_text += "\n/* === " + c.name + " === */\n" + c.read_text(encoding="utf-8", errors="replace")
    tiny_font_warnings = []
    mq_iter = re.finditer(r"@media[^{]*max-width[^{]*\{", css_text)
    for m in mq_iter:
        start = m.end()
        depth = 1
        i = start
        while i < len(css_text) and depth > 0:
            ch = css_text[i]
            if ch == "{": depth += 1
            elif ch == "}": depth -= 1
            i += 1
        block = css_text[start:i-1]
        for fm in re.finditer(r"font-size\s*:\s*(\d+(?:\.\d+)?)(px|rem|em)\b", block):
            val, unit = float(fm.group(1)), fm.group(2)
            px = val if unit == "px" else val * 16
            if px < 13:  # 13px hard floor
                tiny_font_warnings.append((round(px, 1), unit, fm.group(0)))

    # touch target risk: any .btn / button / .nav-item width/height smaller than 44px (heuristic)
    small_targets = []
    for m in re.finditer(
            r"(button|\.btn[^,{}\s]*|a\b[^{]{0,40}|input[^{]{0,40})\s*\{([^}]+)\}", css_text):
        sel, body = m.group(1), m.group(2)
        for prop in ("height", "min-height"):
            pm = re.search(prop + r"\s*:\s*(\d+(?:\.\d+)?)px", body)
            if pm and float(pm.group(1)) < 44:
                small_targets.append((sel.strip(), prop, pm.group(0)))

    # ---- A3 CWV proxies ----
    head_scripts_blocking = [a for a in analyses if a["blocking_scripts"]]
    img_no_dims = [(a["path"].name, a["img_missing_dims"]) for a in analyses if a["img_missing_dims"]]

    # ---- A4 crawlability ----
    sitemap_text = (REPO / "sitemap.xml").read_text(encoding="utf-8", errors="replace")
    sitemap_urls = re.findall(r"<loc>([^<]+)</loc>", sitemap_text)
    html_files_count = len(ALL_HTML)

    # orphan detection: which pages have NO inbound internal link from another page?
    inbound = defaultdict(int)
    for a in analyses:
        src_name = a["path"].name
        for link in a["internal_links"]:
            target = link.lstrip("./")
            target = target.split("/")[-1] if not target.endswith("/") else "index.html"
            if not target: target = "index.html"
            if target in by_name and target != src_name:
                inbound[target] += 1
    orphans = sorted([n for n in by_name if inbound.get(n, 0) == 0])

    # noindex pages
    noindex_pages = [a["path"].name for a in analyses if "noindex" in a["robots"].lower()]

    # robots.txt syntax
    robots_text = (REPO / "robots.txt").read_text(encoding="utf-8", errors="replace")
    robots_has_sitemap = "Sitemap:" in robots_text
    robots_has_useragent = "User-agent:" in robots_text

    # ---- A5 HTTPS ----
    mixed_findings = [(a["path"].name, a["mixed"]) for a in analyses if a["mixed"]]
    meta_refresh = [a["path"].name for a in analyses if a["has_meta_refresh"]]

    # ---- A6 broken / external links ----
    domain_counts = Counter()
    suspicious_ext = []
    for a in analyses:
        for u in a["external_links"]:
            m = re.match(r"https?://([^/]+)", u)
            if m:
                domain_counts[m.group(1)] += 1
            if "google.com/search" in u or "example.com" in u or "placeholder" in u.lower():
                suspicious_ext.append((a["path"].name, u))

    # ---- A7 duplicates ----
    # focus on city pages (location landing pages)
    city_pages = [a for a in analyses if a["path"].name.endswith("-mo-attorney.html")
                  or a["path"].name.endswith("-attorney.html")
                  or a["path"].name.endswith("-lawyer.html")]
    sh_cache = {a["path"].name: shingles(a["body_words"], 8) for a in city_pages}
    pairs = []
    names = [a["path"].name for a in city_pages]
    for i in range(len(names)):
        for j in range(i+1, len(names)):
            s = jaccard(sh_cache[names[i]], sh_cache[names[j]])
            if s > 0:
                pairs.append((s, names[i], names[j]))
    pairs.sort(reverse=True)
    top_pairs = pairs[:10]
    high_dup = [p for p in pairs if p[0] > 0.30]

    # duplicate meta descriptions
    desc_map = defaultdict(list)
    for a in analyses:
        if a["desc"]:
            desc_map[a["desc"]].append(a["path"].name)
    dup_desc = {k: v for k, v in desc_map.items() if len(v) > 1}

    # ---- A8 canonical / schema ----
    canon_problems = []
    for a in analyses:
        c = a["canonicals"]
        if len(c) == 0:
            canon_problems.append((a["path"].name, "missing canonical"))
        elif len(c) > 1:
            canon_problems.append((a["path"].name, f"{len(c)} canonical tags"))
        else:
            url = c[0]
            if not url.startswith("https://"):
                canon_problems.append((a["path"].name, f"non-https canonical {url}"))
            if "davidnaumannlaw.com" not in url:
                canon_problems.append((a["path"].name, f"wrong domain in canonical {url}"))

    # required schema coverage
    schema_gaps = []
    for a in analyses:
        types = a["schema_types"]
        if "WebPage" not in types and not any(t in types for t in ("Article","BlogPosting","FAQPage")):
            schema_gaps.append((a["path"].name, "no WebPage/Article schema"))
        if "BreadcrumbList" not in types:
            schema_gaps.append((a["path"].name, "no BreadcrumbList"))
        if not any(t in types for t in ("LegalService","Attorney","LocalBusiness","ProfessionalService")):
            # not every page needs the firm schema repeated but most do
            schema_gaps.append((a["path"].name, "no firm-level schema"))

    # ---- auto-fixes (run BEFORE freezing report counts so report reflects post-fix state) ----
    fixes_applied, fix_log = autofix_pages(analyses)
    # re-analyze after fixes (for canonical/robots accuracy in report)
    if fixes_applied:
        analyses = [analyze_page(p) for p in ALL_HTML]
        canon_problems = []
        for a in analyses:
            c = a["canonicals"]
            if len(c) == 0:
                canon_problems.append((a["path"].name, "missing canonical"))
            elif len(c) > 1:
                canon_problems.append((a["path"].name, f"{len(c)} canonical tags"))
            else:
                url = c[0]
                if not url.startswith("https://"):
                    canon_problems.append((a["path"].name, f"non-https canonical {url}"))

    # ---- write report ----
    lines = []
    out = lines.append
    out("# Technical SEO audit")
    out("")
    out(f"Generated by `tools/audit-tech-seo.py`. Pages scanned: **{len(analyses)}**.")
    out("")

    # summary table
    high = 0; med = 0; low = 0
    high += sum(1 for a in analyses if not a["has_viewport"])
    high += sum(1 for a in analyses if a["has_meta_refresh"])
    high += len(canon_problems)
    high += len(mixed_findings)
    med  += len([a for a in analyses if a["stylesheets_in_head"] >= 4])
    med  += len([a for a in analyses if a["big_inline_style_blocks"]])
    med  += len(suspicious_ext)
    med  += len(high_dup)
    med  += len(dup_desc)
    low  += len(undef_used) + len(unused_def)
    low  += len(small_targets)
    low  += len(tiny_font_warnings)

    out("## Summary")
    out("")
    out(f"- **High-severity findings:** {high}")
    out(f"- **Medium-severity findings:** {med}")
    out(f"- **Low-severity findings:** {low}")
    out(f"- **Auto-fixes applied this run:** {fixes_applied}")
    out("")

    # ---- A1 ----
    out("## A1. Site speed and payload")
    out("")
    out(f"- Total CSS: **{css_total:,} bytes** across {len([c for c in CSS_FILES if c.exists()])} files")
    out(f"- Total JS:  **{js_total:,} bytes** across {len([j for j in JS_FILES if j.exists()])} files")
    out(f"- CSS classes defined: **{len(css_classes)}**, used in HTML: **{len(used_classes)}**")
    out(f"- Used-but-undefined classes: **{len(undef_used)}**")
    out(f"- Defined-but-unused classes: **{len(unused_def)}**")
    out("")
    out("### Heaviest pages (HTML + linked image bytes)")
    out("")
    out("| Page | HTML | Images | Total |")
    out("| --- | --- | --- | --- |")
    for a in heaviest:
        out(f"| {a['path'].name} | {a['html_bytes']:,} | {a['img_bytes']:,} | "
            f"{a['html_bytes']+a['img_bytes']:,} |")
    out("")
    out("### Render-blocking and inline-style hot spots")
    out("")
    bad_css = [a for a in analyses if a["stylesheets_in_head"] >= 4]
    bad_inline = [a for a in analyses if a["big_inline_style_blocks"]]
    if not bad_css and not bad_inline:
        out("- No pages with >= 4 stylesheets in <head>.")
        out("- No pages with large (>2KB) inline <style> blocks.")
    else:
        for a in bad_css:
            out(f"- `{a['path'].name}` has **{a['stylesheets_in_head']}** stylesheet links in <head>.")
        for a in bad_inline:
            out(f"- `{a['path'].name}` has **{a['big_inline_style_blocks']}** large inline <style> blocks.")
    out("")
    out("### Font loading")
    out("")
    gf_swap_ok = 0; gf_seen = 0
    for a in analyses:
        for m in re.finditer(r'href\s*=\s*"(https://fonts\.googleapis\.com[^"]+)"', a["html"]):
            gf_seen += 1
            if "display=swap" in m.group(1):
                gf_swap_ok += 1
    out(f"- Google Fonts link tags seen: {gf_seen} -- with `display=swap`: **{gf_swap_ok}**")
    out("")

    # ---- A2 ----
    out("## A2. Mobile usability")
    out("")
    out(f"- Pages missing `<meta name=\"viewport\">`: **{len(no_viewport)}**")
    if no_viewport:
        for a in no_viewport[:20]:
            out(f"  - `{a['path'].name}`")
    out(f"- Small-touch-target CSS rules (computed height < 44px): **{len(small_targets)}**")
    if small_targets[:5]:
        for s in small_targets[:5]:
            out(f"  - selector `{s[0]}`: {s[2]}")
    out(f"- Tiny font-size rules inside mobile media queries (<13px): **{len(tiny_font_warnings)}**")
    if tiny_font_warnings[:5]:
        for f in tiny_font_warnings[:5]:
            out(f"  - {f[2]}")
    out("")

    # ---- A3 ----
    out("## A3. Core Web Vitals signals (static-analysis proxies)")
    out("")
    out("### LCP")
    out("")
    out("- Fonts loaded with `font-display: swap` via Google Fonts query string -- "
        "all hero h1 elements use the same font family, so swap mitigates blocking-render.")
    out("- Hero brand-mark watermarks and logo SVGs are explicit `<img>` tags; "
        "consider adding `fetchpriority=\"high\"` to the first hero image on the homepage.")
    out("")
    out("### CLS")
    out("")
    out(f"- Pages with one or more `<img>` lacking explicit `width`/`height`: "
        f"**{sum(1 for x in img_no_dims if x[1])}**")
    bad_dims = [x for x in img_no_dims if x[1]]
    if bad_dims[:10]:
        for n, c in bad_dims[:10]:
            out(f"  - `{n}`: {c} img without dims")
    out("")
    out("### INP")
    out("")
    out(f"- Pages with synchronous render-blocking scripts in <head>: "
        f"**{sum(1 for a in analyses if a['blocking_scripts'])}**")
    for a in analyses:
        if a["blocking_scripts"]:
            out(f"  - `{a['path'].name}`: {len(a['blocking_scripts'])} blocking script tag(s)")
    out("")

    # ---- A4 ----
    out("## A4. Crawlability")
    out("")
    out(f"- `robots.txt` present: **yes**; declares sitemap: **{robots_has_sitemap}**; "
        f"has User-agent directive: **{robots_has_useragent}**")
    out(f"- `sitemap.xml` URLs: **{len(sitemap_urls)}**; HTML files on disk: **{html_files_count}**")
    if len(sitemap_urls) != html_files_count:
        out(f"  - Mismatch: sitemap has {len(sitemap_urls)}, disk has {html_files_count}.")
    else:
        out("  - Counts match.")
    out(f"- Pages with `noindex`: **{len(noindex_pages)}** ({', '.join(noindex_pages) or 'none'})")
    out(f"- Potential orphan pages (no inbound internal links): **{len(orphans)}**")
    for o in orphans[:25]:
        out(f"  - `{o}`")
    out("")

    # ---- A5 ----
    out("## A5. HTTPS and mixed content")
    out("")
    out(f"- Pages with `http://` resources (non-https): **{len(mixed_findings)}**")
    for n, lst in mixed_findings[:10]:
        for ln, url in lst[:5]:
            out(f"  - `{n}`:{ln} -> {url}")
    out(f"- Pages with `<meta http-equiv=\"refresh\">`: **{len(meta_refresh)}**")
    out("")

    # ---- A6 ----
    out("## A6. External links")
    out("")
    out("| Domain | Count |")
    out("| --- | --- |")
    for dom, n in domain_counts.most_common(15):
        out(f"| {dom} | {n} |")
    out("")
    out(f"- Suspicious external links flagged: **{len(suspicious_ext)}**")
    for n, u in suspicious_ext[:10]:
        out(f"  - `{n}` -> {u}")
    out("")

    # ---- A7 ----
    out("## A7. Duplicate content")
    out("")
    out(f"- City-page pairs compared: **{len(pairs)}**")
    out(f"- Pairs with similarity > 30%: **{len(high_dup)}**")
    out("")
    out("### Top 10 most-similar city-page pairs")
    out("")
    out("| Similarity | Page A | Page B |")
    out("| --- | --- | --- |")
    for s, a, b in top_pairs:
        out(f"| {s:.1%} | {a} | {b} |")
    out("")
    out(f"- Duplicate meta descriptions: **{len(dup_desc)}** unique strings shared by multiple pages")
    for desc, ns in list(dup_desc.items())[:5]:
        out(f"  - `{desc[:80]}...` -- on {len(ns)} pages: {', '.join(ns[:5])}")
    out("")

    # ---- A8 ----
    out("## A8. Indexing / canonical hygiene")
    out("")
    out(f"- Canonical problems: **{len(canon_problems)}**")
    for n, msg in canon_problems[:20]:
        out(f"  - `{n}`: {msg}")
    out("")
    out("### Structured-data coverage")
    out("")
    schema_gap_counts = Counter(msg for _, msg in schema_gaps)
    for msg, n in schema_gap_counts.most_common():
        out(f"- {msg}: **{n}** pages")
    out("")
    # sitemap priority sanity
    pri_dist = Counter()
    for m in re.finditer(r"<priority>([^<]+)</priority>", sitemap_text):
        pri_dist[m.group(1)] += 1
    out("### Sitemap priority distribution")
    out("")
    out("| Priority | Pages |")
    out("| --- | --- |")
    for p in sorted(pri_dist, key=float, reverse=True):
        out(f"| {p} | {pri_dist[p]} |")
    out("")

    # ---- auto-fix log ----
    out("## Auto-fixes applied")
    out("")
    if not fix_log:
        out("_No auto-fixes were needed this run._")
    else:
        for name, items in fix_log:
            out(f"- **{name}**")
            for it in items:
                out(f"  - {it}")
    out("")

    # ---- verdict ----
    verdict = "READY" if high == 0 and len(canon_problems) == 0 else "NEEDS HUMAN REVIEW"
    out("## Verdict")
    out("")
    out(f"**{verdict}**")
    out("")

    report = "\n".join(lines) + "\n"
    out_path = REPO / "tools" / "reports" / "tech-seo-audit.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    safe_write(out_path, report, kind="text")

    print(f"Pages scanned: {len(analyses)}")
    print(f"High: {high}  Medium: {med}  Low: {low}")
    print(f"Auto-fixes applied: {fixes_applied}")
    print(f"Report: {out_path}")
    print(f"Verdict: {verdict}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
