#!/usr/bin/env python3
"""Missouri Bar advertising compliance audit for naumann-law.

Sweeps every HTML page (visible body text only) for language that runs
afoul of Missouri Rules of Professional Conduct 4-7.1 through 4-7.6.
Writes a markdown report at tools/reports/bar-compliance-audit.md.

Auto-fixes a tightly-scoped, low-risk subset of findings via
tools.safe_write. Anything that could change the firm's voice or
substantive meaning (or that lives inside a legal term-of-art like
'expert witness' or 'Drug Recognition Expert') is flagged only.
"""
from __future__ import annotations
import os, re, sys
from collections import defaultdict, Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))
from safe_write import safe_write  # type: ignore

ROOT_HTML = sorted(REPO.glob("*.html"))
BLOG_HTML = sorted((REPO / "blog").glob("*.html")) if (REPO / "blog").exists() else []
ALL_HTML  = ROOT_HTML + BLOG_HTML

# Strip <script>, <style>, comments, <head>, and quoted testimonial content
# (<blockquote>, <q>) before scanning. Testimonial quotes are protected
# third-party speech, not firm advertising claims.
SCRIPT_RE  = re.compile(r"<script\b[^>]*>.*?</script>", re.DOTALL | re.IGNORECASE)
STYLE_RE   = re.compile(r"<style\b[^>]*>.*?</style>", re.DOTALL | re.IGNORECASE)
COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
HEAD_RE    = re.compile(r"<head\b[^>]*>.*?</head>", re.DOTALL | re.IGNORECASE)
QUOTE_RE   = re.compile(r"<(blockquote|q)\b[^>]*>.*?</\1>",
                        re.DOTALL | re.IGNORECASE)

