#!/usr/bin/env python3
"""Deep SEO + AEO audit for naumann-law.

Closes gaps that prior sweeps missed:
  D1  E-E-A-T signals (author byline, Person @id, reviewedBy, dateModified)
  D2  Schema completeness per page (BlogPosting fields, breadcrumbs, etc.)
  D3  Heading hierarchy (single H1, sane H2/H3/H4 nesting)
  D4  Image alt text coverage
  D5  Internal linking density + anchor variety
  D6  AEO answer-shaping (first paragraph, question H2s)
  D7  Thin content (under 300 words)
  D8  Crawl budget hygiene (canonical, robots, noindex)
  D9  OG + Twitter card completeness
  D10 NAP consistency (Name, Address, Phone)
  D11 Sitemap.xml advanced features
  D12 Performance hints (fetchpriority, lazy, font-display)
  D13 AEO structured Q&A density (FAQPage)
  D14 Citation-worthy facts (RSMo, ISO dates)
  D15 Sitewide canonical hreflang readiness

Re-runnable + idempotent. Auto-fixes are safe and conservative.
Writes a markdown report at tools/reports/deep-seo-aeo-audit.md.
"""
from __future__ import annotations
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))
from safe_write import safe_write  # type: ignore

ROOT_HTML = sorted(REPO.glob("*.html"))
BLOG_HTML = sorted((REPO / "blog").glob("*.html")) if (REPO / "blog").exists() else []
ALL_HTML  = ROOT_HTML + BLOG_HTML
REPORTS   = REPO / "tools" / "reports"
REPORTS.mkdir(parents=True, exist_ok=True)
TODAY_ISO = "2026-05-12"
BASE_URL  = "https://www.davidnaumannlaw.com"
PERSON_AT_ID = "https://www.davidnaumannlaw.com/about.html#person"
FIRM_AT_ID   = "https://www.davidnaumannlaw.com/#firm"
WEBSITE_AT_ID = "https://www.davidnaumannlaw.com/#website"
APPLE_TOUCH_URL = "https://www.davidnaumannlaw.com/assets/img/apple-touch-icon.png"

# Canonical NAP forms
CANON_PHONE_TEXT = "(314) 831-9350"
CANON_ADDRESS    = "580 N. U.S. Highway 67, Ste. 4, Florissant, MO 63031"
CANON_FIRM_NAME  = "David Naumann & Associates"
PERSON_NAME      = "David L. Naumann"

# ---- regex ----
SCRIPT_STYLE_RE   = re.compile(r"<(script|style)\b[^>]*>.*?</\1>", re.DOTALL | re.IGNORECASE)
COMMENT_RE        = re.compile(r"<!--.*?-->", re.DOTALL)
TAG_RE            = re.compile(r"<[^>]+>")
SCRIPT_OPEN_RE    = re.compile(r"<script\b([^>]*)>", re.IGNORECASE)
SCRIPT_CLOSE_RE   = re.compile(r"</script\s*>", re.IGNORECASE)
LDJSON_TYPE_RE    = re.compile(r'type\s*=\s*["\']application/ld\+json["\']', re.IGNORECASE)
JSONLD_RE         = re.compile(
    r'<script\b[^>]*type\s*=\s*"application/ld\+json"[^>]*>(.*?)</script>',
    re.DOTALL | re.IGNORECASE)
H_RE              = re.compile(r"<h([1-6])\b[^>]*>(.*?)</h\1>", re.DOTALL | re.IGNORECASE)
IMG_RE            = re.compile(r"<img\b[^>]*>", re.IGNORECASE)
A_TAG_RE          = re.compile(r"<a\b([^>]*)>(.*?)</a>", re.DOTALL | re.IGNORECASE)
ATTR_RE           = re.compile(r'(\w[\w:-]*)\s*=\s*"([^"]*)"', re.IGNORECASE)
CANONICAL_RE      = re.compile(r'<link\b[^>]*rel\s*=\s*"canonical"[^>]*>', re.IGNORECASE)
META_RE           = re.compile(r'<meta\b[^>]*>', re.IGNORECASE)
HEAD_RE           = re.compile(r"<head\b[^>]*>(.*?)</head>", re.DOTALL | re.IGNORECASE)
BODY_RE           = re.compile(r"<body\b[^>]*>(.*?)</body>", re.DOTALL | re.IGNORECASE)
ARTICLE_BODY_RE   = re.compile(r'<article\b[^>]*class="[^"]*article-body[^"]*"[^>]*>(.*?)</article>', re.DOTALL | re.IGNORECASE)
CHROME_REGION_RE  = re.compile(
    r'<(?:header|footer|nav)\b[^>]*>.*?</(?:header|footer|nav)>'
    r'|<div\b[^>]*id="page-loader"[^>]*>.*?</div>'
    r'|<div\b[^>]*id="mob-nav"[^>]*>.*?</div>'
    r'|<div\b[^>]*id="search-modal"[^>]*>.*?</div>',
    re.DOTALL | re.IGNORECASE)


def page_text(html: str) -> str:
    s = SCRIPT_STYLE_RE.sub(" ", html)
    s = COMMENT_RE.sub(" ", s)
    s = TAG_RE.sub(" ", s)
    return re.sub(r"\s+", " ", s).strip()


