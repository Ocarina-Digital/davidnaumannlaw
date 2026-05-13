#!/usr/bin/env python3
"""Normalize the hero structure for every blog article to the canonical pattern.

See module-internal comments for the canonical layout and behavior summary.
"""
from __future__ import annotations
import json
import math
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools.safe_write import safe_write

REPO = Path(__file__).resolve().parent.parent
BLOG = REPO / "blog"

ROLE_LINE = ("Founder &middot; Former St. Louis County Prosecutor "
             "&middot; Former Municipal Judge &middot; 49 years of practice "
             "&middot; Missouri Bars")

CANONICAL_BYLINE = (
    '<div class="article-byline">\n'
    '      <div class="av">D</div>\n'
    '      <div class="meta">\n'
    '        <span class="name">David L. Naumann</span>\n'
    '        <span class="role">' + ROLE_LINE + '</span>\n'
    '      </div>\n'
    '    </div>'
)

CANONICAL_TAGS = {
    "DWI Defense", "Personal Injury", "Criminal Defense", "Estate Planning",
    "Missouri Law", "Local History", "Workers' Compensation", "Traffic",
    "Expungement",
}

FILENAME_TAG_OVERRIDES = {
    "15-days-missouri-dwi-license.html":               "DWI Defense",
    "cdl-dwi-consequences-missouri.html":              "DWI Defense",
    "charged-with-dui-dwi-missouri.html":              "DWI Defense",
    "duid-in-missouri.html":                           "DWI Defense",
    "dwi-defense-strategies-missouri.html":            "DWI Defense",
    "dwi-felony-vs-misdemeanor-missouri.html":         "DWI Defense",
    "dwi-second-offense-missouri-penalties.html":      "DWI Defense",
    "refusing-breath-test-missouri.html":              "DWI Defense",
    "driving-suspended-license-defenses-missouri.html":"DWI Defense",
    "animal-abuse-charges-missouri.html":              "Criminal Defense",
    "court-appearance-tips-missouri.html":             "Criminal Defense",
    "criminal-appeals-myths-missouri.html":            "Criminal Defense",
    "criminal-record-impact-life-missouri.html":       "Criminal Defense",
    "domestic-violence-charges-missouri.html":         "Criminal Defense",
    "drug-possession-defenses-missouri.html":          "Criminal Defense",
    "hit-and-run-defense-missouri.html":               "Criminal Defense",
    "medical-marijuana-and-gun-rights.html":           "Criminal Defense",
    "missouri-castle-doctrine-self-defense.html":      "Criminal Defense",
    "prostitution-charges-missouri.html":              "Criminal Defense",
    "understanding-mistrials-criminal-court-missouri.html":"Criminal Defense",
    "clearing-criminal-record-missouri-expungement.html":"Expungement",
    "missouri-expungement-eligibility-2024.html":      "Expungement",
    "missouri-power-of-attorney-types.html":           "Estate Planning",
    "power-of-attorney-missouri.html":                 "Estate Planning",
    "will-vs-trust-missouri.html":                     "Estate Planning",
    "missouri-workers-compensation-rights.html":       "Workers' Compensation",
    "recover-without-destroying-workers-comp-case.html":"Workers' Compensation",
    "running-red-light-guilty-plea-missouri.html":     "Traffic",
    "speeding-jail-time-missouri.html":                "Traffic",
    "missouri-small-claims-court-guide.html":          "Missouri Law",
    "missouri-statute-of-limitations-guide.html":      "Missouri Law",
    "florissant-historic-landmarks-buildings.html":    "Local History",
    "florissant-twentieth-century-growth.html":        "Local History",
    "history-of-florissant-missouri-founding.html":    "Local History",
    "comparative-fault-missouri-injury-cases.html":    "Personal Injury",
    "dog-bite-claim-missouri.html":                    "Personal Injury",
    "dog-bite-strict-liability-missouri.html":         "Personal Injury",
    "first-insurance-offer-car-accident.html":         "Personal Injury",
    "medical-bills-after-car-accident-missouri.html":  "Personal Injury",
    "missouri-car-accident-settlement-value.html":     "Personal Injury",
    "motorcycle-accident-claims-missouri.html":        "Personal Injury",
    "personal-injury-auto-accidents-missouri.html":    "Personal Injury",
    "six-types-personal-injury-cases-missouri.html":   "Personal Injury",
    "slip-and-fall-claim-missouri.html":               "Personal Injury",
    "uninsured-motorist-coverage-missouri.html":       "Personal Injury",
    "whiplash-soft-tissue-claim-missouri.html":        "Personal Injury",
    "wrongful-death-damages-missouri.html":            "Personal Injury",
}

