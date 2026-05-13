#!/usr/bin/env python3
"""One-off normalizer for the 47 blog articles.

Goals (per spec in task #150):
1. Add canonical <section class="article-foot"> Related Reading to 21 articles
   that are missing it, JUST BEFORE the <section class="cta-section">.
2. Remove duplicated <section class="section dark"> blocks in articles:
   - FAQ section dark -> convert to in-prose FAQ heading + Q/A pairs inside
     article-body (preserve content, speakable schema is unaffected).
   - Related-reading section dark -> remove (article-foot replaces it).
3. Normalize inline-styled disclaimer <p> tags to class="article-disclaimer".
   Remove duplicate-disclaimer paragraph when one already exists outside the
   <div class="container">.
4. Replace inline style="color:var(--brass-d);font-weight:600;" with
   class="t-brass-d" (the existing utility class).
5. Validate via tools.safe_write on every write.
"""
from __future__ import annotations
import re, sys
from pathlib import Path

# allow `from tools.safe_write import safe_write`
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools.safe_write import safe_write

REPO = Path(__file__).resolve().parent.parent
BLOG = REPO / "blog"

# ---------- Related Reading mapping ------------------------------------------
# (related-card mapping for the 21 articles missing article-foot)
# Format: filename -> [(href, ttl, desc), ...]
# desc is sourced from the actual meta description / first sentence — no
# fabrications. href is relative to /blog/ unless prefixed with ../.