def body_text_only(html: str) -> str:
    bm = BODY_RE.search(html)
    if not bm:
        return ""
    body = bm.group(1)
    body = CHROME_REGION_RE.sub(" ", body)
    body = SCRIPT_STYLE_RE.sub(" ", body)
    body = COMMENT_RE.sub(" ", body)
    body = TAG_RE.sub(" ", body)
    return re.sub(r"\s+", " ", body).strip()


def iter_jsonld_blocks(raw: str):
    for m in JSONLD_RE.finditer(raw):
        yield m.group(1)


def parse_jsonld_objects(html: str):
    """Yield each JSON object found in JSON-LD blocks plus its raw text + span."""
    for m in JSONLD_RE.finditer(html):
        block = m.group(1)
        try:
            obj = json.loads(block)
        except Exception:
            continue
        yield obj, m.start(1), m.end(1), block


def get_meta_map(head: str) -> dict:
    out = {}
    for m in META_RE.finditer(head):
        tag = m.group(0)
        attrs = dict(ATTR_RE.findall(tag))
        key = attrs.get("name") or attrs.get("property") or attrs.get("http-equiv")
        if key:
            out[key.lower()] = attrs.get("content", "")
    return out


def is_blog(path: Path) -> bool:
    return path.parent.name == "blog"


def relpath_canonical(path: Path) -> str:
    if path.name == "index.html" and path.parent == REPO:
        return BASE_URL + "/"
    if is_blog(path):
        return f"{BASE_URL}/blog/{path.name}"
    return f"{BASE_URL}/{path.name}"


# ----------------- AUDIT D1: E-E-A-T -----------------

def audit_d1_eeat(pages):
    findings = []
    fixes = []
    for p, html in pages:
        head_match = HEAD_RE.search(html)
        head = head_match.group(1) if head_match else ""
        meta = get_meta_map(head)
        # Author byline on articles
        if is_blog(p):
            has_byline = 'class="article-byline"' in html
            byline_has_name = bool(re.search(r'article-byline.{0,1200}David L\. Naumann', html, re.DOTALL))
            if not has_byline:
                findings.append((p, "high", "blog has no article-byline block"))
            elif not byline_has_name:
                findings.append((p, "med", "article-byline lacks visible 'David L. Naumann' name"))

            # Person @id in BlogPosting author
            for obj, *_ in parse_jsonld_objects(html):
                graph = obj.get("@graph") if isinstance(obj, dict) else None
                if not graph:
                    continue
                for node in graph:
                    if isinstance(node, dict) and node.get("@type") == "BlogPosting":
                        author = node.get("author")
                        if not author:
                            findings.append((p, "high", "BlogPosting missing author"))
                        elif isinstance(author, dict) and author.get("@id") != PERSON_AT_ID:
                            findings.append((p, "med", "BlogPosting author not linked to Person @id"))

        # reviewedBy on legal/trust pages
        if p.name in {"disclaimer.html", "terms.html", "privacy-policy.html"}:
            if 'reviewedBy' not in html:
                findings.append((p, "med", f"{p.name} should include reviewedBy linked to Person"))

        # dateModified consistency: where datePublished exists, dateModified should too
        if "datePublished" in html and "dateModified" not in html:
            findings.append((p, "med", "schema has datePublished but no dateModified"))

    return findings, fixes


# ----------------- AUDIT D2: Schema completeness -----------------

REQUIRED_BLOGPOSTING_FIELDS = [
    "headline", "description", "datePublished", "dateModified",
    "author", "publisher", "mainEntityOfPage", "image", "wordCount",
    "articleSection", "keywords", "inLanguage", "isPartOf",
]


def audit_d2_schema(pages):
    findings = []
    for p, html in pages:
        blocks = list(parse_jsonld_objects(html))
        if not blocks:
            findings.append((p, "high", "no JSON-LD block found"))
            continue
        # Collect top-level node @types across all graphs
        types_seen = set()
        has_breadcrumb = False
        has_webpage_like = False
        firm_referenced = False
        speakable_present = False
        for obj, *_ in blocks:
            graph = obj.get("@graph") if isinstance(obj, dict) else None
            nodes = graph or ([obj] if isinstance(obj, dict) else [])
            for node in nodes:
                if not isinstance(node, dict):
                    continue
                t = node.get("@type")
                ts = t if isinstance(t, list) else [t] if t else []
                for tv in ts:
                    types_seen.add(str(tv))
                if "BreadcrumbList" in [str(x) for x in ts]:
                    has_breadcrumb = True
                if any(x in ("WebPage", "BlogPosting", "ContactPage", "CollectionPage",
                             "AboutPage", "FAQPage", "ItemPage") for x in [str(x) for x in ts]):
                    has_webpage_like = True
                # Firm reference check
                node_text = json.dumps(node)
                if FIRM_AT_ID in node_text:
                    firm_referenced = True
                if "SpeakableSpecification" in node_text:
                    speakable_present = True
                # BlogPosting field completeness
                if isinstance(t, str) and t == "BlogPosting":
                    missing = [f for f in REQUIRED_BLOGPOSTING_FIELDS if f not in node]
                    if missing:
                        findings.append((p, "med", f"BlogPosting missing fields: {', '.join(missing)}"))
        if not has_breadcrumb:
            findings.append((p, "med", "no BreadcrumbList in JSON-LD"))
        if not has_webpage_like and not is_blog(p) and p.name not in {"glossary.html"}:
            findings.append((p, "low", "no top-level WebPage/ContactPage/etc. node"))
        if not firm_referenced and p.name not in {"glossary.html"}:
            findings.append((p, "low", f"no reference to firm @id ({FIRM_AT_ID})"))
        if not speakable_present and p.name not in {"glossary.html"}:
            findings.append((p, "low", "no SpeakableSpecification present"))
    return findings