SCRIPT_LD = re.compile(
    r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.IGNORECASE | re.DOTALL,
)


def _iter_jsonld_objects(html):
    for m in SCRIPT_LD.finditer(html):
        body = m.group(1).strip()
        if not body:
            continue
        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            continue
        graph = data.get("@graph") if isinstance(data, dict) else None
        if isinstance(graph, list):
            for node in graph:
                if isinstance(node, dict):
                    yield node
        elif isinstance(data, dict):
            yield data


def _find_blogposting(html):
    for node in _iter_jsonld_objects(html):
        t = node.get("@type")
        types = t if isinstance(t, list) else [t]
        if ("BlogPosting" in types or "Article" in types
                or "NewsArticle" in types):
            return node
    return None


def _human_date(raw):
    if not raw:
        return "[TO FILL DATE]"
    iso = raw.strip().replace("Z", "")
    try:
        d = datetime.fromisoformat(iso)
    except Exception:
        try:
            d = datetime.strptime(raw[:10], "%Y-%m-%d")
        except Exception:
            return "[TO FILL DATE]"
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def _category_for(filename, prior_tag, node):
    if filename in FILENAME_TAG_OVERRIDES:
        return FILENAME_TAG_OVERRIDES[filename]
    if prior_tag and prior_tag in CANONICAL_TAGS:
        return prior_tag
    if node:
        sec = node.get("articleSection")
        if isinstance(sec, list) and sec:
            sec = sec[0]
        if isinstance(sec, str) and sec.strip() in CANONICAL_TAGS:
            return sec.strip()
    return "[TO FILL TAG]"


def _wordcount_from_body(html):
    m = re.search(r'<article\s+class="article-body"[^>]*>(.*?)</article>',
                  html, re.DOTALL | re.IGNORECASE)
    if not m:
        return None
    text = re.sub(r"<[^>]+>", " ", m.group(1))
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return None
    return len(text.split())


def _readtime_from_wc(wc):
    if wc is None:
        return None
    mins = max(3, min(20, math.ceil(wc / 200)))
    return f"{mins} min read"


def _readtime_for(node, html):
    if node:
        wc = node.get("wordCount")
        try:
            wc = int(wc) if wc is not None else None
        except (TypeError, ValueError):
            wc = None
        rt = _readtime_from_wc(wc)
        if rt:
            return rt
    rt = _readtime_from_wc(_wordcount_from_body(html))
    return rt or "[TO FILL READ TIME]"


HERO_RE = re.compile(
    r'(<section class="article-hero">\s*<div class="container">\s*)'
    r'(.*?)'
    r'(\s*</div>\s*</section>)',
    re.DOTALL,
)

CRUMBS_RE = re.compile(r'\s*<div class="crumbs">.*?</div>\s*', re.DOTALL)
META_RE   = re.compile(r'<div class="article-meta">.*?</div>', re.DOTALL)
PRIOR_TAG_RE = re.compile(
    r'<span class="(?:tag|t-brass)">\s*([^<]+?)\s*</span>')
META_LIGHT_RE = re.compile(
    r'<span class="meta-light">\s*([^<]+?)\s*</span>')


def _existing_meta_values(body):
    mm = META_RE.search(body)
    if not mm:
        return None, []
    block = mm.group(0)
    tm = PRIOR_TAG_RE.search(block)
    tag = tm.group(1).strip() if tm else None
    metalights = [m.group(1).strip()
                  for m in META_LIGHT_RE.finditer(block)]
    return tag, metalights


def _looks_like_readtime(s):
    return bool(re.search(r"\d+\s*min(ute)?\s*read", s, re.IGNORECASE))


def _looks_like_date(s):
    return bool(re.search(r"[A-Za-z]+\s+\d{1,2},?\s+\d{4}", s))