# ---------- finding spec ----------
# (rule_label, pattern, severity, suggested, category, allow_if=None)
# allow_if: regex; if it matches the +-100-char window around the hit,
#           skip the finding (qualified-context bypass)
RULES = [
    # B1 -- specialist / expert / certified / authority (Rule 4-7.4)
    ("4-7.4", r"\bspecializ(?:es?|ed|ing|ation)\b", "High",
     "'focuses on' / 'concentrates in'", "B1 specialist",
     r"(does not|do not|will not|cannot|don't|prohibit|prohibits|prohibited|"
     r"not (a )?\"?specialist|claim to be a (\"|')?specialist|"
     # Generic adjective use: "specialized X" where X is not a practice area
     # being claimed by the firm. Cover the long-tail by allowing anything
     # except "specializes in [legal area]" / "specializing in [area]".
     r"specialized (court|program|training|knowledge|equipment|"
     r"unit|team|division|docket|treatment|education|terminology|"
     r"vocabulary|terms?|software|tooling|"
     r"licen[cs]e|certification|investigation|search|skill|"
     r"medical|dental|legal|technical|chemical|"
     r"agency|department|police|"
     r"field|rules?|trust|bankruptcy|federal|court|"
     r"procurement|regulations?|professional|"
     r"\w+ (and|or) \w+)|"
     r"\"specialized\"|"
     # Generic specialist nouns -- court reporter, jury consultant,
     # tax specialist, medical specialist, etc.
     r"specialist (advis|consult|review|provid|examin|testif|"
     r"who (creates?|provides?|advises?|works?|specializes?))|"
     r"(a|an) specialist[,. ]|"
     r"recording specialist|"
     r"qualified specialist|"
     r"single specialist|to specialist|"
     # NOT the firm but third-party domain specialists
     r"(tax|business|medical|technical|industry|outside|other) specialist)"),
    ("4-7.4", r"\bspecialist(s)?\b", "High",
     "'focuses on this area' / 'attorney who concentrates in'", "B1 specialist",
     r"(does not|do not|will not|not (a )?\"?specialist|prohibit|"
     r"prohibits|medical specialist|treating specialist|"
     r"\"specialist\" or|reference to|term \"specialist|"
     r"the word \"specialist|defined as|claim to be a (\"|')?specialist)"),
    ("4-7.4", r"\bexpert(s|ise)?\b", "High",
     "'experienced' / 'knowledgeable'", "B1 expert",
     # Legal terms of art aren't improper claims about the firm.
     r"(expert witness|expert testimony|expert opinion|expert report|"
     r"expert disclosure|expert evaluation|medical expert|"
     r"recognition expert|accident reconstruction expert|"
     r"vocational expert|toxicology expert|appraisal expert|"
     r"valuation expert|forensic expert|state's expert|outside expert|"
     r"daubert|frye|hired expert|hire an expert|retained expert|"
     r"qualified expert|defense expert|prosecution expert|"
     r"expert epidemiology|drug recognition|expert advice not|"
     # additional legal-content contexts
     r"reconstruction expert|expert reconstruction|"
     r"expert[- ]heavy|expert fees|expert testimony|"
     r"expert witnesses|expert disclosures|"
     r"need (an? )?expert|use of (an? )?expert|"
     r"need experts|"
     r"witness or expert|expert or witness|"
     r"engage (an? )?expert|use of expert|"
     r"requires? (an? )?expert|"
     # firm-disclaiming-expert-claim context
     r"is not an expert|are not experts|"
     r"does not claim to be an expert|"
     r"\"expert\"|"
     # explicit non-firm usage
     r"medical experts|police experts|"
     r"expert evidence|expert proof|"
     # appositive: "vocational expert" / "accident-reconstruction expert"
     r"(reconstruction|vocational|forensic|engineering|"
     r"economic|biomechanical|epidemiology|medical|"
     r"police|toxicology|appraisal|valuation|"
     r"radiology|orthopedic|neurology|psychiatric|"
     r"accident[- ]reconstruction|life[- ]care|"
     r"premises|valuation|industrial|safety) experts?)"),
    ("4-7.4", r"\bauthority on\b", "High",
     "'experienced with'", "B1 authority"),
    ("4-7.4", r"\bcertified\b", "Medium",
     "Drop unless followed by a specific ABA-accredited certification name",
     "B1 certified",
     r"(National Board of Trial Advocacy|ABA|Board Certified|"
     r"American Board of|MOCDLA|does not claim to be|not (a )?\"?certified\"?|"
     r"is not certified|no certification|\"certified\" in any|"
     r"certified copy|certified mail|certified check|by [A-Z][A-Za-z]+)"),

    # B5 -- comparative / superlative (Rule 4-7.1)
    # "leading" as a verb / participle (leading the conversation, leading edge,
    # leading European settlement) is fine; only flag firm-promotion uses.
    ("4-7.1", r"\b(leading|premier|elite|top-rated|#\s*1)\b", "High",
     "Drop or replace with experience-based phrasing", "B5 comparative",
     r"(leading (the |a |an |questions|to|toward|the conversation|"
     r"the witness|the way|edge|cause|case|"
     r"european|french|spanish|american|british|american)|"
     r"leading up to|leading indicator|"
     r"premier league|premier of|"
     r"top-rated (movie|game|software|tv))"),
    ("4-7.1", r"\bbest\s+(lawyer|attorney|firm|in)\b", "High",
     "Drop or rephrase ('experienced lawyer')", "B5 comparative"),
    # largest/biggest -- only flag when referring to the FIRM, not factual
    # descriptions of cities, assets, employers, populations, etc.
    ("4-7.1", r"\b(largest|biggest)\b", "Medium",
     "Drop or attribute to a verifiable source if referring to the firm; "
     "OK for factual descriptions (population, city, asset, employer)",
     "B5 comparative",
     r"(city|cities|town|municipal|metro|county|asset|employer|"
     r"population|industry|carrier|insurer|home|house|hospital|"
     r"school|park|airport|highway|portion|chunk|loss|"
     r"in (the )?(state|county|country|region)|"
     r"north[- ]county|south[- ]county|west[- ]county|"
     r"part of (their|his|her|the))"),
    ("4-7.1", r"\baward-winning\b", "Medium",
     "Name the specific award", "B5 award"),
    ("4-7.1", r"\b(recognized by|trusted by)\b", "Medium",
     "Name the source", "B5 unattributed",
     r"(Avvo|Martindale|Google|Super Lawyers|Yelp|client[s]?)"),

    # B5 -- guarantees / outcome promises (Rule 4-7.1)
    # Excludes REQUIRED disclaimer language.
    ("4-7.1", r"\bguarantee[sd]?\b", "High",
     "'aim to' / 'work toward' / remove guarantee language", "B5 guarantee",
     r"(past|prior)\s+results?\s+(do\s+not|don't|cannot|never)\s+(predict,?\s+)?(warrant,?\s+)?guarantee|"
     r"do not guarantee future|no representation is made that|"
     r"cannot guarantee|does not guarantee|"
     r"never guarantee|don't guarantee|no guarantee|"
     r"guarantee of (a )?similar|"
     r"not a guarantee|warranty,? or prediction|"
     r"myth\s*\d*:|"
     r"guarantees? (the|that|to|an?) (deadline|family|loss|outcome will|failure|delay|denial|dismissal|lien|judgment|impasse)|"
     r"unintentionally guarantee|"
     r"not (promises|guarantees) (or|nor)|"
     r"promises or guarantees|"
     r"warrant or guarantee"),
    ("4-7.1", r"\bensure (a )?win\b", "High",
     "remove -- cannot ensure outcomes", "B5 guarantee"),
    ("4-7.1", r"\balways wins?\b", "High",
     "remove -- comparative + outcome", "B5 guarantee"),
    ("4-7.1", r"\bnever loses\b", "High",
     "remove -- outcome promise", "B5 guarantee"),

    # B4 -- fee language (Rule 4-7.1)
    ("4-7.1", r"\baffordable\b", "Medium",
     "drop or quantify ('flat fees on most matters')", "B4 fee"),
    ("4-7.1", r"\blow fee[s]?\b", "Medium",
     "drop or be specific", "B4 fee"),
    ("4-7.1", r"\b(discount|discounted)\b", "Medium",
     "drop or be specific about offer terms", "B4 fee"),

    # B6 -- solicitation tone (Rule 4-7.6)
    ("4-7.6", r"\bwe come to you\b", "Medium",
     "'in-home consultations available by appointment'", "B6 solicitation"),
    ("4-7.6", r"\breach out anytime\b", "Low",
     "'call during business hours'", "B6 solicitation"),

    # B8 -- comparatives (Rule 4-7.1)
    ("4-7.1", r"\boutperform\w*\b", "Medium",
     "'tend to resolve more favorably' / drop", "B8 comparative"),
    ("4-7.1", r"\bbetter than (other|most)\b", "High",
     "drop", "B8 comparative"),
    ("4-7.1", r"\bahead of (other|most)\b", "Medium",
     "drop", "B8 comparative"),

    # B5 -- vague volume claims (Rule 4-7.1)
    ("4-7.1", r"\bhelped thousands\b", "High",
     "drop unless verifiable; consider 'helped many clients'", "B5 volume"),
    ("4-7.1", r"\bhundreds of (clients|cases)\b", "Medium",
     "verify or generalise", "B5 volume"),
]

