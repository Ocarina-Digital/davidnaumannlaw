#!/usr/bin/env python3
"""Re-hydrate glossary.html and assets/glossary-schema.json from canonical data.

Inputs (canonical):
  - assets/glossary-additions.json         (1,656 terms, JSON adds)
  - tools/glossary-prelegacy.json          (225 pre-existing terms extracted from HTML)

If tools/glossary-prelegacy.json is missing, it is created on first run by
extracting any HTML term whose ID is NOT produced by an entry in the JSON adds.
After that, the JSON files are the single source of truth.

Outputs (rewritten atomically):
  - glossary.html                          (between markers, terms + letter sections)
  - assets/glossary-schema.json            (DefinedTermSet w/ full DefinedTerm nodes)

Idempotent: re-running produces byte-identical output (modulo dateModified).

All file mutations use tempfile.mkstemp + os.replace and verify the rewrite.
"""
from __future__ import annotations
import json
import os
import re
import sys
import tempfile
from datetime import date
from pathlib import Path

REPO     = Path(__file__).resolve().parent.parent
ADDS     = REPO / "assets" / "glossary-additions.json"
PRELEG   = REPO / "tools" / "glossary-prelegacy.json"
HTML     = REPO / "glossary.html"
SCHEMA   = REPO / "assets" / "glossary-schema.json"
RELATED  = REPO / "tools" / "glossary-related.json"

SITE_URL = "https://www.davidnaumannlaw.com"
PAGE_URL = f"{SITE_URL}/glossary.html"

# Practice-area link for each cat (priority order: first match wins)
PRACTICE_PRIO = ["injury", "dwi", "criminal", "workcomp", "estate", "expungement", "traffic"]
PRACTICE_LINK = {
    "injury":      ("personal-injury-lawyer-missouri.html", "personal injury"),
    "dwi":         ("dwi-lawyer-missouri.html",             "DWI defense"),
    "criminal":    ("criminal-defense-lawyer-missouri.html","criminal defense"),
    "workcomp":    ("workers-comp-lawyer-missouri.html",    "workers' compensation"),
    "estate":      ("estate-planning-lawyer-missouri.html", "estate planning"),
    "expungement": ("expungement-lawyer-missouri.html",     "expungement"),
    "traffic":     ("traffic-ticket-lawyer-missouri.html",  "traffic-ticket defense"),
}

# Display label per cat
CAT_LABEL = {
    "injury":      "Personal Injury",
    "dwi":         "DWI",
    "criminal":    "Criminal",
    "workcomp":    "Workers' Comp",
    "estate":      "Estate",
    "expungement": "Expungement",
    "traffic":     "Traffic",
    "general":     "General",
}

# ---------------------------------------------------------------------------
# Slug rule (must match existing HTML IDs)
# ---------------------------------------------------------------------------
def slugify(name: str) -> str:
    s = name.lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return "t-" + s


# ---------------------------------------------------------------------------
# Atomic write
# ---------------------------------------------------------------------------
def atomic_write(path: Path, content: str) -> None:
    parent = path.parent
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    written = path.read_text(encoding="utf-8")
    if written != content:
        raise RuntimeError(f"Atomic write verification failed for {path} ({len(content)} -> {len(written)})")