def _replace_byline(block):
    start_idx = block.find('<div class="article-byline">')
    if start_idx < 0:
        return block
    open_tag = re.compile(r'<div\b[^>]*>')
    close_tag = re.compile(r'</div>')
    pos = start_idx
    depth = 0
    end_idx = -1
    n = len(block)
    while pos < n:
        om = open_tag.search(block, pos)
        cm = close_tag.search(block, pos)
        if not cm:
            return block
        if om and om.start() < cm.start():
            depth += 1
            pos = om.end()
        else:
            depth -= 1
            pos = cm.end()
            if depth == 0:
                end_idx = pos
                break
    if end_idx < 0:
        return block
    return block[:start_idx] + CANONICAL_BYLINE + block[end_idx:]


def _build_meta_block(tag, date, readtime):
    return (
        '<div class="article-meta">\n'
        '      <span class="tag">' + tag + '</span>\n'
        '      <span class="sep"></span>\n'
        '      <span class="meta-light">' + date + '</span>\n'
        '      <span class="sep"></span>\n'
        '      <span class="meta-light">' + readtime + '</span>\n'
        '    </div>'
    )


def normalize_article(path):
    html = path.read_text(encoding="utf-8")
    node = _find_blogposting(html)

    m = HERO_RE.search(html)
    if not m:
        return False, {"file": path.name, "error": "no article-hero section"}

    pre, body, post = m.group(1), m.group(2), m.group(3)
    original_body = body

    prior_tag, prior_meta_lights = _existing_meta_values(body)
    tag = _category_for(path.name, prior_tag, node)

    prior_date = next((v for v in prior_meta_lights if _looks_like_date(v)),
                      None)
    date = prior_date or _human_date(
        node.get("datePublished") if node else None)

    prior_rt = next((v for v in prior_meta_lights
                     if _looks_like_readtime(v)), None)
    readtime = prior_rt or _readtime_for(node, html)

    info = {
        "file": path.name,
        "tag": tag,
        "date": date,
        "readtime": readtime,
        "had_crumbs": False,
        "had_meta": False,
        "had_leaddark": False,
        "had_byline": False,
        "changed": False,
    }

    if '<div class="crumbs">' in body:
        info["had_crumbs"] = True
        body = CRUMBS_RE.sub("\n    ", body, count=1)

    new_meta = _build_meta_block(tag, date, readtime)
    if META_RE.search(body):
        info["had_meta"] = True
        body = META_RE.sub(new_meta, body, count=1)
    else:
        h1_idx = body.find("<h1")
        if h1_idx >= 0:
            body = body[:h1_idx] + new_meta + "\n    " + body[h1_idx:]
        else:
            body = new_meta + "\n    " + body

    if 'class="lead-dark"' in body:
        info["had_leaddark"] = True
        body = body.replace('class="lead-dark"', 'class="lede"')

    if '<div class="article-byline">' in body:
        info["had_byline"] = True
        body = _replace_byline(body)

    if body == original_body:
        return False, info

    new_html = html[:m.start()] + pre + body + post + html[m.end():]
    if new_html == html:
        return False, info

    if not re.search(r"</html\s*>\s*$", new_html, re.IGNORECASE):
        info["error"] = "post-edit tail truncated"
        return False, info

    safe_write(path, new_html, kind="html")
    info["changed"] = True
    return True, info


def main():
    files = sorted(BLOG.glob("*.html"))
    if not files:
        print("No blog articles found.")
        return 1
    by_tag = {}
    touched = []
    skipped = []
    placeholders = []
    for f in files:
        changed, info = normalize_article(f)
        if "error" in info:
            print(f"  ERROR {info['file']}: {info['error']}")
            continue
        if any(str(info[k]).startswith("[TO FILL")
               for k in ("tag", "date", "readtime")):
            placeholders.append(info)
        if changed:
            touched.append(info)
            by_tag.setdefault(info["tag"], 0)
            by_tag[info["tag"]] += 1
        else:
            skipped.append(info["file"])
    print(f"Touched: {len(touched)} / {len(files)} articles")
    print(f"Skipped (already canonical): {len(skipped)}")
    print("\nBy category:")
    for tag, n in sorted(by_tag.items()):
        print(f"  {tag:25s} {n}")
    if placeholders:
        print("\nPLACEHOLDERS left in these files (need manual fill):")
        for info in placeholders:
            bad = [k for k in ("tag", "date", "readtime")
                   if str(info[k]).startswith("[TO FILL")]
            print(f"  {info['file']}: {bad}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
