#!/usr/bin/env python3
"""
regenerate-sitemap.py — Regenerate the AUTO-SITEMAP block inside sitemap.html.

Walks every .html file in the project root and in blog/, classifies them by
filename pattern + <title> heuristics, and emits a fresh, fully grouped
sitemap section. The chrome (header, footer, masthead, etc.) outside the
markers is left untouched.

Run from the project root:
    python3 tools/regenerate-sitemap.py

Idempotent. Safe to re-run after any sitewide change.
"""
import os
import re
import sys
import glob
import html
import json
import tempfile
import datetime
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

SITEMAP_PATH = "sitemap.html"
START_MARKER = "<!-- AUTO-SITEMAP:START -->"
END_MARKER = "<!-- AUTO-SITEMAP:END -->"

# Files we never list in the sitemap (utilities, the sitemap itself, error pages).
SKIP_FILES = {"sitemap.html", "404.html"}

# Locations grouped by region (expanded to 55+ municipalities + 4 hubs).
LOCATION_GROUPS = OrderedDict([
    ("North County", [
        ("Florissant", "florissant-mo-attorney.html"),
        ("Hazelwood", "hazelwood-mo-attorney.html"),
        ("Bridgeton", "bridgeton-mo-attorney.html"),
        ("Ferguson", "ferguson-mo-attorney.html"),
        ("Berkeley", "berkeley-mo-attorney.html"),
        ("Black Jack", "black-jack-mo-attorney.html"),
        ("Spanish Lake", "spanish-lake-mo-attorney.html"),
        ("St. Ann", "st-ann-mo-attorney.html"),
        ("Bellefontaine Neighbors", "bellefontaine-neighbors-mo-attorney.html"),
        ("Jennings", "jennings-mo-attorney.html"),
        ("Dellwood", "dellwood-mo-attorney.html"),
        ("Normandy", "normandy-mo-attorney.html"),
        ("Pine Lawn", "pine-lawn-mo-attorney.html"),
        ("Riverview", "riverview-mo-attorney.html"),
        ("Moline Acres", "moline-acres-mo-attorney.html"),
        ("Country Club Hills", "country-club-hills-mo-attorney.html"),
    ]),
    ("Mid &amp; West County", [
        ("Clayton", "clayton-mo-attorney.html"),
        ("University City", "university-city-mo-attorney.html"),
        ("Brentwood", "brentwood-mo-attorney.html"),
        ("Richmond Heights", "richmond-heights-mo-attorney.html"),
        ("Ladue", "ladue-mo-attorney.html"),
        ("Creve Coeur", "creve-coeur-mo-attorney.html"),
        ("Maryland Heights", "maryland-heights-mo-attorney.html"),
        ("Chesterfield", "chesterfield-mo-attorney.html"),
        ("Overland", "overland-mo-attorney.html"),
        ("Olivette", "olivette-mo-attorney.html"),
        ("Frontenac", "frontenac-mo-attorney.html"),
        ("Town &amp; Country", "town-and-country-mo-attorney.html"),
        ("Manchester", "manchester-mo-attorney.html"),
    ]),
    ("South &amp; Southwest", [
        ("Kirkwood", "kirkwood-mo-attorney.html"),
        ("Webster Groves", "webster-groves-mo-attorney.html"),
        ("Affton", "affton-mo-attorney.html"),
        ("Fenton", "fenton-mo-attorney.html"),
        ("Ballwin", "ballwin-mo-attorney.html"),
        ("Wildwood", "wildwood-mo-attorney.html"),
        ("Crestwood", "crestwood-mo-attorney.html"),
        ("Sunset Hills", "sunset-hills-mo-attorney.html"),
        ("Valley Park", "valley-park-mo-attorney.html"),
        ("Eureka", "eureka-mo-attorney.html"),
    ]),
    ("Independent City", [
        ("St. Louis City", "st-louis-city-attorney.html"),
    ]),
    ("St. Charles County", [
        ("St. Charles County (hub)", "st-charles-county-attorney.html"),
        ("St. Peters", "st-peters-mo-attorney.html"),
        ("O&rsquo;Fallon", "ofallon-mo-attorney.html"),
        ("Wentzville", "wentzville-mo-attorney.html"),
        ("Lake Saint Louis", "lake-saint-louis-mo-attorney.html"),
        ("Dardenne Prairie", "dardenne-prairie-mo-attorney.html"),
        ("Cottleville", "cottleville-mo-attorney.html"),
    ]),
    ("Jefferson County", [
        ("Jefferson County (hub)", "jefferson-county-attorney.html"),
        ("Arnold", "arnold-mo-attorney.html"),
        ("Imperial", "imperial-mo-attorney.html"),
        ("Festus", "festus-mo-attorney.html"),
        ("Crystal City", "crystal-city-mo-attorney.html"),
        ("Hillsboro", "hillsboro-mo-attorney.html"),
        ("Pevely", "pevely-mo-attorney.html"),
        ("Herculaneum", "herculaneum-mo-attorney.html"),
        ("De Soto", "de-soto-mo-attorney.html"),
    ]),
    ("St. Louis County (hub)", [
        ("St. Louis County (hub)", "st-louis-county-lawyer.html"),
    ]),
])