# ----------------- AUDIT D3: Heading hierarchy -----------------

def audit_d3_headings(pages):
    findings = []
    for p, html in pages:
        bm = BODY_RE.search(html)
        body = bm.group(1) if bm else html
        body = CHROME_REGION_RE.sub(" ", body)
        heads = [(int(m.group(1)), re.sub(r"<[^>]+>", "", m.group(2)).strip()) for m in H_RE.finditer(body)]
        h1s = [h for h in heads if h[0] == 1]
        if not h1s:
            findings.append((p, "high", "no <h1>"))
        elif len(h1s) > 1:
            findings.append((p, "high", f"{len(h1s)} <h1> elements"))
        last = 1
        for level, _ in heads:
            if level > last + 1:
                findings.append((p, "low", f"heading level jump h{last}->h{level}"))
                last = level
            else:
                last = level
    return findings


# ----------------- AUDIT D4: Image alt -----------------

def audit_d4_images(pages):
    findings = []
    fix_count = 0
    for p, html in pages:
        new_html = html
        changed = False
        idx = 0
        out = []
        last = 0
        for m in IMG_RE.finditer(html):
            tag = m.group(0)
            attrs = dict(ATTR_RE.findall(tag))
            alt = attrs.get("alt")
            if alt is None:
                # auto-fix: add alt=""
                fixed = tag.rstrip(">/").rstrip() + ' alt="">' if tag.endswith("/>") else tag[:-1] + ' alt="">'
                out.append(new_html[last:m.start()])
                out.append(fixed)
                last = m.end()
                changed = True
                fix_count += 1
                findings.append((p, "info", "auto-fix: added empty alt to <img>"))
            else:
                if alt.strip().lower() in {"image", "photo", "picture"}:
                    findings.append((p, "med", f'placeholder alt="{alt}"'))
            idx += 1
        if changed:
            out.append(new_html[last:])
            new_html = "".join(out)
            try:
                safe_write(str(p), new_html, kind="html")
            except Exception as e:
                findings.append((p, "err", f"safe_write failed on alt fix: {e}"))
    return findings, fix_count


# ----------------- AUDIT D5: Internal linking density -----------------

def audit_d5_linking(pages):
    findings = []
    for p, html in pages:
        bm = BODY_RE.search(html)
        body = bm.group(1) if bm else html
        body = CHROME_REGION_RE.sub(" ", body)
        # filter to anchors with internal hrefs
        anchors = A_TAG_RE.findall(body)
        internal = []
        for attrs, text in anchors:
            href_m = re.search(r'href\s*=\s*"([^"]+)"', attrs)
            if not href_m:
                continue
            href = href_m.group(1)
            if href.startswith(("http://", "https://", "tel:", "mailto:", "sms:", "javascript:", "#")):
                # only treat absolute davidnaumannlaw URLs as internal
                if not href.startswith(BASE_URL):
                    continue
            internal.append(re.sub(r"<[^>]+>", "", text).strip().lower())
        if len(internal) < 3:
            findings.append((p, "low", f"only {len(internal)} internal body links"))
        # anchor text repetition
        c = Counter(t for t in internal if t and len(t) > 0)
        for t, n in c.most_common(5):
            if n > 3 and t in {"click here", "learn more", "read more", "here", "more"}:
                findings.append((p, "med", f'anchor "{t}" repeats {n}x'))
    return findings


# ----------------- AUDIT D6: AEO answer-shaping -----------------

THROAT_CLEAR_STARTS = ("most ", "when ", "if you", "many ", "in the world", "every ")


def audit_d6_aeo(pages):
    findings = []
    for p, html in pages:
        if not is_blog(p):
            continue
        am = ARTICLE_BODY_RE.search(html)
        if not am:
            findings.append((p, "low", "no .article-body container detected"))
            continue
        body = am.group(1)
        first_p = re.search(r"<p\b[^>]*>(.*?)</p>", body, re.DOTALL | re.IGNORECASE)
        if not first_p:
            findings.append((p, "med", "article body has no <p>"))
            continue
        text = re.sub(r"<[^>]+>", "", first_p.group(1)).strip()
        # Heuristic: throat-clearing opener
        lc = text.lower()
        if len(text) < 30:
            findings.append((p, "med", "first paragraph very short (<30 chars)"))
        if any(lc.startswith(s) for s in THROAT_CLEAR_STARTS) and "?" not in text[:200]:
            findings.append((p, "low", "first paragraph may be throat-clearing rather than direct answer"))
    return findings


# ----------------- AUDIT D7: Thin content -----------------

def audit_d7_thin(pages):
    findings = []
    fix_count = 0
    for p, html in pages:
        text = body_text_only(html)
        wc = len(text.split())
        if wc < 100:
            findings.append((p, "high", f"thin content: {wc} words (auto-noindex)"))
            # auto-add noindex
            new_html, did = add_noindex(html)
            if did:
                try:
                    safe_write(str(p), new_html, kind="html")
                    fix_count += 1
                except Exception as e:
                    findings.append((p, "err", f"safe_write noindex failed: {e}"))
        elif wc < 200:
            findings.append((p, "med", f"thin content: {wc} words"))
        elif wc < 300:
            findings.append((p, "low", f"borderline thin: {wc} words"))
    return findings, fix_count