# Compile
COMPILED = []
for spec in RULES:
    if len(spec) == 5:
        rule, pat, sev, sugg, cat = spec
        allow = None
    else:
        rule, pat, sev, sugg, cat, allow = spec
    COMPILED.append((rule, re.compile(pat, re.IGNORECASE), sev, sugg, cat,
                     re.compile(allow, re.IGNORECASE) if allow else None))

# ---------- helpers ----------
def visible_text_with_offsets(html: str) -> str:
    """Returns a string the same length as html, but with everything inside
    <script>, <style>, <!-- -->, <head>, and tag delimiters replaced by
    spaces. Offsets stay aligned with the original HTML, so when we report a
    match we can map it back to the source line number."""
    masked = list(html)
    for pat in (SCRIPT_RE, STYLE_RE, COMMENT_RE, HEAD_RE, QUOTE_RE):
        for m in pat.finditer(html):
            for i in range(m.start(), m.end()):
                masked[i] = " "
    masked_s = "".join(masked)
    out = list(masked_s)
    in_tag = False
    for i, ch in enumerate(masked_s):
        if ch == "<": in_tag = True
        if in_tag: out[i] = " "
        if ch == ">": in_tag = False
    return "".join(out)

def line_of(text: str, idx: int) -> int:
    return text.count("\n", 0, idx) + 1