RELATED = {
    "charged-with-dui-dwi-missouri.html": [
        ("refusing-breath-test-missouri.html",
         "Refusing a Breath Test in Missouri",
         "Missouri implied consent under RSMo §577.020-§577.041. Refusing the breath test triggers a 1-year revocation."),
        ("15-days-missouri-dwi-license.html",
         "The 15 Days That Decide Your License",
         "A Missouri DWI sets two clocks in motion — and one of them runs out in fifteen days."),
        ("dwi-defense-strategies-missouri.html",
         "Common Defenses to a Missouri DWI Charge",
         "The DWI defenses that actually move cases — probable cause, field sobriety, breath-test calibration, rising BAC."),
        ("../dwi-lawyer-missouri.html",
         "Missouri DWI Defense Lawyer",
         "Full overview of DWI representation in Missouri."),
    ],
    "clearing-criminal-record-missouri-expungement.html": [
        ("missouri-expungement-eligibility-2024.html",
         "Who Qualifies for Expungement in Missouri Today",
         "RSMo §610.140 expanded the expungeable offenses dramatically. Who qualifies, the waiting periods, the lifetime caps."),
        ("criminal-record-impact-life-missouri.html",
         "How a Missouri Criminal Record Could Impact Your Life",
         "Employment, housing, professional licensing, federal benefits, firearm rights, immigration."),
        ("../expungement-lawyer-missouri.html",
         "Missouri Expungement Lawyer",
         "Full overview of Missouri expungement representation."),
    ],
    "court-appearance-tips-missouri.html": [
        ("criminal-record-impact-life-missouri.html",
         "How a Missouri Criminal Record Could Impact Your Life",
         "Employment, housing, professional licensing, federal benefits, firearm rights, immigration."),
        ("criminal-appeals-myths-missouri.html",
         "Common Myths About Criminal Appeals in Missouri",
         "What Missouri criminal appeals actually are — the timeline, the standard of review, what gets reversed."),
        ("understanding-mistrials-criminal-court-missouri.html",
         "Understanding Mistrials in Missouri Criminal Court",
         "The most common causes, the double-jeopardy analysis for retrial, what happens after."),
        ("../criminal-defense-lawyer-missouri.html",
         "Missouri Criminal Defense Lawyer",
         "Full overview of Missouri criminal defense representation."),
    ],
    "criminal-appeals-myths-missouri.html": [
        ("understanding-mistrials-criminal-court-missouri.html",
         "Understanding Mistrials in Missouri Criminal Court",
         "The most common causes, the double-jeopardy analysis for retrial, what happens after."),
        ("clearing-criminal-record-missouri-expungement.html",
         "Clearing Your Missouri Criminal Record",
         "Missouri expungement under RSMo §610.140 — who qualifies, what gets cleared, the waiting periods."),
        ("criminal-record-impact-life-missouri.html",
         "How a Missouri Criminal Record Could Impact Your Life",
         "Employment, housing, professional licensing, federal benefits, firearm rights, immigration."),
        ("../criminal-defense-lawyer-missouri.html",
         "Missouri Criminal Defense Lawyer",
         "Full overview of Missouri criminal defense representation."),
    ],
    "criminal-record-impact-life-missouri.html": [
        ("missouri-expungement-eligibility-2024.html",
         "Who Qualifies for Expungement in Missouri Today",
         "RSMo §610.140 expanded the expungeable offenses dramatically. Waiting periods, lifetime caps."),
        ("clearing-criminal-record-missouri-expungement.html",
         "Clearing Your Missouri Criminal Record",
         "Missouri expungement procedure — who qualifies, what gets cleared, and the procedural steps."),
        ("medical-marijuana-and-gun-rights.html",
         "Medical Marijuana and Gun Rights",
         "Federal firearm consequences for cardholders, even where state law allows possession."),
        ("../expungement-lawyer-missouri.html",
         "Missouri Expungement Lawyer",
         "Full overview of Missouri expungement representation."),
    ],
    "dog-bite-claim-missouri.html": [
        ("dog-bite-strict-liability-missouri.html",
         "Missouri's Strict-Liability Dog Bite Statute",
         "Missouri abandoned the one-bite rule in 2009. Strict liability under RSMo §273.036."),
        ("slip-and-fall-claim-missouri.html",
         "Slip and Fall Claims in Missouri",
         "Premises liability, the three classes of visitor, and what evidence wins these cases."),
        ("first-insurance-offer-car-accident.html",
         "Why You Should Never Accept the First Insurance Offer",
         "How adjusters value claims and the tactics used to lowball settlements."),
        ("../personal-injury-lawyer-missouri.html",
         "Missouri Personal Injury Lawyer",
         "Full overview of Missouri personal injury representation."),
    ],
    "domestic-violence-charges-missouri.html": [
        ("missouri-castle-doctrine-self-defense.html",
         "The Castle Doctrine in Missouri",
         "When Missouri law allows the use of force — and deadly force — in self-defense."),
        ("medical-marijuana-and-gun-rights.html",
         "Medical Marijuana and Gun Rights",
         "Federal firearm consequences, even where state law allows possession."),
        ("criminal-record-impact-life-missouri.html",
         "How a Missouri Criminal Record Could Impact Your Life",
         "Employment, housing, licensing, federal benefits, firearm rights, immigration."),
        ("../criminal-defense-lawyer-missouri.html",
         "Missouri Criminal Defense Lawyer",
         "Full overview of Missouri criminal defense representation."),
    ],
    "driving-suspended-license-defenses-missouri.html": [
        ("running-red-light-guilty-plea-missouri.html",
         "Pleading Guilty to a Red Light in Missouri",
         "Points, multi-year insurance impact, license risk, CDL exposure — what really happens."),
        ("speeding-jail-time-missouri.html",
         "When Speeding Becomes Jail Time in Missouri",
         "Factors that escalate speeding violations into jail-eligible careless-and-imprudent charges."),
        ("15-days-missouri-dwi-license.html",
         "The 15 Days That Decide Your License",
         "The administrative hearing window — the deadline most people miss."),
        ("../license-restoration-missouri.html",
         "Missouri License Restoration",
         "Full overview of Missouri driver's-license restoration representation."),
    ],
    "drug-possession-defenses-missouri.html": [
        ("duid-in-missouri.html",
         "DUID in Missouri: Top Questions Answered",
         "DUID cases — different from alcohol DWI in critical ways."),
        ("medical-marijuana-and-gun-rights.html",
         "Medical Marijuana and Gun Rights",
         "Federal firearm consequences for cardholders, even where state law allows possession."),
        ("criminal-record-impact-life-missouri.html",
         "How a Missouri Criminal Record Could Impact Your Life",
         "Employment, housing, licensing, federal benefits, firearm rights, immigration."),
        ("../criminal-defense-lawyer-missouri.html",
         "Missouri Criminal Defense Lawyer",
         "Full overview of Missouri criminal defense representation."),
    ],
    "missouri-car-accident-settlement-value.html": [
        ("first-insurance-offer-car-accident.html",
         "Why You Should Never Accept the First Insurance Offer",
         "How adjusters value claims and the tactics used to lowball settlements."),
        ("medical-bills-after-car-accident-missouri.html",
         "Who Pays Your Medical Bills After a Missouri Car Accident?",
         "MedPay, health insurance, hospital liens under RSMo §430.225, and settlement allocation."),
        ("comparative-fault-missouri-injury-cases.html",
         "How Missouri's Pure Comparative Fault Rule Works",
         "A plaintiff 30% at fault on a $100,000 verdict still recovers $70,000. Here is how the math works."),
        ("../personal-injury-lawyer-missouri.html",
         "Missouri Personal Injury Lawyer",
         "Full overview of Missouri personal injury representation."),
    ],
    "missouri-workers-compensation-rights.html": [
        ("recover-without-destroying-workers-comp-case.html",
         "Recovering Without Destroying Your Workers' Comp Case",
         "The eight rules covering medical compliance, communication, and case value."),
        ("personal-injury-auto-accidents-missouri.html",
         "Auto Accidents and Personal Injury Liability",
         "How Missouri courts decide auto-accident liability — the four elements of negligence."),
        ("six-types-personal-injury-cases-missouri.html",
         "Six Common Types of Personal Injury Cases in Missouri",
         "Auto accidents, premises liability, workplace injuries, wrongful death, and more."),
        ("../workers-comp-lawyer-missouri.html",
         "Missouri Workers' Comp Lawyer",
         "Full overview of Missouri workers' compensation representation."),
    ],
    "motorcycle-accident-claims-missouri.html": [
        ("comparative-fault-missouri-injury-cases.html",
         "How Missouri's Pure Comparative Fault Rule Works",
         "How fault is apportioned, why partial fault still recovers, and what carriers actually pay."),
        ("first-insurance-offer-car-accident.html",
         "Why You Should Never Accept the First Insurance Offer",
         "How adjusters value claims and the tactics used to lowball settlements."),
        ("missouri-car-accident-settlement-value.html",
         "How Much Is Your Missouri Crash Case Worth?",
         "A working framework for estimating Missouri accident settlement value."),
        ("../personal-injury-lawyer-missouri.html",
         "Missouri Personal Injury Lawyer",
         "Full overview of Missouri personal injury representation."),
    ],
    "personal-injury-auto-accidents-missouri.html": [
        ("comparative-fault-missouri-injury-cases.html",
         "How Missouri's Pure Comparative Fault Rule Works",
         "How fault is apportioned, why partial fault still recovers, and what carriers actually pay."),
        ("missouri-car-accident-settlement-value.html",
         "How Much Is Your Missouri Car Accident Worth?",
         "A working framework for estimating Missouri car accident settlement value."),
        ("first-insurance-offer-car-accident.html",
         "Why You Should Never Accept the First Insurance Offer",
         "How adjusters value claims and the tactics used to lowball settlements."),
        ("../car-accident-lawyer-missouri.html",
         "Missouri Car Accident Lawyer",
         "Full overview of car-accident representation in Missouri."),
    ],
    "power-of-attorney-missouri.html": [
        ("missouri-power-of-attorney-types.html",
         "Types of Power of Attorney in Missouri",
         "Durable, springing, healthcare, and limited POA under the Uniform Power of Attorney Act."),
        ("will-vs-trust-missouri.html",
         "Will vs. Trust in Missouri",
         "Both keep your wishes in force. Only one keeps your family out of probate."),
        ("../estate-planning-lawyer-missouri.html",
         "Missouri Estate Planning Lawyer",
         "Full overview of Missouri estate-planning representation."),
    ],
    "recover-without-destroying-workers-comp-case.html": [
        ("missouri-workers-compensation-rights.html",
         "Missouri Workers' Compensation: Know Your Rights",
         "The eight rights every injured Missouri worker should know — deadlines, medical care, wage replacement."),
        ("six-types-personal-injury-cases-missouri.html",
         "Six Common Types of Personal Injury Cases",
         "Auto accidents, premises liability, workplace injuries, wrongful death, and more."),
        ("first-insurance-offer-car-accident.html",
         "Why You Should Never Accept the First Insurance Offer",
         "How adjusters value claims and the tactics used to lowball settlements."),
        ("../workers-comp-lawyer-missouri.html",
         "Missouri Workers' Comp Lawyer",
         "Full overview of Missouri workers' compensation representation."),
    ],
    "running-red-light-guilty-plea-missouri.html": [
        ("speeding-jail-time-missouri.html",
         "When Speeding Becomes Jail Time in Missouri",
         "Factors that escalate speeding violations into jail-eligible careless-and-imprudent charges."),
        ("driving-suspended-license-defenses-missouri.html",
         "Driving on a Suspended License in Missouri",
         "Four defenses to Missouri suspended-license charges."),
        ("criminal-record-impact-life-missouri.html",
         "How a Missouri Criminal Record Could Impact Your Life",
         "Employment, housing, licensing, federal benefits, firearm rights, immigration."),
        ("../traffic-ticket-lawyer-missouri.html",
         "Missouri Traffic Ticket Lawyer",
         "Full overview of Missouri traffic-ticket representation."),
    ],
    "six-types-personal-injury-cases-missouri.html": [
        ("personal-injury-auto-accidents-missouri.html",
         "Auto Accidents and Personal Injury Liability",
         "How Missouri courts decide auto-accident liability — the four elements of negligence."),
        ("slip-and-fall-claim-missouri.html",
         "Slip and Fall Claims in Missouri",
         "Premises liability, the three classes of visitor, and what evidence wins these cases."),
        ("missouri-workers-compensation-rights.html",
         "Missouri Workers' Compensation: Know Your Rights",
         "The eight rights every injured Missouri worker should know."),
        ("../personal-injury-lawyer-missouri.html",
         "Missouri Personal Injury Lawyer",
         "Full overview of Missouri personal injury representation."),
    ],
    "slip-and-fall-claim-missouri.html": [
        ("first-insurance-offer-car-accident.html",
         "Why You Should Never Accept the First Insurance Offer",
         "How adjusters value claims and the tactics used to lowball settlements."),
        ("comparative-fault-missouri-injury-cases.html",
         "How Missouri's Pure Comparative Fault Rule Works",
         "How fault is apportioned, why partial fault still recovers, and what carriers actually pay."),
        ("six-types-personal-injury-cases-missouri.html",
         "Six Common Types of Personal Injury Cases",
         "Auto accidents, premises liability, workplace injuries, wrongful death, and more."),
        ("../personal-injury-lawyer-missouri.html",
         "Missouri Personal Injury Lawyer",
         "Full overview of Missouri personal injury representation."),
    ],
    "speeding-jail-time-missouri.html": [
        ("running-red-light-guilty-plea-missouri.html",
         "Pleading Guilty to a Red Light in Missouri",
         "Points, multi-year insurance impact, license risk, CDL exposure — what really happens."),
        ("driving-suspended-license-defenses-missouri.html",
         "Driving on a Suspended License in Missouri",
         "Four defenses to Missouri suspended-license charges."),
        ("cdl-dwi-consequences-missouri.html",
         "CDL Holders and DWI in Missouri",
         "Why even an off-duty arrest can end a commercial driver's career."),
        ("../traffic-ticket-lawyer-missouri.html",
         "Missouri Traffic Ticket Lawyer",
         "Full overview of Missouri traffic-ticket representation."),
    ],
    "understanding-mistrials-criminal-court-missouri.html": [
        ("criminal-appeals-myths-missouri.html",
         "Common Myths About Criminal Appeals in Missouri",
         "The timeline, the standard of review, the difference between direct appeal and post-conviction."),
        ("court-appearance-tips-missouri.html",
         "Court Day Appearance Tips for Missouri Defendants",
         "Clothing, behavior, speech, and the small details that influence outcomes."),
        ("criminal-record-impact-life-missouri.html",
         "How a Missouri Criminal Record Could Impact Your Life",
         "Employment, housing, licensing, federal benefits, firearm rights, immigration."),
        ("../criminal-defense-lawyer-missouri.html",
         "Missouri Criminal Defense Lawyer",
         "Full overview of Missouri criminal defense representation."),
    ],
    "whiplash-soft-tissue-claim-missouri.html": [
        ("missouri-car-accident-settlement-value.html",
         "How Much Is Your Missouri Car Accident Worth?",
         "A working framework for estimating Missouri car accident settlement value."),
        ("first-insurance-offer-car-accident.html",
         "Why You Should Never Accept the First Insurance Offer",
         "How adjusters value claims and the tactics used to lowball settlements."),
        ("medical-bills-after-car-accident-missouri.html",
         "Who Pays Your Medical Bills After a Crash?",
         "MedPay, health insurance, hospital liens, and settlement allocation."),
        ("../personal-injury-lawyer-missouri.html",
         "Missouri Personal Injury Lawyer",
         "Full overview of Missouri personal injury representation."),
    ],
}