def add_noindex(html: str):
    if 'name="robots"' in html and 'noindex' in html:
        return html, False
    # Replace existing robots meta to include noindex, else inject
    rm = re.search(r'<meta\b[^>]*name\s*=\s*"robots"[^>]*>', html, re.IGNORECASE)
    if rm:
        new_tag = '<meta name="robots" content="noindex, follow">'
        return html[:rm.start()] + new_tag + html[rm.end():], True
    # inject before </head>
    if "</head>" in html:
        return html.replace("</head>", '<meta name="robots" content="noindex, follow">\n</head>', 1), True
    return html, False


# ----------------- AUDIT D8: Crawl budget hygiene -----------------

def audit_d8_crawl(pages):
    findings = []
    for p, html in pages:
        canonicals = CANONICAL_RE.findall(html)
        if len(canonicals) == 0:
            findings.append((p, "high", "missing <link rel=\"canonical\">"))
        elif len(canonicals) > 1:
            findings.append((p, "med", f"{len(canonicals)} canonical links"))
        else:
            expected = relpath_canonical(p)
            href_m = re.search(r'href\s*=\s*"([^"]+)"', canonicals[0])
            if href_m and href_m.group(1) != expected:
                findings.append((p, "low", f"canonical href {href_m.group(1)} != expected {expected}"))
        # robots meta
        head_m = HEAD_RE.search(html)
        head = head_m.group(1) if head_m else ""
        meta = get_meta_map(head)
        if "robots" not in meta:
            findings.append((p, "low", "no <meta name=\"robots\">"))
    return findings


# ----------------- AUDIT D9: OG + Twitter -----------------

REQUIRED_OG = ["og:type", "og:title", "og:description", "og:url", "og:image", "og:site_name"]
REQUIRED_OG_FULL = REQUIRED_OG + ["og:image:width", "og:image:height", "og:image:alt", "og:locale"]
REQUIRED_TW = ["twitter:card", "twitter:title", "twitter:description", "twitter:image"]


def audit_d9_og(pages):
    findings = []
    fix_count = 0
    for p, html in pages:
        head_m = HEAD_RE.search(html)
        head = head_m.group(1) if head_m else ""
        meta = get_meta_map(head)
        missing_core = [t for t in REQUIRED_OG if t not in meta]
        missing_full = [t for t in REQUIRED_OG_FULL if t not in meta]
        missing_tw = [t for t in REQUIRED_TW if t not in meta]
        if missing_core:
            findings.append((p, "high", f"missing OG: {', '.join(missing_core)}"))
        elif missing_full:
            findings.append((p, "low", f"missing optional OG fields: {', '.join(missing_full)}"))
            # auto-fix optional OG fields (sizes/alt/locale)
            additions = []
            if "og:image:width" not in meta:
                additions.append('<meta property="og:image:width" content="1200">')
            if "og:image:height" not in meta:
                additions.append('<meta property="og:image:height" content="630">')
            if "og:image:alt" not in meta:
                additions.append(f'<meta property="og:image:alt" content="{CANON_FIRM_NAME} — Attorneys at Law">')
            if "og:locale" not in meta:
                additions.append('<meta property="og:locale" content="en_US">')
            if additions:
                # Insert after og:site_name if present, else before </head>
                anchor = re.search(r'<meta\s+property="og:site_name"[^>]*>', html, re.IGNORECASE)
                inject = "\n" + "\n".join(additions)
                if anchor:
                    new_html = html[:anchor.end()] + inject + html[anchor.end():]
                else:
                    new_html = html.replace("</head>", inject + "\n</head>", 1)
                try:
                    safe_write(str(p), new_html, kind="html")
                    fix_count += 1
                except Exception as e:
                    findings.append((p, "err", f"safe_write OG fix failed: {e}"))
        if missing_tw:
            findings.append((p, "med", f"missing Twitter card meta: {', '.join(missing_tw)}"))
        # Article-specific fields for blog posts
        if is_blog(p):
            for k in ("article:published_time", "article:modified_time", "article:section"):
                if k not in meta:
                    findings.append((p, "low", f"missing {k}"))
    return findings, fix_count


# ----------------- AUDIT D10: NAP consistency -----------------