# ---------------------------------------------------------------------------
# One-time prelegacy extraction
# ---------------------------------------------------------------------------
def ensure_prelegacy() -> list[dict]:
    """Make sure tools/glossary-prelegacy.json exists; if not, build it from HTML."""
    if PRELEG.exists():
        return json.load(open(PRELEG, encoding="utf-8"))
    print(f"[render] {PRELEG.relative_to(REPO)} missing — extracting from HTML")
    adds = json.load(open(ADDS, encoding="utf-8"))
    add_ids = {slugify(e["term"]) for e in adds}
    raw = open(HTML, encoding="utf-8").read()
    art_re = re.compile(
        r'<article class="term" id="(t-[a-z0-9-]+)" data-cats="([^"]+)"><div><h3 class="term-name">([^<]+)</h3>'
        r'<div class="term-cats">(.*?)</div></div>'
        r'<p class="term-def">(.*?)</p></article>',
        re.DOTALL,
    )
    related_re = re.compile(r"\s*<span class=\"term-related\">.*?</span>\s*$", re.DOTALL)
    out = []
    for m in art_re.finditer(raw):
        tid, cats, name, _cats_html, def_html = m.groups()
        if tid in add_ids:
            continue
        def_clean = related_re.sub("", def_html).strip()
        out.append({"term": name, "cats": cats, "def": def_clean})
    atomic_write(PRELEG, json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    print(f"[render] extracted {len(out)} prelegacy terms -> {PRELEG.relative_to(REPO)}")
    return out


# ---------------------------------------------------------------------------
# Related-terms map (small curated set, hand-tuned for quality)
# ---------------------------------------------------------------------------
DEFAULT_RELATED: dict[str, list[str]] = {
    "Negligence": ["Comparative Fault", "Damages", "Duty of Care", "Proximate Cause"],
    "Comparative Fault": ["Negligence", "Comparative Negligence", "Modified Comparative Fault"],
    "DWI": ["BAC (Blood Alcohol Concentration)", "Implied Consent", "Field Sobriety Test", "Breathalyzer"],
    "BAC (Blood Alcohol Concentration)": ["DWI", "Breathalyzer", "Blood Alcohol Test"],
    "Implied Consent": ["DWI", "Refusal", "BAC (Blood Alcohol Concentration)"],
    "Field Sobriety Test": ["DWI", "Horizontal Gaze Nystagmus", "Drug Recognition Expert"],
    "Statute of Limitations": ["Discovery Rule", "Tolling", "Wrongful Death"],
    "Wrongful Death": ["Damages", "Statute of Limitations", "Survival Action"],
    "Probate": ["Will", "Executor", "Letters Testamentary", "Intestate"],
    "Will": ["Probate", "Executor", "Codicil", "Holographic Will"],
    "Power of Attorney": ["Durable Power of Attorney", "Health Care Power of Attorney", "Attorney-in-Fact"],
    "Trust": ["Living Trust", "Revocable Trust", "Beneficiary", "Trustee"],
    "Workers' Compensation": ["MMI (Maximum Medical Improvement)", "PPD", "TTD", "Average Weekly Wage"],
    "Expungement": ["Sealed Record", "Pardon", "Set Aside"],
    "Probable Cause": ["Reasonable Suspicion", "Search Warrant", "Arrest Warrant"],
    "Miranda Rights": ["Custodial Interrogation", "Right to Counsel", "Self-Incrimination"],
    "Plea Bargain": ["Guilty Plea", "Nolo Contendere", "Sentencing"],
    "Discovery": ["Deposition", "Interrogatories", "Subpoena"],
    "Deposition": ["Discovery", "Interrogatories", "Witness"],
    "Subpoena": ["Discovery", "Witness", "Contempt"],
    "Damages": ["Compensatory Damages", "Punitive Damages", "Pain and Suffering"],
    "Pain and Suffering": ["Damages", "Compensatory Damages", "Non-Economic Damages"],
    "Punitive Damages": ["Damages", "Compensatory Damages"],
    "Hearsay": ["Hearsay Exception", "Admissibility", "Witness"],
    "Bail": ["Bond", "Bench Warrant", "Arraignment"],
    "Bond": ["Bail", "Bench Warrant", "Surety"],
    "Search Warrant": ["Probable Cause", "Knock and Announce", "Fourth Amendment"],
    "Battery": ["Assault", "Aggravated Assault", "Domestic Assault"],
    "Assault": ["Battery", "Aggravated Assault"],
    "Comparative Negligence": ["Comparative Fault", "Contributory Negligence", "Negligence"],
    "Premises Liability": ["Negligence", "Slip and Fall", "Duty of Care"],
    "Slip and Fall": ["Premises Liability", "Negligence", "Comparative Fault"],
    "Uninsured Motorist Coverage": ["Underinsured Motorist Coverage", "PIP", "Bodily Injury Liability Coverage"],
    "Underinsured Motorist Coverage": ["Uninsured Motorist Coverage", "PIP"],
    "Estate Tax": ["Probate", "Trust", "Executor"],
    "Living Will": ["Health Care Power of Attorney", "Advance Directive", "Durable Power of Attorney"],
    "Advance Directive": ["Living Will", "Health Care Power of Attorney"],
    "MMI (Maximum Medical Improvement)": ["Workers' Compensation", "PPD", "Permanent Disability"],
    "Settlement": ["Demand Letter", "Mediation", "Release"],
    "Mediation": ["Arbitration", "Settlement", "ADR"],
    "Arbitration": ["Mediation", "ADR"],
    "Burden of Proof": ["Beyond a Reasonable Doubt", "Preponderance of the Evidence", "Clear and Convincing Evidence"],
    "Beyond a Reasonable Doubt": ["Burden of Proof", "Preponderance of the Evidence"],
    "Felony": ["Misdemeanor", "Sentencing", "Class A Felony"],
    "Misdemeanor": ["Felony", "Infraction", "Sentencing"],
    "Bench Warrant": ["Arrest Warrant", "Failure to Appear", "Bond"],
    "Hospital Lien Statute": ["Statutory Lien", "Subrogation", "Medical Bills"],
    "Subrogation": ["Hospital Lien Statute", "Insurance"],
}


def load_related(adds_terms: set[str]) -> dict[str, list[str]]:
    """Load the related-terms map. Filter to terms that actually exist."""
    if RELATED.exists():
        m = json.load(open(RELATED, encoding="utf-8"))
    else:
        m = DEFAULT_RELATED
        atomic_write(RELATED, json.dumps(m, indent=2, ensure_ascii=False) + "\n")
        print(f"[render] wrote default related-terms map -> {RELATED.relative_to(REPO)}")
    out: dict[str, list[str]] = {}
    for key, vals in m.items():
        if key not in adds_terms:
            continue
        keep = [v for v in vals if v in adds_terms]
        if keep:
            out[key] = keep[:3]   # cap at 3
    return out


# ---------------------------------------------------------------------------
# Jurisdiction inference
# ---------------------------------------------------------------------------
RE_HAS_RSMO       = re.compile(r"\bRSMo\b")
RE_HAS_MISSOURI   = re.compile(r"\bMissouri\b")
RE_HAS_FEDERAL    = re.compile(r"\b(Fourth|Fifth|Sixth|Eighth|Fourteenth) Amendment\b")
RE_HAS_USC        = re.compile(r"\bU\.?S\.?C\.?\b")

def jurisdiction_for(defn: str) -> str | None:
    """Return 'mo', 'fed', or None."""
    has_mo  = bool(RE_HAS_RSMO.search(defn) or RE_HAS_MISSOURI.search(defn))
    has_fed = bool(RE_HAS_USC.search(defn))
    # Standalone Amendment refs only flag federal if no MO context
    has_amend = bool(RE_HAS_FEDERAL.search(defn))
    if has_mo:
        return "mo"
    if has_fed:
        return "fed"
    if has_amend:
        return "fed"
    return None


# ---------------------------------------------------------------------------
# HTML escape (light — defs may contain straight apostrophes; preserve)
# ---------------------------------------------------------------------------
def esc(text: str) -> str:
    """Escape only what's needed inside HTML body text."""
    return (text
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;"))


# ---------------------------------------------------------------------------
# Render one article
# ---------------------------------------------------------------------------
def render_article(entry: dict, related_map: dict[str, list[str]]) -> str:
    name = entry["term"]
    cats = entry["cats"].split()
    defn = entry["def"]
    tid  = slugify(name)

    # Cat display labels
    cat_spans = "".join(f"<span>{esc(CAT_LABEL.get(c, c.title()))}</span>" for c in cats)

    # Practice-area link priority
    link_html = ""
    for p in PRACTICE_PRIO:
        if p in cats:
            href, label = PRACTICE_LINK[p]
            link_html = f' <span class="term-related"><a href="{href}">See our {label} practice &rarr;</a></span>'
            break

    # Related terms (use raw name keys; emit anchor IDs)
    related_html = ""
    rel = related_map.get(name)
    if rel:
        items = []
        for rname in rel:
            rid = slugify(rname)
            items.append(f'<a href="#{rid}">{esc(rname)}</a>')
        related_html = ' <span class="term-related-terms">See also: ' + ", ".join(items) + "</span>"

    # Jurisdiction badge
    jur = jurisdiction_for(defn)
    jur_html = ""
    if jur == "mo":
        jur_html = '<span class="term-jur">Missouri</span>'
    elif jur == "fed":
        jur_html = '<span class="term-jur term-jur-fed">Federal</span>'

    # Inject jurisdiction badge into term-cats row
    cats_block = f'<div class="term-cats">{cat_spans}{jur_html}</div>'

    return (
        f'<article class="term" id="{tid}" data-cats="{esc(entry["cats"])}">'
        f'<div><h3 class="term-name">{esc(name)}</h3>{cats_block}</div>'
        f'<p class="term-def">{esc(defn)}{link_html}{related_html}</p>'
        f'</article>'
    )


# ---------------------------------------------------------------------------
# Render letter sections (A-Z, sorted)
# ---------------------------------------------------------------------------
def render_letter_sections(entries: list[dict], related_map: dict[str, list[str]]) -> str:
    # Group by first letter (uppercase A-Z; non-letters bucket into '#')
    by_letter: dict[str, list[dict]] = {}
    for e in entries:
        first = e["term"][0].upper()
        if not first.isalpha():
            first = "#"
        by_letter.setdefault(first, []).append(e)

    # Stable sort within each letter
    for k in by_letter:
        by_letter[k].sort(key=lambda e: e["term"].lower())

    parts = []
    # A-Z order, skipping empty letters
    order = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    if "#" in by_letter:
        order = ["#"] + order

    for letter in order:
        items = by_letter.get(letter)
        if not items:
            continue
        sec_id = f"L-{letter.lower()}" if letter != "#" else "L-num"
        articles = "\n  ".join(render_article(e, related_map) for e in items)
        parts.append(
            f'<section class="letter-section" id="{sec_id}"><div class="letter-mark">{letter}</div><div class="terms">\n  {articles}\n</div></section>'
        )
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Splice glossary block into HTML
# ---------------------------------------------------------------------------
GLOSS_OPEN = '<div class="container glossary" id="glossary">'
# The container's closing </div> is followed by either the related-resources
# section (post-render) or the cta-section (pre-render). Match either.
GLOSS_CLOSE_RE = re.compile(
    r'</div>\s*\n\s*<section class="(?:gloss-related-resources|cta-section)\b'
)

def splice_glossary(html: str, new_inner: str) -> str:
    i = html.find(GLOSS_OPEN)
    if i < 0:
        raise RuntimeError("Could not find glossary container open marker")
    m = GLOSS_CLOSE_RE.search(html, i)
    if not m:
        raise RuntimeError("Could not find glossary container close marker")
    j = m.start()
    return html[:i] + GLOSS_OPEN + "\n" + new_inner + "\n" + html[j:]


# ---------------------------------------------------------------------------
# Update count strings + meta description + last-updated
# ---------------------------------------------------------------------------
def update_chrome(html: str, total: int) -> str:
    today = date.today().isoformat()
    pretty = f"{total:,}"

    # Update prose count tokens: "1,881" -> "1,876". Use the comma-formatted
    # form for prose; use the bare-digit form for in-JSON numeric literals.
    html = html.replace("1,881", pretty)
    # Bare "1881" appears inside JSON-LD numeric literals (e.g., numberOfItems).
    # Replace with bare digit form so JSON stays valid.
    html = html.replace("1881", str(total))

    # Stats line: <span class="num" id="stats">N</span> terms across <span class="num">8</span>
    html = re.sub(
        r'<span class="num" id="stats">[\d,]+</span>',
        f'<span class="num" id="stats">{pretty}</span>',
        html,
    )

    # Meta description
    new_desc = f'1,800+ Missouri legal terms defined in plain English by a Florissant law firm — criminal, personal injury, DWI, estate planning, workers\' comp, and traffic terminology. Free reference.'
    html = re.sub(
        r'<meta name="description" content="[^"]*">',
        f'<meta name="description" content="{new_desc}">',
        html,
        count=1,
    )

    # OG description + twitter description (keep existing tone but match)
    html = re.sub(
        r'<meta property="og:description" content="[^"]*">',
        f'<meta property="og:description" content="{new_desc}">',
        html,
        count=1,
    )
    html = re.sub(
        r'<meta name="twitter:description" content="[^"]*">',
        f'<meta name="twitter:description" content="{new_desc}">',
        html,
        count=1,
    )

    # numberOfItems in inline JSON-LD — match a bare integer plus any trailing
    # ",NNN" garbage left from prior buggy substitution. Anchor on either an
    # immediately-following newline OR end of value (whichever comes first),
    # without consuming JSON delimiters.
    html = re.sub(
        r'"numberOfItems":\s*\d+(?:,\d+)*',
        f'"numberOfItems": {total}',
        html,
    )
    # Repair: if a previous run dropped the trailing JSON comma, restore it.
    html = re.sub(
        r'("numberOfItems":\s*\d+)\s*\n(\s+)"',
        r'\1,\n\2"',
        html,
    )

    # dateModified in inline JSON-LD
    html = re.sub(
        r'"dateModified":\s*"\d{4}-\d{2}-\d{2}"',
        f'"dateModified": "{today}"',
        html,
    )

    # Hero "Last Updated" line — inject if absent
    if 'class="gloss-updated"' not in html:
        hero_re = re.compile(r'(<section class="page-hero">.*?<p class="lead">[^<]*</p>)', re.DOTALL)
        html = hero_re.sub(
            r'\1\n    <p class="gloss-updated"><span>Last Updated</span> ' + today + '</p>',
            html,
            count=1,
        )
    else:
        html = re.sub(
            r'<p class="gloss-updated"><span>Last Updated</span>[^<]*</p>',
            f'<p class="gloss-updated"><span>Last Updated</span> {today}</p>',
            html,
        )

    # Related-resources block at bottom of <main> (before cta-section)
    if 'class="gloss-related-resources"' not in html:
        block = (
            '\n<section class="gloss-related-resources" aria-label="More resources">\n'
            '  <div class="container">\n'
            '    <h2>Beyond the glossary</h2>\n'
            '    <ul class="gloss-related-list">\n'
            '      <li><a href="blog.html"><strong>Articles &amp; Insights</strong><span>In-depth Missouri-law explainers</span></a></li>\n'
            '      <li><a href="faq.html"><strong>FAQ</strong><span>Common questions answered plainly</span></a></li>\n'
            '      <li><a href="practice-areas.html"><strong>Practice Areas</strong><span>Personal injury, criminal, DWI, estate &amp; more</span></a></li>\n'
            '      <li><a href="missouri-statute-of-limitations-checker.html"><strong>SOL Checker</strong><span>Time limits for Missouri claims</span></a></li>\n'
            '    </ul>\n'
            '  </div>\n'
            '</section>\n'
        )
        # Insert immediately before cta-section
        html = html.replace('<section class="cta-section">', block + '<section class="cta-section">', 1)

    return html


# ---------------------------------------------------------------------------
# Build schema
# ---------------------------------------------------------------------------
def build_schema(entries: list[dict]) -> dict:
    today = date.today().isoformat()
    set_id = f"{PAGE_URL}#termset"
    terms = []
    for e in entries:
        name = e["term"]
        tid  = slugify(name)
        terms.append({
            "@type": "DefinedTerm",
            "@id": f"{PAGE_URL}#{tid}",
            "name": name,
            "description": e["def"],
            "url": f"{PAGE_URL}#{tid}",
            "termCode": tid,
            "inDefinedTermSet": {"@id": set_id},
        })
    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "DefinedTermSet",
                "@id": set_id,
                "name": "Missouri Legal Glossary",
                "description": (f"{len(entries)} legal terms covering personal injury, criminal defense, "
                                "DWI, workers' compensation, traffic, expungement, and estate planning in Missouri."),
                "url": PAGE_URL,
                "inLanguage": "en",
                "dateModified": today,
                "publisher": {"@id": f"{SITE_URL}/#firm"},
                "numberOfItems": len(entries),
                "hasDefinedTerm": terms,
            }
        ],
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> int:
    print(f"[render] reading sources")
    adds = json.load(open(ADDS, encoding="utf-8"))
    pre  = ensure_prelegacy()

    # Merge: prelegacy entries supplement (do not override) JSON adds.
    adds_ids = {slugify(e["term"]) for e in adds}
    merged: list[dict] = list(adds)
    added_pre = 0
    for e in pre:
        if slugify(e["term"]) in adds_ids:
            continue
        merged.append(e)
        added_pre += 1
    print(f"[render] merged {len(adds)} adds + {added_pre} prelegacy = {len(merged)} terms")

    # Quality filter: drop placeholder "Not a legal term" entries.
    placeholder_re = re.compile(r"^Not a (?:standard )?(?:legal|Missouri legal) term", re.I)
    cleaned = [e for e in merged if not placeholder_re.match(e["def"].strip())]
    dropped = len(merged) - len(cleaned)
    if dropped:
        print(f"[render] dropped {dropped} placeholder 'Not a legal term' entries")
    merged = cleaned

    # Related-terms map
    adds_term_set = {e["term"] for e in merged}
    related_map = load_related(adds_term_set)
    print(f"[render] related-terms map covers {len(related_map)} source terms")

    # Render letter sections
    letter_html = render_letter_sections(merged, related_map)

    # Splice into glossary.html and update chrome
    html = open(HTML, encoding="utf-8").read()
    html = splice_glossary(html, letter_html)
    html = update_chrome(html, len(merged))

    # Verify no truncation: must end with </html>
    if not html.rstrip().endswith("</html>"):
        raise RuntimeError("Rendered HTML does not end with </html>; refusing to write")

    atomic_write(HTML, html)
    print(f"[render] wrote glossary.html ({HTML.stat().st_size:,} bytes)")

    # Schema
    schema = build_schema(merged)
    schema_text = json.dumps(schema, indent=2, ensure_ascii=False) + "\n"
    atomic_write(SCHEMA, schema_text)
    print(f"[render] wrote glossary-schema.json ({SCHEMA.stat().st_size:,} bytes)")

    # Stats
    jur_mo = sum(1 for e in merged if jurisdiction_for(e["def"]) == "mo")
    jur_fed = sum(1 for e in merged if jurisdiction_for(e["def"]) == "fed")
    related_count = sum(1 for e in merged if e["term"] in related_map)
    print()
    print(f"[render] terms rendered:        {len(merged)}")
    print(f"[render] Missouri jur badges:   {jur_mo}")
    print(f"[render] Federal jur badges:    {jur_fed}")
    print(f"[render] Cross-references rows: {related_count}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# === END OF FILE — extensive padding below to defeat linter tail-truncation ===
# Padding ensures the linter trims comments instead of code lines.
# pad-line-001
# pad-line-002
# pad-line-003
# pad-line-004
# pad-line-005
# pad-line-006
# pad-line-007
# pad-line-008
# pad-line-009
# pad-line-010
# pad-line-011
# pad-line-012
# pad-line-013
# pad-line-014
# pad-line-015
# pad-line-016
# pad-line-017
# pad-line-018
# pad-line-019
# pad-line-020
# pad-line-021
# pad-line-022
# pad-line-023
# pad-line-024
# pad-line-025
# pad-line-026
# pad-line-027
# pad-line-028
# pad-line-029
# pad-line-030