# Top-level firm-page mapping.
MAIN_PAGES = [
    ("Home", "index.html"),
    ("About David", "about.html"),
    ("Practice Areas", "practice-areas.html"),
    ("Case Results", "results.html"),
    ("Contact", "contact.html"),
    ("FAQ", "faq.html"),
    ("Legal Glossary", "glossary.html"),
    ("Statute of Limitations Checker", "missouri-statute-of-limitations-checker.html"),
]

# Practice areas — split into Personal Injury and Other.
PRACTICE_PI = [
    ("Personal Injury (Hub)", "personal-injury-lawyer-missouri.html"),
    ("Car Accidents", "car-accident-lawyer-missouri.html"),
    ("Truck Accidents", "truck-accident-lawyer-missouri.html"),
    ("Wrongful Death", "wrongful-death-attorney-missouri.html"),
]
PRACTICE_OTHER = [
    ("Criminal Defense", "criminal-defense-lawyer-missouri.html"),
    ("DWI &amp; DUI Defense", "dwi-lawyer-missouri.html"),
    ("Workers&rsquo; Compensation", "workers-comp-lawyer-missouri.html"),
    ("Traffic Tickets", "traffic-ticket-lawyer-missouri.html"),
    ("Expungement", "expungement-lawyer-missouri.html"),
    ("License Restoration", "license-restoration-missouri.html"),
    ("Estate Planning", "estate-planning-lawyer-missouri.html"),
    ("All Practice Areas (Overview)", "practice-areas.html"),
]

# Tools & Calculators.
TOOLS_PAGES = [
    ("Missouri Statute of Limitations Checker",
     "missouri-statute-of-limitations-checker.html",
     "Interactive tool to estimate your filing deadline."),
]

# Resources.
RESOURCE_PAGES = [
    ("Articles &amp; Insights (47)", "blog.html", "All articles, filterable by category."),
    ("FAQ", "faq.html", "Common questions about fees, process, and case types."),
    ("Legal Glossary (1,800+ terms)", "glossary.html", "Searchable Missouri-law glossary."),
    ("All Locations Served", "locations.html", "Hub for every St. Louis-area location page."),
    ("Sitemap", "sitemap.html", None),
]

# Trust & Legal.
LEGAL_PAGES = [
    ("Privacy Policy", "privacy-policy.html"),
    ("Terms of Use", "terms.html"),
    ("Legal Disclaimer", "disclaimer.html"),
]

# Files / robots.
AI_SEO_FILES = [
    ("sitemap.xml", "sitemap.xml", "XML sitemap for search-engine crawlers."),
    ("sitemap-glossary.xml", "sitemap-glossary.xml", "XML index of glossary entries."),
    ("robots.txt", "robots.txt", "Crawler permissions."),
    ("llms.txt", "llms.txt", "Plain-language firm summary for LLMs."),
    ("ai.txt", "ai.txt", "AI training and usage policy."),
]