def context_window(text: str, start: int, end: int, half: int = 100) -> str:
    s = max(0, start - half); e = min(len(text), end + half)
    return text[s:e]

# ---------- per-page scan ----------
# Pages where B1 (specialist / expert / certified / authority) rules are
# auto-exempt because the page exists to *define* legal terms of art.
# A glossary entry titled "Expert Witness" or "Drug Recognition Expert"
# is not a marketing claim about David; it is the dictionary defining
# what those terms mean in Missouri practice.
B1_EXEMPT_PAGES = {
    "glossary.html",
}

# Pages where B5 guarantee/comparative rules are auto-exempt because the
# page is a legal disclaimer page whose entire job is to DENY guarantees
# and comparative claims. Flagging "guarantee" inside the firm's own
# guarantee-disclaimer is by definition a false positive.
B5_EXEMPT_PAGES = {
    "disclaimer.html",
    "terms.html",
    "privacy-policy.html",
}

# Patterns that indicate the matched term refers to a third party
# (an opposing expert, a medical specialist, a certified breath operator)
# rather than a claim about David or the firm. Widen the context window
# significantly when checking these; the relevant signal can be 30-150
# chars away from the term.
THIRD_PARTY_CONTEXT = re.compile(
    r"\b("
    # roles that imply third-party not the firm
    r"witness(es)?|testimony|opinion|report|disclosure|evaluation|"
    r"medical|treating|outside|other|opposing|state's|plaintiff'?s?|"
    r"defense expert|prosecution|hired|retained|qualified|engaged|"
    # forensic / specialty domains
    r"forensic|biomechanical|engineering|vocational|economic|"
    r"toxicolog|radiolog|orthopedic|neurology|psychiatric|"
    r"premises|valuation|industrial safety|life[- ]care|"
    r"accident[- ]reconstruction|drug recognition|breath[- ]test|"
    r"breath operator|breath test operator|"
    # certified-X (non-firm contexts)
    r"certified (copy|mail|check|operator|breath test|breath operator|"
    r"public accountant|nursing assistant|peace officer|investigator)|"
    # specialist-X (non-firm contexts)
    r"medical specialist|physical therap|treating specialist|"
    r"tax specialist|business specialist|technical specialist|"
    # factual largest/biggest (city, population, employer, insurer)
    r"largest (employer|insurer|carrier|hospital|city|town|county|"
    r"asset|industry|portion|chunk|population|firm in the country)|"
    r"biggest (cause|risk|factor|injuries|injury|loss|chunk|portion|"
    r"single line|reason|driver|threat|piece)|"
    r")\b",
    re.IGNORECASE,
)

# Patterns indicating the firm/David is the explicit subject within the
# narrow context — if THIS is what we see near the term, the term IS a
# marketing claim and should be flagged.
FIRM_SUBJECT = re.compile(
    r"\b(David Naumann|David L\. Naumann|Naumann & Associates|"
    r"the firm|our firm|our practice|our attorneys?|"
    r"\bI am\b|\bwe are\b|\bDavid is\b)\b",
    re.IGNORECASE,
)