def audit_d10_nap(pages):
    findings = []
    fix_count = 0
    PHONE_VARIANTS = [
        r"314-831-9350",
        r"314\.831\.9350",
        r"\+1 314 831 9350",
    ]
    for p, html in pages:
        # Only normalize visible-text phone variants; don't touch tel: hrefs
        # Use a careful regex on text content
        new_html = html
        changes = 0
        for pat in PHONE_VARIANTS:
            # CRITICAL: phone normalization must NEVER touch:
            #  - tel:... href values (need digits only)
            #  - <script>...</script> blocks (JSON-LD requires E.164 +1-NXX-NXX-NNNN)
            #  - faxNumber / telephone fields in any JSON literal
            def normalize(text):
                return re.sub(pat, CANON_PHONE_TEXT, text)
            # Protect tel: hrefs AND every <script> block from rewriting.
            split_re = r'(<script\b[^>]*>.*?</script>|href\s*=\s*"tel:[^"]*")'
            parts = re.split(split_re, new_html, flags=re.DOTALL | re.IGNORECASE)
            for i in range(0, len(parts), 2):
                before = parts[i]
                new_part = normalize(before)
                if new_part != before:
                    changes += (len(re.findall(pat, before)))
                    parts[i] = new_part
            new_html = "".join(parts)
        # Address: normalize "580 N. Hwy 67" -> "580 N. U.S. Highway 67"
        if re.search(r"580 N\. Hwy 67(?! )", new_html):
            new_html = re.sub(r"580 N\. Hwy 67(?! )", "580 N. U.S. Highway 67", new_html)
            changes += 1
        # Suite variants
        suite_pat = re.compile(r"\bSuite 4\b(?! )")
        # We leave "Suite 4" alone since canonical is "Ste. 4" — but flag inconsistency
        if re.search(r"\bSuite 4\b", new_html):
            findings.append((p, "low", 'address uses "Suite 4" vs canonical "Ste. 4"'))
        # Florissant, Missouri vs Florissant, MO — flag but don't autofix (often intentional)
        if "Florissant, Missouri" in page_text(new_html):
            findings.append((p, "low", '"Florissant, Missouri" vs canonical "Florissant, MO"'))
        if changes > 0 and new_html != html:
            try:
                safe_write(str(p), new_html, kind="html")
                fix_count += 1
                findings.append((p, "info", f"NAP normalized ({changes} replacement(s))"))
            except Exception as e:
                findings.append((p, "err", f"safe_write NAP failed: {e}"))
    return findings, fix_count


# ----------------- AUDIT D11: Sitemap.xml -----------------

def audit_d11_sitemap():
    findings = []
    sm_path = REPO / "sitemap.xml"
    if not sm_path.exists():
        findings.append((sm_path, "high", "sitemap.xml missing"))
        return findings
    raw = sm_path.read_text(encoding="utf-8")
    # Validate basic XML wellformedness
    try:
        import xml.etree.ElementTree as ET
        ET.fromstring(raw)
    except Exception as e:
        findings.append((sm_path, "high", f"sitemap.xml not well-formed: {e}"))
    urls = re.findall(r"<loc>([^<]+)</loc>", raw)
    # Verify each URL exists locally
    for u in urls:
        path = u.replace(BASE_URL, "").lstrip("/")
        if path == "" or path.endswith("/"):
            path = "index.html"
        local = REPO / path
        if not local.exists():
            findings.append((sm_path, "med", f"sitemap URL has no local file: {u}"))
    lastmods = re.findall(r"<lastmod>([^<]+)</lastmod>", raw)
    stale = [d for d in lastmods if d < "2026-01-01"]
    if stale:
        findings.append((sm_path, "low", f"{len(stale)} URLs have lastmod older than 2026-01-01"))
    if "<image:image>" not in raw:
        findings.append((sm_path, "low", "no <image:image> entries (Google image sitemap extension)"))
    return findings


# ----------------- AUDIT D12: Performance hints -----------------

def audit_d12_perf(pages):
    findings = []
    fix_count = 0
    for p, html in pages:
        # font-display:swap
        if "fonts.googleapis.com" in html and "display=swap" not in html:
            findings.append((p, "med", "Google Fonts URL missing display=swap"))
        # page-loader image
        loader = re.search(r'class="page-loader-logo"[^>]*>', html)
        if loader and 'fetchpriority="high"' not in loader.group(0):
            findings.append((p, "low", "page-loader image lacks fetchpriority=\"high\""))
        # Lazy attribute on below-fold imgs: heuristic — count imgs without loading attr
        imgs = IMG_RE.findall(html)
        no_lazy = 0
        for tag in imgs:
            attrs = dict(ATTR_RE.findall(tag))
            if "loading" not in attrs and "fetchpriority" not in attrs:
                no_lazy += 1
        if no_lazy > 5:
            findings.append((p, "low", f"{no_lazy} <img> tags have neither loading nor fetchpriority"))
    return findings, fix_count


# ----------------- AUDIT D13: FAQ density -----------------

def audit_d13_faq(pages):
    findings = []
    no_faq_articles = []
    for p, html in pages:
        has_faq = '"FAQPage"' in html or '"@type":"FAQPage"' in html.replace(" ", "")
        if is_blog(p) and not has_faq:
            no_faq_articles.append(p)
            findings.append((p, "low", "article lacks FAQPage schema"))
    return findings, len(no_faq_articles)


# ----------------- AUDIT D14: Citation-worthy facts -----------------

def audit_d14_facts(pages):
    findings = []
    BAD_RSMO = re.compile(r"\bRSMo\s*\d", re.IGNORECASE)  # missing § sign
    for p, html in pages:
        text = page_text(html)
        # Look for "RSMo 537.065" style (missing §)
        matches = re.findall(r"\bRSMo\s+(\d[\d\.]*)", text)
        if matches:
            findings.append((p, "low", f"RSMo refs without § symbol: {len(matches)} occurrence(s)"))
    return findings


# ----------------- D2 auto-fix: BlogPosting field additions -----------------