# ---------- HTML helpers -----------------------------------------------------

def build_article_foot(filename: str) -> str:
    cards = RELATED[filename]
    rows = []
    for href, ttl, desc in cards:
        rows.append(
            f'      <a class="related-card" href="{href}">\n'
            f'        <div class="ttl">{ttl}</div>\n'
            f'        <div class="desc">{desc}</div>\n'
            f'      </a>'
        )
    return (
        '<section class="article-foot">\n'
        '  <div class="container">\n'
        '    <h3>Related Reading</h3>\n'
        '    <div class="related-grid">\n'
        + '\n'.join(rows) + '\n'
        '    </div>\n'
        '    <div class="article-foot-back"><a href="../blog.html" class="btn-quiet">&larr; All articles</a></div>\n'
        '  </div>\n'
        '</section>\n'
    )


# Regex to match a section-dark block; uses non-greedy match
SECTION_DARK_RE = re.compile(
    r'\n?<section class="section dark">.*?</section>\n?',
    re.DOTALL,
)

# Match the FAQ-style section dark (contains "Frequently Asked" eyebrow)
def is_faq_section(block: str) -> bool:
    return 'Frequently Asked' in block or 'frequently asked' in block.lower()

# Match Related Reading section dark
def is_related_section(block: str) -> bool:
    return 'Related Reading' in block