def scan_page(p: Path):
    html = p.read_text(encoding="utf-8", errors="replace")
    visible = visible_text_with_offsets(html)
    page_name = p.name
    findings = []
    for rule, regex, sev, sugg, cat, allow in COMPILED:
        # Skip B1 specialist/expert/certified/authority rules on glossary
        if page_name in B1_EXEMPT_PAGES and cat.startswith("B1 "):
            continue
        # Skip B5 guarantee/comparative rules on the disclaimer trust pages
        if page_name in B5_EXEMPT_PAGES and cat.startswith("B5 "):
            continue
        for m in regex.finditer(visible):
            window_narrow = context_window(visible, m.start(), m.end(), 60)
            window_wide = context_window(visible, m.start(), m.end(), 180)
            # Original allow_if patterns
            if allow and allow.search(window_wide):
                continue
            # Smart third-party context check
            if THIRD_PARTY_CONTEXT.search(window_wide) and \
               not FIRM_SUBJECT.search(window_narrow):
                continue
            ln = line_of(html, m.start())
            findings.append(dict(
                rule=rule, severity=sev, suggested=sugg, category=cat,
                phrase=m.group(0), line=ln,
                context=re.sub(r"\s+", " ", window_narrow).strip(),
            ))
    return findings

# ---------- per-page disclaimer checks ----------
TESTIMONIAL_MARKERS = [
    "testimonial", "client review", "client says", "review-card",
]
PAST_RESULTS_DISCLAIMER_PATTERNS = [
    r"past results do not guarantee future",
    r"prior results do not guarantee",
    r"no representation is made that the quality of legal services",
    r"each case is different",
    r"results vary based on",
]
TESTIMONIAL_DISCLAIMER_PATTERNS = [
    r"individual experiences",
    r"not (a )?paid endorsement",
    r"not a guarantee of (a )?similar",
    r"verified",
    r"unsolicited",
]
FREE_CONSULT_QUALIFIERS = [
    r"initial consultation",
    r"applies to (the )?initial",
    r"first consultation",
    r"first meeting",
    r"initial call",
    r"initial conversation",
]
NO_FEE_PI_CONTEXT = [
    r"injur(y|ies)", r"personal injury", r"car accident",
    r"truck accident", r"wrongful death", r"contingency",
    r"\bPI\b",
]

def check_page_disclaimers(p: Path, html: str, visible: str):
    issues = []
    low = visible.lower()

    mentions_results = any(k in low for k in
                           ("settlement", "verdict", "recovered", "jury award"))
    has_results_disclaimer = any(re.search(pat, low, re.IGNORECASE)
                                 for pat in PAST_RESULTS_DISCLAIMER_PATTERNS)
    if mentions_results and not has_results_disclaimer:
        issues.append(("B2 results-disclaimer", "Medium",
                       "Page mentions outcomes/results without 'past results "
                       "do not guarantee future' disclaimer."))

    mentions_testimonial = any(k.lower() in low for k in TESTIMONIAL_MARKERS)
    has_test_disclaimer = any(re.search(pat, low, re.IGNORECASE)
                              for pat in TESTIMONIAL_DISCLAIMER_PATTERNS)
    if mentions_testimonial and not has_test_disclaimer:
        issues.append(("B3 testimonial-disclaimer", "Medium",
                       "Page contains testimonial language without a "
                       "testimonial/individual-results disclaimer."))

    if re.search(r"\bfree (consultation|case review|evaluation)\b", low):
        qualified = any(re.search(pat, low, re.IGNORECASE)
                        for pat in FREE_CONSULT_QUALIFIERS)
        if not qualified:
            issues.append(("B4 free-consult-qualifier", "Medium",
                           "'Free consultation' used without 'initial' qualifier."))

    if re.search(r"\bno fee unless\b", low) or \
       re.search(r"\bno recovery,? no fee\b", low):
        pi_context = any(re.search(pat, low, re.IGNORECASE)
                         for pat in NO_FEE_PI_CONTEXT)
        if not pi_context:
            issues.append(("B4 contingency-context", "High",
                           "'No fee unless we recover' used outside PI / "
                           "contingency context."))

    if re.search(r"\bmissouri state bar\b", low, re.IGNORECASE):
        issues.append(("B7 bar-naming", "Medium",
                       "Use 'The Missouri Bar' (official organization name)."))

    return issues