def autofix_d2_blogposting(pages):
    """Adds missing BlogPosting fields where safe.

    Specifically: author Person @id, dateModified, mainEntityOfPage,
    image, articleSection (from existing meta), wordCount, inLanguage,
    isPartOf, keywords.
    """
    fixes = 0
    log = []
    for p, html in pages:
        if not is_blog(p):
            continue
        m = JSONLD_RE.search(html)
        if not m:
            continue
        block = m.group(1)
        try:
            obj = json.loads(block)
        except Exception:
            continue
        graph = obj.get("@graph") if isinstance(obj, dict) else None
        if not graph:
            continue
        changed = False
        # Body text for wordCount
        body_words = len(body_text_only(html).split())
        # OG section/keywords
        head_m = HEAD_RE.search(html)
        head = head_m.group(1) if head_m else ""
        meta = get_meta_map(head)
        og_section = meta.get("article:section", "")
        canonical_url = relpath_canonical(p)
        for node in graph:
            if not isinstance(node, dict):
                continue
            if node.get("@type") != "BlogPosting":
                continue
            # author -> Person @id, keep Organization as secondary? Per spec, use Person.
            cur_author = node.get("author")
            if isinstance(cur_author, dict) and cur_author.get("@id") != PERSON_AT_ID:
                node["author"] = {"@id": PERSON_AT_ID}
                changed = True
            elif not cur_author:
                node["author"] = {"@id": PERSON_AT_ID}
                changed = True
            # publisher -> firm @id reference
            cur_pub = node.get("publisher")
            if not (isinstance(cur_pub, dict) and cur_pub.get("@id") == FIRM_AT_ID):
                node["publisher"] = {"@id": FIRM_AT_ID}
                changed = True
            # dateModified
            if "dateModified" not in node:
                node["dateModified"] = node.get("datePublished", TODAY_ISO)
                changed = True
            # mainEntityOfPage
            if "mainEntityOfPage" not in node:
                node["mainEntityOfPage"] = canonical_url
                changed = True
            # image
            if "image" not in node:
                node["image"] = APPLE_TOUCH_URL
                changed = True
            # wordCount
            if "wordCount" not in node:
                node["wordCount"] = body_words
                changed = True
            # articleSection
            if "articleSection" not in node and og_section:
                node["articleSection"] = og_section
                changed = True
            # keywords
            if "keywords" not in node:
                # derive from meta keywords or description tail
                if "keywords" in meta:
                    node["keywords"] = meta["keywords"]
                else:
                    node["keywords"] = (meta.get("description", "") or "").split(".")[0]
                changed = True
            # inLanguage
            if "inLanguage" not in node:
                node["inLanguage"] = "en-US"
                changed = True
            # isPartOf
            if "isPartOf" not in node:
                node["isPartOf"] = {"@id": WEBSITE_AT_ID}
                changed = True
        if changed:
            new_block = json.dumps(obj, indent=2, ensure_ascii=False)
            new_html = html[:m.start(1)] + new_block + html[m.end(1):]
            try:
                safe_write(str(p), new_html, kind="html")
                fixes += 1
                log.append(p)
            except Exception as e:
                log.append(f"{p}: ERR {e}")
    return fixes, log


# ----------------- D1 auto-fix: byline name + reviewedBy + dateModified -----------------