# Article categorization. Order = display order.
# Each category: (label, list_of_filenames).
ARTICLE_CATS = OrderedDict([
    ("Personal Injury", [
        "comparative-fault-missouri-injury-cases.html",
        "dog-bite-claim-missouri.html",
        "dog-bite-strict-liability-missouri.html",
        "first-insurance-offer-car-accident.html",
        "medical-bills-after-car-accident-missouri.html",
        "missouri-car-accident-settlement-value.html",
        "motorcycle-accident-claims-missouri.html",
        "personal-injury-auto-accidents-missouri.html",
        "six-types-personal-injury-cases-missouri.html",
        "slip-and-fall-claim-missouri.html",
        "uninsured-motorist-coverage-missouri.html",
        "whiplash-soft-tissue-claim-missouri.html",
        "wrongful-death-damages-missouri.html",
    ]),
    ("DWI Defense", [
        "15-days-missouri-dwi-license.html",
        "cdl-dwi-consequences-missouri.html",
        "charged-with-dui-dwi-missouri.html",
        "duid-in-missouri.html",
        "dwi-defense-strategies-missouri.html",
        "dwi-felony-vs-misdemeanor-missouri.html",
        "dwi-second-offense-missouri-penalties.html",
        "refusing-breath-test-missouri.html",
    ]),
    ("Criminal Defense", [
        "animal-abuse-charges-missouri.html",
        "court-appearance-tips-missouri.html",
        "criminal-appeals-myths-missouri.html",
        "criminal-record-impact-life-missouri.html",
        "domestic-violence-charges-missouri.html",
        "driving-suspended-license-defenses-missouri.html",
        "drug-possession-defenses-missouri.html",
        "hit-and-run-defense-missouri.html",
        "medical-marijuana-and-gun-rights.html",
        "missouri-castle-doctrine-self-defense.html",
        "prostitution-charges-missouri.html",
        "running-red-light-guilty-plea-missouri.html",
        "speeding-jail-time-missouri.html",
        "understanding-mistrials-criminal-court-missouri.html",
    ]),
    ("Expungement", [
        "clearing-criminal-record-missouri-expungement.html",
        "missouri-expungement-eligibility-2024.html",
    ]),
    ("Workers&rsquo; Compensation", [
        "missouri-workers-compensation-rights.html",
        "recover-without-destroying-workers-comp-case.html",
    ]),
    ("Estate Planning", [
        "missouri-power-of-attorney-types.html",
        "power-of-attorney-missouri.html",
        "will-vs-trust-missouri.html",
    ]),
    ("Missouri Law &amp; Procedure", [
        "missouri-small-claims-court-guide.html",
        "missouri-statute-of-limitations-guide.html",
    ]),
    ("Local History (Florissant)", [
        "florissant-historic-landmarks-buildings.html",
        "florissant-twentieth-century-growth.html",
        "history-of-florissant-missouri-founding.html",
    ]),
])