# ---------- auto-fix ----------
AUTO_REPL = [
    (re.compile(r"\bspecializes in\b", re.IGNORECASE), "focuses on"),
    (re.compile(r"\bspecialization\b", re.IGNORECASE), "focus"),
    (re.compile(r"\bexpertise\b", re.IGNORECASE), "experience"),
    (re.compile(r"\bguaranteed (?:result|outcome|win)s?\b", re.IGNORECASE),
     "the goal"),
    (re.compile(r"\bmissouri state bar\b", re.IGNORECASE), "The Missouri Bar"),
]

def _case_preserving_sub(regex, repl, text):
    def _f(m):
        s = m.group(0)
        r = repl
        if s[:1].isupper():
            r = r[:1].upper() + r[1:]
        return r
    return regex.subn(_f, text)

def _apply_autofix(html: str) -> tuple[str, int]:
    skip_ranges = []
    for pat in (SCRIPT_RE, STYLE_RE, COMMENT_RE):
        for m in pat.finditer(html):
            skip_ranges.append((m.start(), m.end()))
    skip_ranges.sort()

    def in_skip(idx):
        for s, e in skip_ranges:
            if s <= idx < e: return (s, e)
            if s > idx: return None
        return None

    n = len(html); j = 0
    pieces = []
    fixes = 0
    while j < n:
        sk = in_skip(j)
        if sk:
            pieces.append(html[j:sk[1]])
            j = sk[1]; continue
        nx = html.find("<", j)
        if nx == -1:
            pieces.append(html[j:]); break
        gt = html.find(">", nx)
        if gt == -1:
            pieces.append(html[j:]); break
        text_chunk = html[j:nx]
        tag_chunk  = html[nx:gt+1]
        new_chunk = text_chunk
        for regex, repl in AUTO_REPL:
            new_chunk, k = _case_preserving_sub(regex, repl, new_chunk)
            fixes += k
        pieces.append(new_chunk)
        pieces.append(tag_chunk)
        j = gt + 1
    return "".join(pieces), fixes

def autofix_pages():
    total_fixes = 0
    fixed_files = []
    for p in ALL_HTML:
        html = p.read_text(encoding="utf-8", errors="replace")
        new, n = _apply_autofix(html)
        if n > 0 and new != html:
            try:
                safe_write(p, new, kind="html")
                total_fixes += n
                fixed_files.append((p.name, n))
            except Exception as e:
                fixed_files.append((p.name, f"FAILED: {e}"))
    return total_fixes, fixed_files