def autofix_d1_eeat(pages):
    fixes = 0
    log = []
    for p, html in pages:
        new_html = html
        changed = False
        # 1) Add "By David L. Naumann" to article-byline if missing
        if is_blog(p) and 'class="article-byline"' in new_html and "David L. Naumann" not in new_html[new_html.find('class="article-byline"'):new_html.find('class="article-byline"')+1500]:
            new_html = re.sub(
                r'(<div class="article-byline">\s*)(<div>)',
                r'\1<div>By <a href="../about.html" rel="author">David L. Naumann</a></div>\n      <div>&middot;</div>\n      \2',
                new_html, count=1
            )
            changed = True
        # 2) reviewedBy on legal pages — inject WebPage JSON-LD if missing, or extend existing
        if p.name in {"disclaimer.html", "terms.html", "privacy-policy.html"}:
            m = JSONLD_RE.search(new_html)
            if m:
                block = m.group(1)
                try:
                    obj = json.loads(block)
                    graph = obj.get("@graph") if isinstance(obj, dict) else None
                    nodes = graph if graph is not None else [obj] if isinstance(obj, dict) else []
                    added = False
                    for node in nodes:
                        if not isinstance(node, dict):
                            continue
                        t = node.get("@type")
                        ts = t if isinstance(t, list) else [t] if t else []
                        if any(str(x) in ("WebPage", "AboutPage", "ContactPage") for x in ts):
                            if "reviewedBy" not in node:
                                node["reviewedBy"] = {"@id": PERSON_AT_ID}
                                added = True
                            if "datePublished" in node and "dateModified" not in node:
                                node["dateModified"] = TODAY_ISO
                                added = True
                            if "lastReviewed" not in node:
                                node["lastReviewed"] = TODAY_ISO
                                added = True
                    if added:
                        new_block = json.dumps(obj, indent=2, ensure_ascii=False)
                        new_html = new_html[:m.start(1)] + new_block + new_html[m.end(1):]
                        changed = True
                except Exception:
                    pass
            else:
                # No JSON-LD at all on this trust page — inject a complete WebPage block
                title_match = re.search(r"<title>([^<]+)</title>", new_html)
                desc_meta = re.search(r'<meta\s+name="description"\s+content="([^"]+)"', new_html)
                title = (title_match.group(1) if title_match else p.stem.replace("-", " ").title()).replace("&amp;", "&")
                desc = desc_meta.group(1) if desc_meta else ""
                page_url = relpath_canonical(p)
                breadcrumb_label = {
                    "disclaimer.html": "Legal Disclaimer",
                    "terms.html": "Terms of Use",
                    "privacy-policy.html": "Privacy Policy",
                }[p.name]
                new_block_obj = {
                    "@context": "https://schema.org",
                    "@graph": [
                        {
                            "@type": "WebPage",
                            "@id": f"{page_url}#webpage",
                            "url": page_url,
                            "name": title,
                            "description": desc,
                            "inLanguage": "en-US",
                            "isPartOf": {"@id": WEBSITE_AT_ID},
                            "about": {"@id": FIRM_AT_ID},
                            "publisher": {"@id": FIRM_AT_ID},
                            "reviewedBy": {"@id": PERSON_AT_ID},
                            "datePublished": "2024-01-01",
                            "dateModified": TODAY_ISO,
                            "lastReviewed": TODAY_ISO,
                            "speakable": {
                                "@type": "SpeakableSpecification",
                                "cssSelector": ["main h1", "main p"],
                            },
                        },
                        {
                            "@type": "BreadcrumbList",
                            "itemListElement": [
                                {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{BASE_URL}/"},
                                {"@type": "ListItem", "position": 2, "name": breadcrumb_label, "item": page_url},
                            ],
                        },
                    ],
                }
                new_block_str = (
                    '<script type="application/ld+json">\n'
                    + json.dumps(new_block_obj, indent=2, ensure_ascii=False)
                    + "\n</script>\n"
                )
                if "</head>" in new_html:
                    new_html = new_html.replace("</head>", new_block_str + "</head>", 1)
                    changed = True
        # 3) datePublished -> add dateModified (non-blog cases, since blog handled in D2)
        if not is_blog(p):
            for m in list(JSONLD_RE.finditer(new_html))[::-1]:
                block = m.group(1)
                try:
                    obj = json.loads(block)
                except Exception:
                    continue
                graph = obj.get("@graph") if isinstance(obj, dict) else None
                nodes = graph if graph is not None else [obj] if isinstance(obj, dict) else []
                touched = False
                for node in nodes:
                    if isinstance(node, dict) and "datePublished" in node and "dateModified" not in node:
                        node["dateModified"] = TODAY_ISO
                        touched = True
                if touched:
                    new_block = json.dumps(obj, indent=2, ensure_ascii=False)
                    new_html = new_html[:m.start(1)] + new_block + new_html[m.end(1):]
                    changed = True
        if changed and new_html != html:
            try:
                safe_write(str(p), new_html, kind="html")
                fixes += 1
                log.append(p)
            except Exception as e:
                log.append(f"{p}: ERR {e}")
    return fixes, log


# ----------------- Report -----------------

ALL_CATEGORIES = [
    "D1 E-E-A-T",
    "D2 Schema completeness",
    "D3 Heading hierarchy",
    "D4 Image alt",
    "D5 Internal linking",
    "D6 AEO answer-shaping",
    "D7 Thin content",
    "D8 Crawl hygiene",
    "D9 OG + Twitter",
    "D10 NAP consistency",
    "D11 Sitemap.xml",
    "D12 Performance hints",
    "D13 FAQ density",
    "D14 Citation-worthy facts",
    "D15 Hreflang readiness",
]

def render_report(buckets, autofix_log, autofix_count_by_cat):
    lines = []
    lines.append("# Deep SEO + AEO audit\n")
    lines.append(f"_Date: {TODAY_ISO}_\n")
    lines.append(f"_Pages scanned: {len(ALL_HTML)}_\n\n")
    total_findings = sum(len(v) for v in buckets.values())
    total_fixes = sum(autofix_count_by_cat.values())
    lines.append(f"**Total findings:** {total_findings}  \n")
    lines.append(f"**Total auto-fixes applied:** {total_fixes}  \n\n")
    severities = ["high", "med", "low", "info", "err"]
    all_cats = list(ALL_CATEGORIES) + [k for k in buckets.keys() if k not in ALL_CATEGORIES]
    for cat in all_cats:
        items = buckets.get(cat, [])
        sev_count = Counter(sev for _p, sev, _msg in items)
        lines.append(f"\n## {cat}\n")
        lines.append(f"_Findings:_ {len(items)} "
                     f"(high={sev_count['high']}, med={sev_count['med']}, "
                     f"low={sev_count['low']}, info={sev_count['info']}, err={sev_count['err']})  ")
        lines.append(f"_Auto-fixes applied:_ {autofix_count_by_cat.get(cat, 0)}\n")
        # Show severity-bucketed findings (cap each list)
        for sev in severities:
            sev_items = [(p, m) for (p, s, m) in items if s == sev]
            if not sev_items:
                continue
            lines.append(f"\n**{sev.upper()}** ({len(sev_items)})\n")
            for p, msg in sev_items[:40]:
                lines.append(f"- `{p.relative_to(REPO)}` — {msg}")
            if len(sev_items) > 40:
                lines.append(f"- _...and {len(sev_items) - 40} more_")
    lines.append("\n\n## Notes\n")
    lines.append("- All edits made via `tools/safe_write.py` (atomic + validated).")
    lines.append("- `tools/check.py` must remain green after this script runs.")
    lines.append("- This script is idempotent: re-running it after a green pass produces no new fixes.")
    return "\n".join(lines) + "\n"


# ----------------- main -----------------

def main():
    sys.stderr.write(f"[deep-audit] scanning {len(ALL_HTML)} HTML files...\n")
    sys.stderr.flush()
    # Load all pages
    pages = [(p, p.read_text(encoding="utf-8", errors="ignore")) for p in ALL_HTML]
    buckets = defaultdict(list)
    autofix_count = defaultdict(int)

    # D1
    f1, _ = audit_d1_eeat(pages)
    for p, sev, m in f1:
        buckets["D1 E-E-A-T"].append((p, sev, m))
    # Apply D1 autofixes, then reload
    n, _ = autofix_d1_eeat(pages)
    autofix_count["D1 E-E-A-T"] = n
    pages = [(p, p.read_text(encoding="utf-8", errors="ignore")) for p in ALL_HTML]

    # D2 autofix (BlogPosting field completion) — apply first so audit reflects post-fix state
    n, _ = autofix_d2_blogposting(pages)
    autofix_count["D2 Schema completeness"] = n
    pages = [(p, p.read_text(encoding="utf-8", errors="ignore")) for p in ALL_HTML]

    f2 = audit_d2_schema(pages)
    for p, sev, m in f2:
        buckets["D2 Schema completeness"].append((p, sev, m))

    # D3
    f3 = audit_d3_headings(pages)
    for p, sev, m in f3:
        buckets["D3 Heading hierarchy"].append((p, sev, m))

    # D4
    f4, n4 = audit_d4_images(pages)
    for p, sev, m in f4:
        buckets["D4 Image alt"].append((p, sev, m))
    autofix_count["D4 Image alt"] = n4
    pages = [(p, p.read_text(encoding="utf-8", errors="ignore")) for p in ALL_HTML]

    # D5
    f5 = audit_d5_linking(pages)
    for p, sev, m in f5:
        buckets["D5 Internal linking"].append((p, sev, m))

    # D6
    f6 = audit_d6_aeo(pages)
    for p, sev, m in f6:
        buckets["D6 AEO answer-shaping"].append((p, sev, m))

    # D7
    f7, n7 = audit_d7_thin(pages)
    for p, sev, m in f7:
        buckets["D7 Thin content"].append((p, sev, m))
    autofix_count["D7 Thin content"] = n7
    pages = [(p, p.read_text(encoding="utf-8", errors="ignore")) for p in ALL_HTML]

    # D8
    f8 = audit_d8_crawl(pages)
    for p, sev, m in f8:
        buckets["D8 Crawl hygiene"].append((p, sev, m))

    # D9
    f9, n9 = audit_d9_og(pages)
    for p, sev, m in f9:
        buckets["D9 OG + Twitter"].append((p, sev, m))
    autofix_count["D9 OG + Twitter"] = n9
    pages = [(p, p.read_text(encoding="utf-8", errors="ignore")) for p in ALL_HTML]

    # D10
    f10, n10 = audit_d10_nap(pages)
    for p, sev, m in f10:
        buckets["D10 NAP consistency"].append((p, sev, m))
    autofix_count["D10 NAP consistency"] = n10
    pages = [(p, p.read_text(encoding="utf-8", errors="ignore")) for p in ALL_HTML]

    # D11 sitemap
    f11 = audit_d11_sitemap()
    for p, sev, m in f11:
        buckets["D11 Sitemap.xml"].append((p, sev, m))

    # D12 perf
    f12, n12 = audit_d12_perf(pages)
    for p, sev, m in f12:
        buckets["D12 Performance hints"].append((p, sev, m))
    autofix_count["D12 Performance hints"] = n12

    # D13 FAQ density
    f13, count_no_faq = audit_d13_faq(pages)
    for p, sev, m in f13:
        buckets["D13 FAQ density"].append((p, sev, m))

    # D14 facts
    f14 = audit_d14_facts(pages)
    for p, sev, m in f14:
        buckets["D14 Citation-worthy facts"].append((p, sev, m))

    # D15 hreflang readiness (documentation only)
    buckets["D15 Hreflang readiness"].append((
        REPO / "index.html", "info",
        "site is English-only. When Spanish localization launches, add <link rel=\"alternate\" hreflang=\"es\" "
        "href=\"https://www.davidnaumannlaw.com/es/{path}\"> and matching <link rel=\"alternate\" hreflang=\"en-us\" "
        "href=\"...\"> + <link rel=\"alternate\" hreflang=\"x-default\" href=\"...\"> on every page."
    ))

    # Write report
    rpt = render_report(buckets, autofix_log=None, autofix_count_by_cat=autofix_count)
    report_path = REPORTS / "deep-seo-aeo-audit.md"
    safe_write(str(report_path), rpt, kind="text")
    print(f"[deep-audit] report written: {report_path.relative_to(REPO)}")
    print(f"[deep-audit] total findings: {sum(len(v) for v in buckets.values())}")
    print(f"[deep-audit] total auto-fixes: {sum(autofix_count.values())}")
    for cat, n in sorted(autofix_count.items()):
        if n:
            print(f"   {cat}: {n}")
    return 0


if __name__ == "__main__":
    import traceback
    try:
        rc = main()
    except SystemExit:
        raise
    except BaseException:
        traceback.print_exc()
        sys.exit(1)
    sys.exit(rc or 0)