# Extract Q/A pairs from a FAQ section-dark block.
# The pattern is: <h3>Question</h3><p>Answer</p>
FAQ_QA_RE = re.compile(
    r'<h3>(.*?)</h3>\s*<p>(.*?)</p>',
    re.DOTALL,
)

def faq_section_to_inprose(block: str) -> str:
    """Convert a section-dark FAQ block into in-prose <h2>+<h3>+<p> pairs.

    Output uses real HTML (no .speakable / .reveal classes — those were
    section-scoped scroll-animation hooks). Preserves AEO Q/A structure.
    """
    pairs = FAQ_QA_RE.findall(block)
    if not pairs:
        return ''
    out = ['<h2>Frequently asked questions</h2>']
    for q, a in pairs:
        q = q.strip()
        a = a.strip()
        out.append(f'<h3>{q}</h3>')
        out.append(f'<p>{a}</p>')
    return '\n\n'.join(out) + '\n'


# Match a duplicate inline-styled disclaimer paragraph
INLINE_DISC_P_RE = re.compile(
    r'\n?\s*<p style="font-family:var\(--mono\);font-size:13px;color:var\(--muted\);'
    r'margin-top:48px;padding-top:24px;border-top:1px solid var\(--rule\);'
    r'font-style:italic;">.*?</p>\s*\n?',
    re.DOTALL,
)