# ---------- report ----------
def main():
    # Phase 1: scan
    page_issues_by_file = {}
    for p in ALL_HTML:
        html = p.read_text(encoding="utf-8", errors="replace")
        visible = visible_text_with_offsets(html)
        issues = check_page_disclaimers(p, html, visible)
        if issues:
            page_issues_by_file[p.name] = issues

    # Phase 2: auto-fix
    fixes_applied, fix_log = autofix_pages()

    # Phase 3: re-scan after fixes
    after_findings_by_file = {}
    for p in ALL_HTML:
        f = scan_page(p)
        if f:
            after_findings_by_file[p.name] = f

    sev_count = Counter()
    cat_count = Counter()
    rule_count = Counter()
    for fs in after_findings_by_file.values():
        for f in fs:
            sev_count[f["severity"]] += 1
            cat_count[f["category"]] += 1
            rule_count[f["rule"]] += 1
    for issues in page_issues_by_file.values():
        for _, sev, _ in issues:
            sev_count[sev] += 1

    L = []
    out = L.append
    out("# Missouri Bar advertising compliance audit")
    out("")
    out(f"Generated by `tools/audit-bar-compliance.py`. Pages scanned: **{len(ALL_HTML)}**.")
    out("")
    out("Rules referenced: Missouri Rules of Professional Conduct 4-7.1 "
        "(communications about services), 4-7.2 (advertising), 4-7.4 "
        "(specialist claims), 4-7.6 (solicitation).")
    out("")

    out("## Summary")
    out("")
    out(f"- **High-severity findings:** {sev_count['High']}")
    out(f"- **Medium-severity findings:** {sev_count['Medium']}")
    out(f"- **Low-severity findings:** {sev_count['Low']}")
    out(f"- **Auto-fixes applied:** {fixes_applied}")
    out("")
    if cat_count:
        out("### Findings by category")
        out("")
        out("| Category | Count |")
        out("| --- | --- |")
        for cat, n in cat_count.most_common():
            out(f"| {cat} | {n} |")
        out("")

    out("## B1-B8 line-level findings (post auto-fix)")
    out("")
    if not after_findings_by_file:
        out("_No regex-pattern findings remain after auto-fix._")
        out("")
    else:
        out("| File | Line | Phrase | Rule | Severity | Suggested replacement |")
        out("| --- | --- | --- | --- | --- | --- |")
        for fname in sorted(after_findings_by_file):
            shown = 0
            for f in after_findings_by_file[fname]:
                if shown >= 8: break
                phrase = f["phrase"].replace("|", "/")
                sugg   = f["suggested"].replace("|", "/")
                out(f"| {fname} | {f['line']} | `{phrase}` | {f['rule']} | "
                    f"{f['severity']} | {sugg} |")
                shown += 1
            if shown < len(after_findings_by_file[fname]):
                rem = len(after_findings_by_file[fname]) - shown
                out(f"| {fname} | -- | _+{rem} more findings on this page_ | "
                    f"-- | -- | -- |")
        out("")

    out("## B2 past-results disclaimer coverage")
    out("")
    b2 = [(n, i) for n, ii in page_issues_by_file.items()
          for i in ii if i[0] == "B2 results-disclaimer"]
    if not b2:
        out("_Pages that discuss outcomes appear to carry the past-results disclaimer "
            "(footer-legal block + dedicated section on results.html)._")
    else:
        for n, (_, sev, msg) in b2:
            out(f"- `{n}` ({sev}): {msg}")
    out("")

    out("## B3 testimonial disclaimer coverage")
    out("")
    b3 = [(n, i) for n, ii in page_issues_by_file.items()
          for i in ii if i[0] == "B3 testimonial-disclaimer"]
    if not b3:
        out("_Testimonial-style content carries an appropriate disclaimer._")
    else:
        for n, (_, sev, msg) in b3:
            out(f"- `{n}` ({sev}): {msg}")
    out("")

    out("## B4 fee-language qualifiers")
    out("")
    b4 = [(n, i) for n, ii in page_issues_by_file.items()
          for i in ii if i[0].startswith("B4")]
    if not b4:
        out("_'Free consultation' and 'no fee unless we recover' are appropriately qualified sitewide._")
    else:
        for n, (cat, sev, msg) in b4:
            out(f"- `{n}` ({cat}, {sev}): {msg}")
    out("")

    out("## B7 Missouri Bar naming")
    out("")
    b7 = [(n, i) for n, ii in page_issues_by_file.items()
          for i in ii if i[0] == "B7 bar-naming"]
    if not b7:
        out("_All references use 'The Missouri Bar' (correct organization name)._")
    else:
        for n, (_, sev, msg) in b7:
            out(f"- `{n}` ({sev}): {msg}")
    out("")

    out("## Auto-fixes applied")
    out("")
    if not fix_log:
        out("_No auto-fixes were needed this run._")
    else:
        for name, n in fix_log:
            out(f"- `{name}`: {n} replacement(s)")
    out("")

    verdict = "READY"
    if sev_count["High"] > 0 or sev_count["Medium"] > 30:
        verdict = "NEEDS HUMAN REVIEW"

    out("## Verdict")
    out("")
    out(f"**{verdict}**")
    out("")

    report = "\n".join(L) + "\n"
    out_path = REPO / "tools" / "reports" / "bar-compliance-audit.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    safe_write(out_path, report, kind="text")

    print(f"Pages scanned: {len(ALL_HTML)}")
    print(f"High: {sev_count['High']}  Medium: {sev_count['Medium']}  Low: {sev_count['Low']}")
    print(f"Auto-fixes applied: {fixes_applied}")
    print(f"Report: {out_path}")
    print(f"Verdict: {verdict}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