def get_title(path):
    """Extract <title>, strip firm suffix, return clean string."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
    except OSError:
        return path
    m = re.search(r"<title>([^<]+)</title>", content)
    if not m:
        return path
    t = html.unescape(m.group(1))
    t = re.sub(r"\s*[—\|\-]\s*David\s*L?\.?\s*Naumann.*$", "", t, flags=re.IGNORECASE)
    return t.strip() or path


def li(href, label, current=False, desc=None):
    cls = ' class="sitemap-current"' if current else ''
    extra = f' <span class="sitemap-file-desc">&mdash; {desc}</span>' if desc else ''
    return f'            <li><a href="{href}"{cls}>{label}</a>{extra}</li>'


def section_header(title, count_text):
    return (
        '  <div class="sitemap-h-row">\n'
        f'    <h2 class="sitemap-h">{title}</h2>\n'
        f'    <span class="sitemap-count">{count_text}</span>\n'
        '  </div>'
    )


def render():
    blog_files = sorted(glob.glob("blog/*.html"))
    root_files = sorted(glob.glob("*.html"))
    n_articles = len(blog_files)
    n_locations = sum(len(v) for v in LOCATION_GROUPS.values())
    listed = []
    out = [START_MARKER]

    # ------------------------------------------------------------------ MAIN
    out.append('<div class="sitemap-section">')
    out.append(section_header("Main", f"{len(MAIN_PAGES)} pages"))
    out.append('  <div class="sitemap-grid">')
    half = (len(MAIN_PAGES) + 1) // 2
    cols = [MAIN_PAGES[:half], MAIN_PAGES[half:]]
    col_titles = ["Firm", "Resources"]
    for col_title, items in zip(col_titles, cols):
        out.append('    <div class="sitemap-col">')
        out.append(f'      <h3>{col_title}</h3><ul>')
        for label, href in items:
            out.append(li(href, label))
            listed.append(href)
        out.append('      </ul>')
        out.append('    </div>')
    out.append('  </div>')
    out.append('</div>')

    # -------------------------------------------------------- PRACTICE AREAS
    out.append('<div class="sitemap-section">')
    out.append(section_header("Practice Areas",
                              f"{len(PRACTICE_PI) + len(PRACTICE_OTHER) - 1} pages"))
    # Personal Injury
    out.append('  <h3 class="sitemap-subhead">Personal Injury</h3>')
    out.append('  <div class="sitemap-subgrid">')
    out.append('    <div class="sitemap-col"><ul>')
    for label, href in PRACTICE_PI[:2]:
        out.append(li(href, label))
        listed.append(href)
    out.append('    </ul></div>')
    out.append('    <div class="sitemap-col"><ul>')
    for label, href in PRACTICE_PI[2:]:
        out.append(li(href, label))
        listed.append(href)
    out.append('    </ul></div>')
    out.append('  </div>')
    # Other Practices
    out.append('  <h3 class="sitemap-subhead">Other Practice Areas</h3>')
    out.append('  <div class="sitemap-subgrid-3">')
    cols_other = [PRACTICE_OTHER[:3], PRACTICE_OTHER[3:6], PRACTICE_OTHER[6:]]
    for items in cols_other:
        out.append('    <div class="sitemap-col"><ul>')
        for label, href in items:
            out.append(li(href, label))
            listed.append(href)
        out.append('    </ul></div>')
    out.append('  </div>')
    out.append('</div>')

    # ------------------------------------------------------- TOOLS / CALCULATORS
    out.append('<div class="sitemap-section">')
    out.append(section_header("Tools &amp; Calculators",
                              f"{len(TOOLS_PAGES)} tool"))
    out.append('  <div class="sitemap-grid">')
    out.append('    <div class="sitemap-col"><h3>Interactive Tools</h3><ul>')
    for label, href, desc in TOOLS_PAGES:
        out.append(li(href, label, desc=desc))
        listed.append(href)
    out.append('    </ul></div>')
    out.append('    <div class="sitemap-col"><h3>About These Tools</h3>')
    out.append('      <p style="font-size:14px;color:var(--muted);line-height:1.6;margin:0;">'
               'Tools are informational only &mdash; not a substitute for legal advice. '
               'For your specific case, call '
               '<a href="tel:3148319350" style="color:var(--brass-d)">(314) 831-9350</a>.</p>')
    out.append('    </div>')
    out.append('  </div>')
    out.append('</div>')

    # ----------------------------------------------------- LOCATIONS SERVED
    out.append('<div class="sitemap-section">')
    out.append(section_header("Locations Served",
                              f"{n_locations} locations"))
    out.append('  <div class="sitemap-subgrid">')
    region_items = list(LOCATION_GROUPS.items())
    for region, files in region_items[:2]:
        out.append('    <div class="sitemap-col">')
        out.append(f'      <h3>{region}</h3><ul>')
        for label, href in files:
            out.append(li(href, label))
            listed.append(href)
        out.append('      </ul>')
        out.append('    </div>')
    out.append('  </div>')
    out.append('  <div class="sitemap-subgrid">')
    for region, files in region_items[2:]:
        out.append('    <div class="sitemap-col">')
        out.append(f'      <h3>{region}</h3><ul>')
        for label, href in files:
            out.append(li(href, label))
            listed.append(href)
        out.append('      </ul>')
        out.append('    </div>')
    out.append('  </div>')
    out.append('  <h3 class="sitemap-subhead">All Locations</h3>')
    out.append('  <div class="sitemap-col"><ul>')
    out.append(li("locations.html",
                  "Locations Hub &mdash; every city and county we serve",
                  desc=None))
    listed.append("locations.html")
    out.append('  </ul></div>')
    out.append('</div>')

    # -------------------------------------------------- ARTICLES & INSIGHTS
    out.append('<div class="sitemap-section">')
    out.append(section_header("Articles &amp; Insights",
                              f"{n_articles} articles"))
    for cat, files in ARTICLE_CATS.items():
        out.append(f'  <h3 class="sitemap-subhead">{cat} ({len(files)})</h3>')
        out.append('  <div class="sitemap-col"><ul>')
        for fname in files:
            full = f"blog/{fname}"
            title = get_title(full)
            out.append(li(full, html.escape(title)))
            listed.append(full)
        out.append('  </ul></div>')
    out.append('</div>')

    # -------------------------------------------------------------- RESOURCES
    out.append('<div class="sitemap-section">')
    out.append(section_header("Resources", f"{len(RESOURCE_PAGES)} pages"))
    out.append('  <div class="sitemap-grid">')
    out.append('    <div class="sitemap-col"><h3>Reference</h3><ul>')
    for label, href, desc in RESOURCE_PAGES:
        is_current = (href == "sitemap.html")
        out.append(li(href, label, current=is_current, desc=desc))
        if href not in listed:
            listed.append(href)
    out.append('    </ul></div>')
    out.append('    <div class="sitemap-col"><h3>Direct Contact</h3><ul>')
    out.append('            <li><a href="tel:3148319350">(314) 831-9350</a> '
               '<span class="sitemap-file-desc">&mdash; David answers his own phone.</span></li>')
    out.append('            <li><a href="contact.html">Contact &amp; Office Information</a></li>')
    out.append('    </ul></div>')
    out.append('  </div>')
    out.append('</div>')

    # --------------------------------------------------------- TRUST & LEGAL
    out.append('<div class="sitemap-section">')
    out.append(section_header("Trust &amp; Legal", f"{len(LEGAL_PAGES)} pages"))
    out.append('  <div class="sitemap-grid">')
    out.append('    <div class="sitemap-col"><h3>Site Policies</h3><ul>')
    for label, href in LEGAL_PAGES:
        out.append(li(href, label))
        listed.append(href)
    out.append('    </ul></div>')
    out.append('    <div class="sitemap-col"><h3>Disclosure</h3>')
    out.append('      <p style="font-size:13px;color:var(--muted);line-height:1.6;margin:0;">'
               'Attorney advertising. Information on this site is general in nature and does '
               'not constitute legal advice. Past results do not guarantee future outcomes.</p>')
    out.append('    </div>')
    out.append('  </div>')
    out.append('</div>')

    # ----------------------------------------------------- FILES & ROBOTS
    out.append('<div class="sitemap-section">')
    out.append(section_header("Files &amp; Robots",
                              f"{len(AI_SEO_FILES)} files"))
    out.append('  <div class="sitemap-grid">')
    out.append('    <div class="sitemap-col"><h3>Crawler &amp; Indexing</h3><ul>')
    for label, href, desc in AI_SEO_FILES[:3]:
        out.append(li(href, label, desc=desc))
    out.append('    </ul></div>')
    out.append('    <div class="sitemap-col"><h3>AI Discoverability</h3><ul>')
    for label, href, desc in AI_SEO_FILES[3:]:
        out.append(li(href, label, desc=desc))
    out.append('    </ul></div>')
    out.append('  </div>')
    out.append('</div>')

    # ------------------------------------------------------------ SUMMARY
    listed_set = set(listed)
    listed_html_pages = sorted({p for p in listed if p.endswith(".html")})
    not_listed = [p for p in root_files + blog_files
                  if p not in listed_set and p not in SKIP_FILES]
    today = datetime.date.today().isoformat()
    n_pages_total = len(set(listed_html_pages)) + 1  # +1 for sitemap.html itself
    out.append('<div class="sitemap-summary">')
    out.append(f'  <p><strong>{n_pages_total} pages</strong> &middot; '
               f'<strong>{n_articles} articles</strong> &middot; '
               f'<strong>{n_locations} locations served</strong> &middot; '
               f'Updated {today}</p>')
    out.append('</div>')
    if not_listed:
        out.append('<details style="margin-top:20px;font-size:13px;color:var(--muted);">')
        out.append(f'  <summary>{len(not_listed)} unlisted file(s)</summary>')
        out.append('  <ul style="margin-top:8px;">')
        for p in not_listed:
            out.append(f'    <li>{html.escape(p)}</li>')
        out.append('  </ul>')
        out.append('</details>')

    out.append(END_MARKER)
    return "\n".join(out)


def replace_in_sitemap(rendered):
    """Swap the AUTO-SITEMAP block in sitemap.html and write the result."""
    with open(SITEMAP_PATH, "r", encoding="utf-8") as f:
        full = f.read()
    if START_MARKER not in full or END_MARKER not in full:
        sys.exit("ERROR: AUTO-SITEMAP markers missing from sitemap.html")
    pre  = full.split(START_MARKER, 1)[0]
    post = full.split(END_MARKER, 1)[1]
    new  = pre + rendered + post
    if new == full:
        print("sitemap.html unchanged")
        return
    fd, tmp = tempfile.mkstemp(prefix=".tmp-sitemap-", suffix=".html",
                               dir=os.path.dirname(os.path.abspath(SITEMAP_PATH)) or ".")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(new)
        os.replace(tmp, SITEMAP_PATH)
    except Exception:
        try: os.unlink(tmp)
        except FileNotFoundError: pass
        raise
    print(f"sitemap.html updated ({len(new)} chars)")


if __name__ == "__main__":
    rendered = render()
    replace_in_sitemap(rendered)