# Match the leftover "section-end" decoration paragraph (— END —)
SECTION_END_RE = re.compile(r'\n?\s*<p class="section-end">[^<]*</p>\s*\n?')


# Match the inline phone-link style we want to extract to a class
PHONE_INLINE_RE = re.compile(
    r'<a href="tel:3148319350" style="color:var\(--brass-d\);font-weight:600;">',
)


# ---------- Per-file transformation -----------------------------------------

def transform(path: Path) -> str:
    raw = path.read_text(encoding='utf-8')
    orig = raw

    # 1. Replace inline phone-link style with class
    raw = PHONE_INLINE_RE.sub(
        '<a href="tel:3148319350" class="t-brass-d t-bold">', raw)

    # 2. Remove inline-styled duplicate disclaimer (legacy) - the canonical
    #    <p class="article-disclaimer"> sits right below it.
    raw = INLINE_DISC_P_RE.sub('\n', raw)

    # 3. Find <main> content slice
    main_open_m = re.search(r'<main id="main">', raw)
    main_close_m = re.search(r'</main>', raw)
    if not (main_open_m and main_close_m):
        raise RuntimeError(f"no <main> in {path.name}")

    main_open = main_open_m.end()
    main_close = main_close_m.start()
    main_body = raw[main_open:main_close]

    # 4. Locate article-body
    artb_m = re.search(r'<article class="article-body">(.*?)</article>', main_body, re.DOTALL)
    if not artb_m:
        raise RuntimeError(f"no article-body in {path.name}")
    article_inner = artb_m.group(1)
    article_start = artb_m.start()
    article_end = artb_m.end()

    # 5. Find all section-dark blocks in main_body
    dark_blocks = list(SECTION_DARK_RE.finditer(main_body))

    faq_inprose = ''
    main_body_new = main_body

    # Separate FAQ-dark vs Related-dark
    for m in dark_blocks:
        block = m.group(0)
        if is_faq_section(block):
            # Convert to in-prose, then later inject into article body
            faq_inprose = faq_section_to_inprose(block)

    # 6. Remove ALL section dark blocks
    main_body_new = SECTION_DARK_RE.sub('\n', main_body)

    # 7. Re-locate article-body in the new main_body
    artb_m2 = re.search(r'<article class="article-body">(.*?)</article>', main_body_new, re.DOTALL)
    if not artb_m2:
        raise RuntimeError(f"article-body lost in {path.name}")
    inner2 = artb_m2.group(1)

    # 8. If we have FAQ in-prose to inject, place it BEFORE the article-disclaimer
    #    or BEFORE the section-end if disclaimer not present.
    if faq_inprose:
        disc_m = re.search(r'\s*<p class="article-disclaimer">', inner2)
        if disc_m:
            # insert right before the disclaimer paragraph
            inj_at = disc_m.start()
            new_inner = inner2[:inj_at] + '\n' + faq_inprose + inner2[inj_at:]
        else:
            # append before closing </article>
            new_inner = inner2.rstrip() + '\n\n' + faq_inprose + '\n'
        # Rebuild article-body
        new_article = (
            '<article class="article-body">' + new_inner + '</article>'
        )
        main_body_new = (main_body_new[:artb_m2.start()] + new_article
                         + main_body_new[artb_m2.end():])

    # 9. Strip section-end decorative paragraphs (they break flow)
    artb_m3 = re.search(r'<article class="article-body">(.*?)</article>', main_body_new, re.DOTALL)
    if artb_m3:
        inner3 = artb_m3.group(1)
        inner3_clean = SECTION_END_RE.sub('\n', inner3)
        if inner3_clean != inner3:
            new_article = '<article class="article-body">' + inner3_clean + '</article>'
            main_body_new = (main_body_new[:artb_m3.start()] + new_article
                             + main_body_new[artb_m3.end():])

    # 10. Add article-foot if missing, JUST BEFORE cta-section
    if 'class="article-foot"' not in main_body_new:
        if path.name in RELATED:
            foot_html = build_article_foot(path.name)
            # Insert before <section class="cta-section">
            cta_m = re.search(r'<section class="cta-section">', main_body_new)
            if not cta_m:
                raise RuntimeError(f"no cta-section in {path.name}")
            main_body_new = (
                main_body_new[:cta_m.start()]
                + foot_html + '\n'
                + main_body_new[cta_m.start():]
            )

    # 11. Splice main_body_new back into full document
    raw_new = raw[:main_open] + main_body_new + raw[main_close:]

    return raw_new


def main():
    targets = sorted(BLOG.glob('*.html'))
    changed = 0
    for f in targets:
        before = f.read_text(encoding='utf-8')
        after = transform(f)
        if after != before:
            safe_write(str(f), after, kind="html")
            changed += 1
            print(f"  wrote: {f.name}")
        else:
            pass
    print(f"\n{changed} files changed of {len(targets)}.")


if __name__ == '__main__':
    main()
