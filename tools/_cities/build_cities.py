#!/usr/bin/env python3
"""Generate 26 new city-level location pages using shared chrome from
brentwood-mo-attorney.html as the structural template. Per-city content is
unique and hand-written below.
"""
from __future__ import annotations
import os
import sys
import json

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from safe_write import safe_write  # noqa: E402

# ---------------------------------------------------------------- city data
# Each entry has every per-page text variant. No two openers are identical.

CITIES = [
    # ------------------------------------------------- NORTH ST. LOUIS COUNTY
    {
        "slug": "bellefontaine-neighbors",
        "name": "Bellefontaine Neighbors",
        "h1_a": "Just south of",
        "h1_b": "home.",
        "eyebrow": "Bellefontaine Neighbors · North County",
        "title_kicker": "Lindbergh &amp; Chambers",
        "meta_desc": "Attorney serving Bellefontaine Neighbors, MO. Estate planning for North County seniors, beneficiary deeds, traffic and injury work along Lindbergh and Chambers. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Bellefontaine Neighbors — a North County city of about 10,400 residents on Lindbergh just south of Florissant. Estate planning, probate, injury, traffic.",
        "tw_desc": "A Florissant attorney for Bellefontaine Neighbors — Lindbergh, Chambers, and the senior-heavy residential blocks south of the I-270 line.",
        "schema_area": "Bellefontaine Neighbors, Missouri",
        "trust_metric": ("MO", "State Bar Admissions"),
        "from_eyebrow": "From Bellefontaine Neighbors",
        "from_h2_a": "Five minutes north on",
        "from_h2_b": "U.S. 67.",
        "from_lead": "Bellefontaine Neighbors sits directly south of Florissant on the Lindbergh corridor. Our office is about five minutes up U.S. Highway 67. For most residents, that is the closest law office north of the city line.",
        "courts_lead": "Three courts decide Bellefontaine Neighbors matters &mdash; the city&rsquo;s own municipal bench plus the county Circuit and Probate divisions in Clayton.",
        "courts": [
            ("Municipal", "Bellefontaine Neighbors Municipal Court", "City Hall &middot; Bellefontaine Neighbors, MO 63137", "Ordinance violations, traffic citations from Lindbergh, Chambers, Bellefontaine Road, and the residential grid, plus minor misdemeanors and accident citations from inside city limits."),
            ("County Circuit", "St. Louis County Circuit Court", "105 South Central Avenue &middot; Clayton, MO 63105", "Felony filings, dissolution, contested civil matters, and probate. About twenty minutes south. Most Bellefontaine Neighbors estate and injury cases past the small-claims line route here."),
            ("Probate", "St. Louis County Probate Division", "105 South Central Avenue &middot; Clayton, MO 63105", "Estate administration, conservatorships, guardianships. Same Clayton building. Bellefontaine Neighbors generates a steady probate caseload because of the city&rsquo;s demographics."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Bellefontaine Neighbors work skews heavily toward estate planning and probate &mdash; the city&rsquo;s senior population is one of the highest concentrations in North County &mdash; with steady traffic, injury, and the routine criminal-defense work the residential grid generates.",
        "practice_lead_order": "senior",
        "local_eyebrow": "The Senior-Heavy Grid",
        "local_h2_a": "Why estate planning",
        "local_h2_b": "leads the docket.",
        "local_paragraphs": [
            "Bellefontaine Neighbors is a city of about 10,400 residents, and a large share of them are at the age where the questions about wills, trusts, beneficiary deeds, durable powers of attorney, and the orderly transfer of a paid-off home become urgent rather than theoretical. The phone calls we get from this city skew accordingly. Many of them open with a recent doctor visit, a recent diagnosis, or the realization that the spouse who handled the paperwork is no longer able to.",
            "Missouri&rsquo;s beneficiary-deed statute &mdash; RSMo &sect;461.025 &mdash; is one of the more useful planning tools for a working family whose largest asset is the house itself. A properly drafted beneficiary deed keeps the property out of probate and transfers it to named beneficiaries on death. Many Bellefontaine Neighbors estate calls end with a beneficiary deed plus a short will plus durable powers of attorney for finances and healthcare. That is the standard package for a North County retiree who owns one home and wants to keep things simple.",
            "We do, of course, also handle the traffic, injury, and criminal-defense matters that come out of any city &mdash; the Lindbergh and Chambers corridors generate their share of rear-end collisions, careless-driving citations, and the occasional DWI &mdash; but the through-line for Bellefontaine Neighbors is the estate work, and the courthouse the city&rsquo;s probate cases ultimately land in is the same St. Louis County Probate Division in Clayton we appear in regularly.",
            "Opening questions for a Bellefontaine Neighbors estate call: whether the home is in one name or two, whether anyone has already started using a power of attorney, whether there are out-of-state children, and whether the family has been told a trust is required (it usually is not). English or Spanish &middot; Hablamos espa&ntilde;ol.",
        ],
        "pull_quote": "For most Bellefontaine Neighbors families, the right plan is the smallest one that works &mdash; a beneficiary deed, a short will, and the two powers of attorney. That is the package, not a trust.",
        "cta_eb": "Bellefontaine Neighbors &middot; Free Consultation",
        "cta_h_a": "Counsel five minutes",
        "cta_h_b": "north of home.",
    },
    {
        "slug": "jennings",
        "name": "Jennings",
        "h1_a": "Between Ferguson",
        "h1_b": "and the city line.",
        "eyebrow": "Jennings · North County",
        "title_kicker": "West Florissant &amp; the I-70 Line",
        "meta_desc": "Attorney serving Jennings, MO. Traffic, criminal defense, injury, and estate planning for a North County city between Ferguson and St. Louis City. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Jennings — a North County city of about 14,500 residents wedged between Ferguson and the City of St. Louis. Heavy traffic and criminal docket; estate planning steady.",
        "tw_desc": "A Florissant attorney for Jennings — West Florissant, the I-70 line, and the municipal court volume that comes with the geography.",
        "schema_area": "Jennings, Missouri",
        "trust_metric": ("MO", "State Bar Admissions"),
        "from_eyebrow": "From Jennings",
        "from_h2_a": "Ten minutes north,",
        "from_h2_b": "up Lindbergh.",
        "from_lead": "Jennings sits along West Florissant and the I-70 frontage between Ferguson and the City of St. Louis. Our Florissant office is about ten minutes north up U.S. Highway 67 / Lindbergh.",
        "courts_lead": "Three courts decide Jennings matters &mdash; the city&rsquo;s municipal bench, the county Circuit in Clayton, and the Probate Division in the same building.",
        "courts": [
            ("Municipal", "Jennings Municipal Court", "City Hall &middot; Jennings, MO 63136", "Ordinance violations, the substantial traffic citation volume from West Florissant Avenue and the I-70 frontage, and the routine misdemeanors that come with the population density inside city limits."),
            ("County Circuit", "St. Louis County Circuit Court", "105 South Central Avenue &middot; Clayton, MO 63105", "Felony charges, dissolution, contested civil matters, and probate. About fifteen minutes south. Jennings felony filings and injury cases past the municipal limit route here."),
            ("Probate", "St. Louis County Probate Division", "105 South Central Avenue &middot; Clayton, MO 63105", "Estate administration, conservatorships, guardianships. Same Clayton building as the Circuit Court."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Jennings work leans toward criminal defense, DWI, and traffic &mdash; the city&rsquo;s population density and proximity to the I-70 corridor produce a heavy municipal-court docket &mdash; with steady personal-injury and workers&rsquo; comp matters alongside.",
        "practice_lead_order": "criminal",
        "local_eyebrow": "The Municipal Court Volume",
        "local_h2_a": "Why Jennings calls",
        "local_h2_b": "come in fast.",
        "local_paragraphs": [
            "Jennings is a city of about 14,500 residents packed into roughly four square miles between Ferguson, Pine Lawn, and the City of St. Louis. The arithmetic of that density &mdash; combined with the I-70 frontage and West Florissant Avenue as the primary commercial spine &mdash; produces a steady stream of traffic citations, suspended-license cases, and the routine misdemeanor and DWI work that a dense urban-edge municipal court handles.",
            "Many of the calls we field from Jennings are about a court date that is days away rather than weeks. We are used to that timeline. The first phone call usually establishes the citation type, the court date, the prior driving history, and whether the client&rsquo;s license is currently valid; the answer determines whether the priority is a continuance, an entry of appearance, or an immediate hardship petition.",
            "The injury work from Jennings is what one would expect of a city threaded by the I-70 corridor: rear-end collisions on the frontage, intersection cases on West Florissant and Jennings Station Road, and the occasional pedestrian case. Hablamos espa&ntilde;ol &mdash; the population is diverse and a meaningful share of Jennings residents are more comfortable in Spanish for the first conversation.",
            "Estate planning and probate also come up, especially for families with a long-standing Jennings home and out-of-state heirs. We treat that the same way we treat the Bellefontaine Neighbors estate work: keep the plan as small as it can be, use the beneficiary-deed statute (RSMo &sect;461.025) where appropriate, and avoid the trust pitch when a trust is not actually needed.",
        ],
        "pull_quote": "Most Jennings calls are about a court date that is days away, not weeks. We know how to triage that &mdash; continuance, appearance, or hardship petition &mdash; on the first call.",
        "cta_eb": "Jennings &middot; Free Consultation",
        "cta_h_a": "Counsel that knows",
        "cta_h_b": "the docket.",
    },
    {
        "slug": "dellwood",
        "name": "Dellwood",
        "h1_a": "Right next to",
        "h1_b": "Ferguson.",
        "eyebrow": "Dellwood · North County",
        "title_kicker": "Chambers Road Corridor",
        "meta_desc": "Attorney serving Dellwood, MO. Traffic, criminal defense, injury, and estate planning for a North County city adjacent to Ferguson. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Dellwood — a small North County city of about 5,000 residents directly adjacent to Ferguson, along the Chambers Road corridor.",
        "tw_desc": "A Florissant attorney for Dellwood — Chambers Road, the West Florissant edge, and the working-family caseload that comes with both.",
        "schema_area": "Dellwood, Missouri",
        "trust_metric": ("MO", "State Bar Admissions"),
        "from_eyebrow": "From Dellwood",
        "from_h2_a": "Eight minutes north,",
        "from_h2_b": "up Chambers.",
        "from_lead": "Dellwood is one of the closer North County cities we serve. From Chambers Road our office is about eight minutes north, and the route is direct.",
        "courts_lead": "Three courts decide Dellwood matters &mdash; the city&rsquo;s municipal bench, the county Circuit in Clayton, and the Probate Division in the same building.",
        "courts": [
            ("Municipal", "Dellwood Municipal Court", "City Hall &middot; Dellwood, MO 63136", "Ordinance violations, traffic citations from Chambers Road and West Florissant Avenue within city limits, and minor misdemeanors."),
            ("County Circuit", "St. Louis County Circuit Court", "105 South Central Avenue &middot; Clayton, MO 63105", "Dellwood felony charges, dissolution, contested civil matters, and probate. About fifteen minutes south."),
            ("Probate", "St. Louis County Probate Division", "105 South Central Avenue &middot; Clayton, MO 63105", "Estate administration, conservatorships, guardianships. Same Clayton building."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Dellwood work is a fairly even split between traffic and criminal defense from the Chambers Road corridor, personal-injury claims from the same intersections, and the routine estate planning, workers&rsquo; comp, and expungement work the residential blocks generate.",
        "practice_lead_order": "criminal",
        "local_eyebrow": "Small City, Real Caseload",
        "local_h2_a": "Why Dellwood",
        "local_h2_b": "is in our regular rotation.",
        "local_paragraphs": [
            "Dellwood is a small city &mdash; about 5,000 residents inside roughly one square mile &mdash; but it sits on the Chambers Road corridor between Ferguson and Florissant, and the geography keeps the caseload steady. Most of the call volume from Dellwood is some combination of traffic, injury from the same intersections, and the workers&rsquo; comp and expungement work that working families need.",
            "We see the same patterns repeat: a careless-and-imprudent citation that needs to stay off the record because of a CDL or a future employer; a rear-end collision on Chambers Road that involves three vehicles and an open question about which insurance carrier is primary; an expungement petition for an old misdemeanor that is now blocking a job offer. None of these matters are exotic, and that is the point &mdash; they are the routine work of a North County practice, and we have been doing them out of the Florissant office for forty-nine years.",
            "Estate planning from Dellwood follows the same template we use across North County: the smallest plan that actually works. For most of our Dellwood clients that means a will, two powers of attorney, and where the home is the largest asset, a beneficiary deed under RSMo &sect;461.025. Trusts make sense for some families but most of the time they are oversold.",
        ],
        "pull_quote": "Most Dellwood matters are the routine of a North County practice. We handle them the same way we have for forty-nine years &mdash; out of the Florissant office, one phone call at a time.",
        "cta_eb": "Dellwood &middot; Free Consultation",
        "cta_h_a": "Eight minutes",
        "cta_h_b": "and a phone call.",
    },
    {
        "slug": "normandy",
        "name": "Normandy",
        "h1_a": "The Wellston edge,",
        "h1_b": "due south.",
        "eyebrow": "Normandy · North County",
        "title_kicker": "Natural Bridge &amp; the UMSL edge",
        "meta_desc": "Attorney serving Normandy, MO. Traffic, criminal defense, injury, expungement, and estate work for a North County city along Natural Bridge near UMSL. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Normandy — a small North County city along Natural Bridge Road near the University of Missouri-St. Louis campus.",
        "tw_desc": "A Florissant attorney for Normandy — Natural Bridge Road, the UMSL edge, and the campus-adjacent caseload.",
        "schema_area": "Normandy, Missouri",
        "trust_metric": ("MO", "State Bar Admissions"),
        "from_eyebrow": "From Normandy",
        "from_h2_a": "Fifteen minutes north,",
        "from_h2_b": "via I-170.",
        "from_lead": "From the Natural Bridge corridor our Florissant office is about fifteen minutes north on I-170. Many Normandy clients are first-time defendants or recent graduates &mdash; both groups benefit from an in-person sit-down rather than a fully remote intake.",
        "courts_lead": "Three courts decide Normandy matters &mdash; the city&rsquo;s small municipal court, the county Circuit in Clayton, and the Probate Division in the same building.",
        "courts": [
            ("Municipal", "Normandy Municipal Court", "City Hall &middot; Normandy, MO 63121", "Ordinance violations, traffic citations from Natural Bridge Road and the residential grid, and the occasional minor misdemeanor."),
            ("County Circuit", "St. Louis County Circuit Court", "105 South Central Avenue &middot; Clayton, MO 63105", "Normandy felony charges, dissolution, contested civil matters, and probate. About ten minutes south."),
            ("Probate", "St. Louis County Probate Division", "105 South Central Avenue &middot; Clayton, MO 63105", "Estate administration, conservatorships, guardianships. Same Clayton building."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Normandy work is heavy on traffic, criminal defense, DWI, and expungement &mdash; partly the campus-adjacent demographic, partly the Natural Bridge corridor &mdash; with personal-injury cases from the same corridor and the routine estate work the residential blocks generate.",
        "practice_lead_order": "criminal",
        "local_eyebrow": "Near UMSL",
        "local_h2_a": "First offenders and",
        "local_h2_b": "old records.",
        "local_paragraphs": [
            "Normandy is a small city of about 5,000 residents adjacent to the University of Missouri-St. Louis campus along Natural Bridge Road. Two phone-call patterns dominate. The first is the first-time misdemeanor or DWI &mdash; the client who has never been in a courtroom and is more anxious about the long-term record than about the fine. The second is the older misdemeanor or felony that is now blocking a job, a license, or a housing application.",
            "For the first category, the priority is keeping the matter off the record where possible &mdash; a suspended imposition of sentence under RSMo &sect;557.011, a diversion program, or a negotiated reduction to an ordinance &mdash; because a conviction at twenty can echo for decades. For the second category, the work is an expungement petition under RSMo &sect;610.140, which has been substantially expanded since 2018 and now covers a much broader list of offenses than most people realize.",
            "The injury work from the Natural Bridge corridor is what one would expect of a multi-lane arterial with a heavy commuter flow: rear-end collisions, sideswipes from lane changes, and pedestrian incidents near the campus. We handle the injury cases on contingency &mdash; no fee unless we recover.",
            "Normandy estate planning runs lighter than the seniors-heavy cities to the north, but the working families we see still benefit from a small, durable plan: a will, the two powers of attorney, and where there is a home, a beneficiary deed.",
        ],
        "pull_quote": "For a Normandy first offender at twenty or twenty-one, the question is not the fine. The question is what this looks like on a background check at thirty-five. The right disposition answers that.",
        "cta_eb": "Normandy &middot; Free Consultation",
        "cta_h_a": "First offender,",
        "cta_h_b": "or first offense erased.",
    },
    {
        "slug": "pine-lawn",
        "name": "Pine Lawn",
        "h1_a": "Smaller city,",
        "h1_b": "bigger docket.",
        "eyebrow": "Pine Lawn · North County",
        "title_kicker": "Natural Bridge / Page corridor",
        "meta_desc": "Attorney serving Pine Lawn, MO. Traffic, criminal defense, expungement, and injury work for a small North County city with a busy municipal court. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Pine Lawn — a small North County city along the Natural Bridge / Page corridor known for a busy municipal docket relative to its size.",
        "tw_desc": "A Florissant attorney for Pine Lawn — the small footprint, the busy docket, and the routine North County criminal and traffic work.",
        "schema_area": "Pine Lawn, Missouri",
        "trust_metric": ("MO", "State Bar Admissions"),
        "from_eyebrow": "From Pine Lawn",
        "from_h2_a": "Fifteen minutes,",
        "from_h2_b": "up Lindbergh.",
        "from_lead": "Pine Lawn is about fifteen minutes south of our Florissant office. For most of the work that brings clients to us, the first conversation is on the phone &mdash; with a follow-up at the office if it makes sense.",
        "courts_lead": "Three courts decide Pine Lawn matters &mdash; the city&rsquo;s municipal bench, the county Circuit, and the Probate Division.",
        "courts": [
            ("Municipal", "Pine Lawn Municipal Court", "City Hall &middot; Pine Lawn, MO 63121", "Ordinance violations, traffic citations, and the routine misdemeanor caseload. Pine Lawn has historically run a busy municipal docket relative to its population."),
            ("County Circuit", "St. Louis County Circuit Court", "105 South Central Avenue &middot; Clayton, MO 63105", "Pine Lawn felony charges, dissolution, contested civil matters, and probate. About ten minutes south."),
            ("Probate", "St. Louis County Probate Division", "105 South Central Avenue &middot; Clayton, MO 63105", "Estate administration, conservatorships, guardianships. Same Clayton building."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Pine Lawn work skews heavily toward traffic, suspended license, and the routine misdemeanor caseload &mdash; the municipal court&rsquo;s volume relative to the city&rsquo;s size is well known &mdash; with expungement and injury work alongside.",
        "practice_lead_order": "criminal",
        "local_eyebrow": "Volume Relative to Size",
        "local_h2_a": "Why a small city",
        "local_h2_b": "produces big call volume.",
        "local_paragraphs": [
            "Pine Lawn is a city of about 3,200 residents, but its municipal docket has historically run hot relative to that population. The mix of arterial roads &mdash; Natural Bridge and Page Avenue both edge the city &mdash; combined with the density of the residential grid produces a steady citation stream. Most of the calls we field from Pine Lawn are about a near-term court date.",
            "The priority for most Pine Lawn calls is the same triage we run for Jennings: identify the citation type, identify the prior driving record, identify whether the license is currently valid, and decide whether the next step is a continuance, an entry of appearance, or an immediate hardship-license petition. The aim is to keep points off, keep the license valid, and where possible keep the matter from generating a conviction on the record.",
            "Expungement under RSMo &sect;610.140 is a frequent topic. The 2018 statutory expansion broadened the list of expungeable offenses considerably, but the waiting periods, lifetime caps, and the offenses that remain permanently barred all matter. We work through eligibility on the first call and tell clients directly what the answer is.",
            "The injury work from Pine Lawn is a smaller share of the caseload but follows the predictable pattern of the arterials: rear-end collisions, sideswipes, and pedestrian incidents. No fee unless we recover.",
        ],
        "pull_quote": "Pine Lawn is small in population, not in docket volume. The triage is the same every time &mdash; identify the citation, identify the license status, decide the next step.",
        "cta_eb": "Pine Lawn &middot; Free Consultation",
        "cta_h_a": "Counsel for",
        "cta_h_b": "the small-city docket.",
    },
    {
        "slug": "riverview",
        "name": "Riverview",
        "h1_a": "The riverfront,",
        "h1_b": "due south.",
        "eyebrow": "Riverview · North County",
        "title_kicker": "Riverview Boulevard",
        "meta_desc": "Attorney serving Riverview, MO. Estate planning, beneficiary deeds, traffic, and injury work for a small riverfront city south of Bellefontaine Neighbors. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Riverview — a North County riverfront city of about 3,000 residents directly south of Bellefontaine Neighbors.",
        "tw_desc": "A Florissant attorney for Riverview — the Mississippi riverfront edge of North County and the long-tenure homeowner caseload.",
        "schema_area": "Riverview, Missouri",
        "trust_metric": ("MO", "State Bar Admissions"),
        "from_eyebrow": "From Riverview",
        "from_h2_a": "Ten minutes north,",
        "from_h2_b": "up Lindbergh.",
        "from_lead": "Riverview is about ten minutes south of our Florissant office &mdash; up the Lindbergh corridor and east toward the river. We handle most Riverview signings either at our office or, for older clients, at home.",
        "courts_lead": "Three courts decide Riverview matters &mdash; the city&rsquo;s municipal bench, the county Circuit, and the Probate Division.",
        "courts": [
            ("Municipal", "Riverview Municipal Court", "City Hall &middot; Riverview, MO 63137", "Ordinance violations, traffic citations from Riverview Boulevard and the surrounding grid, and the occasional minor misdemeanor inside city limits."),
            ("County Circuit", "St. Louis County Circuit Court", "105 South Central Avenue &middot; Clayton, MO 63105", "Riverview felony charges, dissolution, contested civil matters, and probate. About twenty minutes south."),
            ("Probate", "St. Louis County Probate Division", "105 South Central Avenue &middot; Clayton, MO 63105", "Estate administration, conservatorships, guardianships. Same Clayton building."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Riverview work skews toward estate planning, probate, and the routine traffic and injury work the residential grid generates &mdash; the city&rsquo;s tenure profile is heavy on long-time homeowners and surviving spouses.",
        "practice_lead_order": "senior",
        "local_eyebrow": "Long-Tenure Homeowners",
        "local_h2_a": "Estate work,",
        "local_h2_b": "front and center.",
        "local_paragraphs": [
            "Riverview is a small city of about 3,000 residents along the Mississippi riverfront immediately south of Bellefontaine Neighbors. The tenure profile is heavy on long-time homeowners &mdash; people who bought in the 1970s or 1980s, paid off the mortgage long ago, and are now in the phase of life where the estate plan matters more than anything else.",
            "Most of the Riverview estate calls we get involve a single-home, multi-child situation where the house is the main asset and the goal is to keep the home out of probate court and into the hands of the named beneficiaries cleanly. The beneficiary deed under RSMo &sect;461.025 is the workhorse tool. We pair it with a short will, durable powers of attorney for finances and healthcare, and an explicit conversation about who is going to be the executor and who is going to handle the day-to-day finances if the surviving parent becomes incapacitated.",
            "We also see the routine traffic and injury work the city generates &mdash; Riverview Boulevard is a busy arterial &mdash; but the through-line for Riverview is the estate planning. For older clients who have a hard time driving up to the office, we are happy to do the signing at home.",
        ],
        "pull_quote": "Most Riverview matters are some version of the same question: how do we keep the house out of probate court and into the hands of the children. The beneficiary deed answers most of it.",
        "cta_eb": "Riverview &middot; Free Consultation",
        "cta_h_a": "Keep the house",
        "cta_h_b": "out of probate.",
    },
    {
        "slug": "moline-acres",
        "name": "Moline Acres",
        "h1_a": "Tight-knit,",
        "h1_b": "tight-radius.",
        "eyebrow": "Moline Acres · North County",
        "title_kicker": "Chambers / Lewis &amp; Clark edge",
        "meta_desc": "Attorney serving Moline Acres, MO. Traffic, criminal defense, injury, and estate planning for a small North County city in the Chambers / Lewis &amp; Clark area. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Moline Acres — a small, tightly-knit North County city of about 2,300 residents north of Jennings along the Chambers / Lewis &amp; Clark edge.",
        "tw_desc": "A Florissant attorney for Moline Acres — the small footprint, the tight-knit grid, and the routine North County caseload.",
        "schema_area": "Moline Acres, Missouri",
        "trust_metric": ("MO", "State Bar Admissions"),
        "from_eyebrow": "From Moline Acres",
        "from_h2_a": "Seven minutes",
        "from_h2_b": "up the road.",
        "from_lead": "Moline Acres is one of the closest North County cities to our Florissant office &mdash; about seven minutes up the Lewis &amp; Clark / Chambers corridor.",
        "courts_lead": "Three courts decide Moline Acres matters &mdash; the city&rsquo;s small municipal bench, the county Circuit in Clayton, and the Probate Division.",
        "courts": [
            ("Municipal", "Moline Acres Municipal Court", "City Hall &middot; Moline Acres, MO 63136", "Ordinance violations, traffic citations from the Chambers Road and Lewis &amp; Clark Boulevard frontage, and the routine misdemeanors inside city limits."),
            ("County Circuit", "St. Louis County Circuit Court", "105 South Central Avenue &middot; Clayton, MO 63105", "Moline Acres felony charges, dissolution, contested civil matters, and probate. About fifteen minutes south."),
            ("Probate", "St. Louis County Probate Division", "105 South Central Avenue &middot; Clayton, MO 63105", "Estate administration, conservatorships, guardianships. Same Clayton building."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Moline Acres work is roughly evenly split &mdash; traffic and minor criminal from the city&rsquo;s arterial edges, personal-injury claims from the same corridors, and the routine estate planning, expungement, and workers&rsquo; comp work the residential blocks generate.",
        "practice_lead_order": "mixed",
        "local_eyebrow": "Compact &amp; Routine",
        "local_h2_a": "Small footprint,",
        "local_h2_b": "ordinary caseload.",
        "local_paragraphs": [
            "Moline Acres is about 2,300 residents in a tight little grid north of Jennings, bordered by the Chambers and Lewis &amp; Clark corridors. It is a quiet residential city, and the call mix reflects that &mdash; mostly traffic citations from the arterials, the occasional misdemeanor, the routine injury claim, and a steady drip of estate planning work as longtime homeowners get to the age where the question becomes pressing.",
            "We treat Moline Acres the same way we treat the rest of close-in North County. Routine work, done at a small-firm pace, by attorneys who know which clerk to call and how the local docket actually runs. The municipal court&rsquo;s volume is modest, and the case-by-case handling is what makes the difference rather than any unique procedural quirk.",
            "On the estate side, the standard package for a Moline Acres family with one home and adult children is a beneficiary deed (RSMo &sect;461.025), a short will, and the two durable powers of attorney for finances and healthcare. A trust is not usually necessary; we say so directly when it isn&rsquo;t.",
        ],
        "pull_quote": "Moline Acres is the kind of close-knit North County city where everyone knows everyone, and the work we get reflects that &mdash; routine, working-family matters, handled by name.",
        "cta_eb": "Moline Acres &middot; Free Consultation",
        "cta_h_a": "Seven minutes,",
        "cta_h_b": "same firm.",
    },
    {
        "slug": "country-club-hills",
        "name": "Country Club Hills",
        "h1_a": "Small enclave,",
        "h1_b": "real cases.",
        "eyebrow": "Country Club Hills · North County",
        "title_kicker": "West Florissant edge",
        "meta_desc": "Attorney serving Country Club Hills, MO. Traffic, criminal defense, expungement, and injury work for a small enclave city in North County. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Country Club Hills — a small enclave city in North County along the West Florissant edge.",
        "tw_desc": "A Florissant attorney for Country Club Hills — the small enclave, the routine North County docket, the case-by-case handling.",
        "schema_area": "Country Club Hills, Missouri",
        "trust_metric": ("MO", "State Bar Admissions"),
        "from_eyebrow": "From Country Club Hills",
        "from_h2_a": "Ten minutes,",
        "from_h2_b": "via West Florissant.",
        "from_lead": "Country Club Hills is about ten minutes south of our Florissant office along the West Florissant corridor.",
        "courts_lead": "Three courts decide Country Club Hills matters &mdash; the city&rsquo;s municipal bench, the county Circuit, and the Probate Division.",
        "courts": [
            ("Municipal", "Country Club Hills Municipal Court", "City Hall &middot; Country Club Hills, MO 63136", "Ordinance violations, traffic citations from the West Florissant frontage and the surrounding grid, and the routine misdemeanors inside city limits."),
            ("County Circuit", "St. Louis County Circuit Court", "105 South Central Avenue &middot; Clayton, MO 63105", "Country Club Hills felony charges, dissolution, contested civil matters, and probate. About fifteen minutes south."),
            ("Probate", "St. Louis County Probate Division", "105 South Central Avenue &middot; Clayton, MO 63105", "Estate administration, conservatorships, guardianships. Same Clayton building."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Country Club Hills work leans toward traffic and criminal defense from the West Florissant corridor, with the routine expungement, injury, and estate planning work that any North County residential city generates.",
        "practice_lead_order": "criminal",
        "local_eyebrow": "Routine Done Right",
        "local_h2_a": "Enclave city,",
        "local_h2_b": "ordinary docket.",
        "local_paragraphs": [
            "Country Club Hills is a small enclave city along the West Florissant corridor. The caseload is what one would expect of a residential North County municipality with an arterial running through it &mdash; traffic citations, suspended license cases, the occasional misdemeanor, and a routine personal-injury and estate-planning workload.",
            "Most of our Country Club Hills calls are some version of the same question that drives a lot of our North County practice: how do I keep this from becoming a permanent problem? For a young driver, that question is about points, license status, and convictions that stick to a record. For an older client, that question is about the home and how to keep it out of probate court. The answers are different but the underlying discipline &mdash; small steps, taken at the right time, by an attorney who has done it before &mdash; is the same.",
            "We handle the routine work the same way we handle the difficult work: case by case, with the actual answer rather than the marketed one. If a client does not need a trust, we say so. If a citation can be reduced cleanly, we negotiate the reduction. If a record can be expunged, we file the petition.",
        ],
        "pull_quote": "Country Club Hills is small. The cases are not exotic. The discipline that wins them is the same one that wins anywhere &mdash; small steps, at the right time, by name.",
        "cta_eb": "Country Club Hills &middot; Free Consultation",
        "cta_h_a": "Small city,",
        "cta_h_b": "serious counsel.",
    },
    # -------------------------------------------------- MID ST. LOUIS COUNTY
    {
        "slug": "olivette",
        "name": "Olivette",
        "h1_a": "Olive Boulevard,",
        "h1_b": "city limits.",
        "eyebrow": "Olivette · Mid-County",
        "title_kicker": "Olive Boulevard &amp; I-170",
        "meta_desc": "Attorney serving Olivette, MO. Personal injury, traffic, estate planning, and family-side matters for a mid-county city along the Olive Boulevard corridor. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Olivette — a mid-county city of about 8,000 residents along Olive Boulevard and the I-170 corridor near University City.",
        "tw_desc": "A Florissant attorney for Olivette — Olive Boulevard, the I-170 corridor, and the middle-class residential caseload that comes with both.",
        "schema_area": "Olivette, Missouri",
        "trust_metric": ("MO", "State Bar Admissions"),
        "from_eyebrow": "From Olivette",
        "from_h2_a": "Twelve minutes,",
        "from_h2_b": "up I-170.",
        "from_lead": "From Olivette our office is about twelve minutes north on I-170. Many Olivette clients prefer to come up for the in-person consult rather than handle everything by phone.",
        "courts_lead": "Three courts decide Olivette matters &mdash; the city&rsquo;s municipal bench, the county Circuit in Clayton, and the Probate Division in the same building.",
        "courts": [
            ("Municipal", "Olivette Municipal Court", "City Hall &middot; Olivette, MO 63132", "Ordinance violations, traffic citations from the Olive Boulevard, Price Road, and I-170 frontage, and minor misdemeanors inside city limits."),
            ("County Circuit", "St. Louis County Circuit Court", "105 South Central Avenue &middot; Clayton, MO 63105", "Olivette felony charges, dissolution, contested civil matters, and probate. About eight minutes south on I-170."),
            ("Probate", "St. Louis County Probate Division", "105 South Central Avenue &middot; Clayton, MO 63105", "Estate administration, conservatorships, guardianships. Same Clayton building."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Olivette work covers the routine middle-class mix &mdash; personal injury from the Olive Boulevard corridor, traffic and DWI from the same corridor, and steady estate planning for a residential city with a stable homeowner base.",
        "practice_lead_order": "mixed",
        "local_eyebrow": "Olive Boulevard",
        "local_h2_a": "Middle-class mix,",
        "local_h2_b": "middle-class docket.",
        "local_paragraphs": [
            "Olivette is a city of about 8,000 residents along Olive Boulevard and the I-170 corridor, bordered by University City to the south and Creve Coeur to the west. The demographic profile is middle to upper-middle class, the tenure is stable, and the call mix is exactly what one would expect: routine personal-injury cases from the corridors, traffic citations from the same corridors, and a steady estate-planning workload that increasingly leans on revocable living trusts rather than the smaller beneficiary-deed plans that work in North County.",
            "The estate work in Olivette is meaningfully different from the estate work fifteen miles north. The asset bases are larger, the planning windows are longer, and the trust option starts to make sense for more clients &mdash; not because a trust is universally better, but because the underlying facts (multi-account brokerage portfolios, second homes, more complex beneficiary arrangements) sometimes outgrow what a simple will plus beneficiary deed can do. We do the analysis on the first call.",
            "The Olive Boulevard injury work follows the predictable patterns of a busy commercial corridor: rear-end collisions, left-turn intersection cases, parking-lot incidents at the retail concentrations. The cases that get contested are usually the ones where lane discipline, signal timing, or the driver&rsquo;s phone usage is in dispute &mdash; the kinds of cases where the police report alone does not settle the question.",
        ],
        "pull_quote": "The Olivette estate work is meaningfully different from the North County estate work. Larger asset bases, longer planning windows, and the trust option starts to earn its keep.",
        "cta_eb": "Olivette &middot; Free Consultation",
        "cta_h_a": "Counsel for",
        "cta_h_b": "the corridor.",
    },
    {
        "slug": "frontenac",
        "name": "Frontenac",
        "h1_a": "High-asset planning,",
        "h1_b": "done quietly.",
        "eyebrow": "Frontenac · Mid-County",
        "title_kicker": "Lindbergh &amp; Clayton Road",
        "meta_desc": "Attorney serving Frontenac, MO. High-asset estate planning, trust structures, probate, and the routine matters of an affluent mid-county city. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Frontenac — an affluent mid-county city of about 3,500 residents along Lindbergh and Clayton Road, just west of Ladue.",
        "tw_desc": "A Florissant attorney for Frontenac — the affluent enclave, the high-asset estate planning, the discreet, no-pitch approach.",
        "schema_area": "Frontenac, Missouri",
        "trust_metric": ("MO", "State Bar Admissions"),
        "from_eyebrow": "From Frontenac",
        "from_h2_a": "Eighteen minutes,",
        "from_h2_b": "via I-170.",
        "from_lead": "From Frontenac our office is about eighteen minutes north on I-170. Many Frontenac signings happen at home or at the office; both work.",
        "courts_lead": "Three courts decide Frontenac matters &mdash; the city&rsquo;s municipal bench, the county Circuit in Clayton, and the Probate Division.",
        "courts": [
            ("Municipal", "Frontenac Municipal Court", "City Hall &middot; Frontenac, MO 63131", "Ordinance violations, traffic citations from Lindbergh Boulevard and Clayton Road, and the minor misdemeanors that come with an affluent residential city."),
            ("County Circuit", "St. Louis County Circuit Court", "105 South Central Avenue &middot; Clayton, MO 63105", "Frontenac felony charges, dissolution, contested civil matters, and probate. About ten minutes north."),
            ("Probate", "St. Louis County Probate Division", "105 South Central Avenue &middot; Clayton, MO 63105", "Estate administration, conservatorships, guardianships. Same Clayton building. Frontenac files end up here when the planning was not done in advance."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Frontenac work is dominated by estate planning at the high-asset end of the spectrum &mdash; revocable living trusts, more complex beneficiary structures, durable powers of attorney with specific authorities, and the careful probate-avoidance work that an affluent residential city requires.",
        "practice_lead_order": "senior",
        "local_eyebrow": "High-Asset, Quiet",
        "local_h2_a": "Planning that",
        "local_h2_b": "earns its keep.",
        "local_paragraphs": [
            "Frontenac is one of the affluent mid-county cities &mdash; about 3,500 residents on the I-170 corridor between Ladue and Town &amp; Country, with substantial residential lots and an asset profile to match. For a Frontenac household, the estate plan is no longer a single will plus a beneficiary deed; it is usually a revocable living trust, retitled real estate, careful coordination of brokerage and retirement-account beneficiaries, and a durable power of attorney drafted with specific authority language rather than the form template.",
            "The work is not flashy &mdash; we do not run a high-volume trust mill, and we do not push trusts at clients who do not need them. The Frontenac plan is what fits the family. Sometimes that is a fully funded revocable trust with pour-over wills and a tax-attentive distribution scheme; sometimes it is a simpler arrangement that ages well because the family situation is itself simple. The first conversation is about which it actually is.",
            "Where Frontenac estate cases occasionally end up in the Probate Division in Clayton, it is almost always because the planning was deferred and a death intervened. The fix &mdash; once that happens &mdash; is competent administration, careful inventory, and patient handling of the contested issues that sometimes follow a substantial estate. We do that work too. We would rather have the call ten years before the death than ten days after.",
        ],
        "pull_quote": "We do not push trusts at Frontenac clients who do not need them. We tell the family what the right plan looks like for the actual facts &mdash; and sometimes it is smaller than they expected.",
        "cta_eb": "Frontenac &middot; Free Consultation",
        "cta_h_a": "Estate counsel,",
        "cta_h_b": "no pitch.",
    },
    {
        "slug": "town-and-country",
        "name": "Town and Country",
        "h1_a": "West of Frontenac,",
        "h1_b": "north of Manchester.",
        "eyebrow": "Town &amp; Country · Mid-County",
        "title_kicker": "I-64 / Mason Road",
        "meta_desc": "Attorney serving Town and Country, MO. Complex estate planning, trust structures, probate, and personal-injury work for an affluent mid-county city. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Town and Country — an affluent mid-county city of about 11,000 residents along the I-64 / Mason Road corridor, west of Frontenac.",
        "tw_desc": "A Florissant attorney for Town and Country — the I-64 corridor, the Mason Road residential blocks, and the high-asset estate work.",
        "schema_area": "Town and Country, Missouri",
        "trust_metric": ("MO", "State Bar Admissions"),
        "from_eyebrow": "From Town &amp; Country",
        "from_h2_a": "Twenty-five minutes,",
        "from_h2_b": "down I-270.",
        "from_lead": "From Town &amp; Country our Florissant office is about twenty-five minutes north via I-270. For older clients, home signings are routine and we are happy to drive out.",
        "courts_lead": "Three courts decide Town &amp; Country matters &mdash; the city&rsquo;s municipal bench, the county Circuit in Clayton, and the Probate Division in the same building.",
        "courts": [
            ("Municipal", "Town and Country Municipal Court", "City Hall &middot; Town and Country, MO 63017", "Ordinance violations, traffic citations from the Mason Road and Clayton Road frontage and the I-64 access points within city limits."),
            ("County Circuit", "St. Louis County Circuit Court", "105 South Central Avenue &middot; Clayton, MO 63105", "Town &amp; Country felony charges, dissolution, contested civil matters, and probate. About fifteen minutes east."),
            ("Probate", "St. Louis County Probate Division", "105 South Central Avenue &middot; Clayton, MO 63105", "Estate administration, conservatorships, guardianships. Same Clayton building."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Town &amp; Country work is dominated by complex estate planning &mdash; revocable living trusts, second-home coordination, business-interest structuring, and the careful probate-avoidance work that an affluent residential city requires. Personal injury and traffic work runs alongside.",
        "practice_lead_order": "senior",
        "local_eyebrow": "Complex Estate Structures",
        "local_h2_a": "Multi-account planning,",
        "local_h2_b": "done by hand.",
        "local_paragraphs": [
            "Town &amp; Country is one of the most affluent municipalities in the metro &mdash; about 11,000 residents across a large geographic footprint west of Frontenac, with substantial residential lots, second-home patterns, and the family-business interests that come with the demographic. The estate work the city generates is among the most complex we handle.",
            "A typical Town &amp; Country plan starts with a revocable living trust that holds the primary residence and any second home, with brokerage and retirement-account beneficiaries coordinated to the same scheme. Where there is a closely held business interest, the buy-sell, the funding mechanism, and the tax-attentive transition all need to talk to each other and to the trust. Powers of attorney get drafted with specific authorities &mdash; the form template is rarely the right document at this level.",
            "We do not handle every facet of every Town &amp; Country plan; complex tax work and dedicated business-succession counsel sometimes belong with specialists, and we say so when that is the case. What we do is the core estate-planning work, the probate avoidance, and the administration if the planning was not done in time. The first conversation establishes what fits.",
        ],
        "pull_quote": "A Town &amp; Country plan is not a form-template plan. The brokerage beneficiaries, the second home, the business interest, and the trust all need to talk to each other.",
        "cta_eb": "Town and Country &middot; Free Consultation",
        "cta_h_a": "Estate work",
        "cta_h_b": "done by hand.",
    },
    {
        "slug": "crestwood",
        "name": "Crestwood",
        "h1_a": "The Watson Road",
        "h1_b": "corridor.",
        "eyebrow": "Crestwood · South County",
        "title_kicker": "Watson Road &amp; Lindbergh",
        "meta_desc": "Attorney serving Crestwood, MO. DWI defense, traffic, personal injury from the Watson Road corridor, and estate planning for South County families. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Crestwood — a South County city of about 12,000 residents along the Watson Road / Lindbergh corridor.",
        "tw_desc": "A Florissant attorney for Crestwood — the Watson Road corridor, the South County DWI patterns, and the routine residential work.",
        "schema_area": "Crestwood, Missouri",
        "trust_metric": ("MO", "State Bar Admissions"),
        "from_eyebrow": "From Crestwood",
        "from_h2_a": "Twenty-five minutes,",
        "from_h2_b": "up I-270.",
        "from_lead": "From Crestwood our office is about twenty-five minutes north via I-270 and U.S. 67. For most Crestwood matters, the first conversation is on the phone with an in-person follow-up at the office or, where it makes sense, at home.",
        "courts_lead": "Three courts decide Crestwood matters &mdash; the city&rsquo;s municipal bench, the county Circuit in Clayton, and the Probate Division.",
        "courts": [
            ("Municipal", "Crestwood Municipal Court", "City Hall &middot; Crestwood, MO 63126", "Ordinance violations, traffic citations from the Watson Road / Lindbergh corridor inside city limits, careless-driving from the same corridor, and minor misdemeanors."),
            ("County Circuit", "St. Louis County Circuit Court", "105 South Central Avenue &middot; Clayton, MO 63105", "Crestwood felony charges, dissolution, contested civil matters, and probate. About twenty minutes north."),
            ("Probate", "St. Louis County Probate Division", "105 South Central Avenue &middot; Clayton, MO 63105", "Estate administration, conservatorships, guardianships. Same Clayton building."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Crestwood work tilts toward DWI defense, traffic, and personal injury from the Watson Road / Lindbergh corridor, with steady estate planning and probate from the residential blocks south and east of that spine.",
        "practice_lead_order": "criminal",
        "local_eyebrow": "Watson Road Patterns",
        "local_h2_a": "Why suburban DWI",
        "local_h2_b": "is its own pattern.",
        "local_paragraphs": [
            "Crestwood is a city of about 12,000 residents along the Watson Road / Lindbergh corridor in South County. The Watson Road frontage is one of the busier commercial spines in this part of the county, and the DWI and careless-driving citation patterns from the corridor are predictable: late-evening and late-night stops, often after a restaurant or sports-venue visit, often involving the standard field-sobriety battery and a breath test at the station.",
            "Suburban DWI cases tend to share a common analytical structure. Was the stop based on probable cause? Were the field tests administered correctly? Was the breath instrument properly maintained and calibrated? Did the arresting officer give the implied-consent warning in a way the client could meaningfully process? Each of those questions opens a defense avenue, and the case is usually won &mdash; or improved &mdash; on the answers, not on a single grand argument.",
            "Personal injury work from the Watson Road corridor is what one would expect: rear-end collisions, left-turn intersection cases, and the occasional truck or commercial-vehicle case. The estate work runs typical for a stable middle-class South County city: wills, the two powers of attorney, beneficiary deeds where the home is the main asset, and a trust when the family situation actually warrants one.",
        ],
        "pull_quote": "A Crestwood DWI is rarely won on a single argument. It is won on the careful breakdown of the stop, the tests, the instrument, and the warning &mdash; one piece at a time.",
        "cta_eb": "Crestwood &middot; Free Consultation",
        "cta_h_a": "Watson Road",
        "cta_h_b": "counsel.",
    },
    {
        "slug": "sunset-hills",
        "name": "Sunset Hills",
        "h1_a": "Just west of",
        "h1_b": "Crestwood.",
        "eyebrow": "Sunset Hills · South County",
        "title_kicker": "I-44 &amp; Lindbergh",
        "meta_desc": "Attorney serving Sunset Hills, MO. Personal injury from the I-44 corridor, traffic, DWI, and estate work for a South County city west of Crestwood. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Sunset Hills — a South County city of about 9,000 residents along the I-44 / Lindbergh interchange, west of Crestwood.",
        "tw_desc": "A Florissant attorney for Sunset Hills — the I-44 / Lindbergh interchange, the freight corridor injury patterns, the routine residential work.",
        "schema_area": "Sunset Hills, Missouri",
        "trust_metric": ("MO", "State Bar Admissions"),
        "from_eyebrow": "From Sunset Hills",
        "from_h2_a": "Twenty-five minutes,",
        "from_h2_b": "via I-270.",
        "from_lead": "From Sunset Hills our office is about twenty-five minutes north via I-270 / U.S. 67. For most Sunset Hills matters we open by phone and follow up in person at whichever location works for the client.",
        "courts_lead": "Three courts decide Sunset Hills matters &mdash; the city&rsquo;s municipal bench, the county Circuit in Clayton, and the Probate Division.",
        "courts": [
            ("Municipal", "Sunset Hills Municipal Court", "City Hall &middot; Sunset Hills, MO 63127", "Ordinance violations, traffic citations from the I-44, Lindbergh, and Watson Road frontage inside city limits, careless-driving citations from the same, and minor misdemeanors."),
            ("County Circuit", "St. Louis County Circuit Court", "105 South Central Avenue &middot; Clayton, MO 63105", "Sunset Hills felony charges, dissolution, contested civil matters, and probate. About twenty minutes north."),
            ("Probate", "St. Louis County Probate Division", "105 South Central Avenue &middot; Clayton, MO 63105", "Estate administration, conservatorships, guardianships. Same Clayton building."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Sunset Hills work tilts toward personal injury from the I-44 interchange and the Lindbergh frontage, with DWI, traffic, and the steady estate planning work the residential blocks generate.",
        "practice_lead_order": "injury",
        "local_eyebrow": "I-44 / Lindbergh",
        "local_h2_a": "Where freight",
        "local_h2_b": "meets commuters.",
        "local_paragraphs": [
            "Sunset Hills is a South County city of about 9,000 residents anchored at the I-44 / Lindbergh interchange and stretching west along the freight-heavy corridor. The interchange is one of the busier freight nodes in this part of the metro, and the personal injury patterns reflect it &mdash; rear-end collisions on the ramps, multi-vehicle pileups when traffic stops without warning, and the occasional truck or commercial-vehicle case where the available insurance layers and the FMCSA-regulated record-keeping become central to the recovery.",
            "We treat the trucking cases the way they have to be treated: as multi-defendant cases where the driver, the motor carrier, the broker if there is one, and sometimes the shipper are all in scope, and where the available insurance is a function of the FMCSA filings and the policy schedule rather than a fixed number. The aim is to identify the responsible parties and the policy layers fast, before any of the relevant evidence becomes harder to obtain.",
            "DWI cases out of Sunset Hills follow the same suburban pattern Crestwood does &mdash; late-evening stops along the Lindbergh and Watson Road spines, the standard field-sobriety battery, and a breath test at the station. The defense work is methodical rather than dramatic.",
        ],
        "pull_quote": "An I-44 trucking case is not a one-defendant case. The driver, the carrier, the broker, sometimes the shipper &mdash; all of them are in scope, and the available insurance is a function of the FMCSA filings.",
        "cta_eb": "Sunset Hills &middot; Free Consultation",
        "cta_h_a": "Freight corridor",
        "cta_h_b": "counsel.",
    },
    {
        "slug": "manchester",
        "name": "Manchester",
        "h1_a": "The Manchester",
        "h1_b": "Road spine.",
        "eyebrow": "Manchester · West County",
        "title_kicker": "Manchester Road corridor",
        "meta_desc": "Attorney serving Manchester, MO. Workers' compensation, personal injury, DWI, and estate work along the Manchester Road commercial corridor. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Manchester — a West County city of about 18,000 residents along the Manchester Road commercial corridor, west of Ballwin.",
        "tw_desc": "A Florissant attorney for Manchester — the Manchester Road corridor, the commercial workers' comp tilt, the routine residential matters.",
        "schema_area": "Manchester, Missouri",
        "trust_metric": ("MO", "State Bar Admissions"),
        "from_eyebrow": "From Manchester",
        "from_h2_a": "Thirty minutes,",
        "from_h2_b": "via I-270.",
        "from_lead": "From Manchester our Florissant office is about thirty minutes north via I-270. For most Manchester matters the first conversation is on the phone &mdash; that is usually enough to set the direction.",
        "courts_lead": "Three courts decide Manchester matters &mdash; the city&rsquo;s municipal bench, the county Circuit in Clayton, and the Probate Division.",
        "courts": [
            ("Municipal", "Manchester Municipal Court", "City Hall &middot; Manchester, MO 63021", "Ordinance violations, traffic citations from the Manchester Road frontage inside city limits, careless-driving from the same, and minor misdemeanors."),
            ("County Circuit", "St. Louis County Circuit Court", "105 South Central Avenue &middot; Clayton, MO 63105", "Manchester felony charges, dissolution, contested civil matters, and probate. About twenty-five minutes east."),
            ("Probate", "St. Louis County Probate Division", "105 South Central Avenue &middot; Clayton, MO 63105", "Estate administration, conservatorships, guardianships. Same Clayton building."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Manchester work tilts toward workers&rsquo; compensation and personal injury &mdash; the Manchester Road commercial corridor is heavy with retail, hospitality, and light-commercial employers &mdash; with steady traffic, DWI, and estate work alongside.",
        "practice_lead_order": "workers",
        "local_eyebrow": "Manchester Road",
        "local_h2_a": "Where the",
        "local_h2_b": "workers&rsquo; comp comes from.",
        "local_paragraphs": [
            "Manchester is a city of about 18,000 residents centered on the Manchester Road commercial spine, west of Ballwin. The corridor is dense with retail, hospitality, and light-commercial employers, and the workers&rsquo; compensation caseload reflects it. Lifting injuries from warehouse and retail backroom work, falls on wet floors and loading docks, repetitive-stress injuries from continuous lifting or cashier ergonomics, and the occasional acute injury &mdash; cuts, burns, struck-by-object &mdash; from kitchen and back-of-house operations.",
            "The mechanics of a Missouri workers&rsquo; comp claim are not symmetric with the employee. Notice has to be given within thirty days under RSMo &sect;287.420; the claim has to be filed within two years under RSMo &sect;287.430; the choice of authorized treating physician is the employer&rsquo;s under RSMo &sect;287.140; and the permanent-disability rating that determines the long-term value of the claim is largely a function of the medical evidence rather than the employee&rsquo;s subjective experience. Each of those points is a place where a represented worker fares meaningfully better than an unrepresented one.",
            "The personal injury work from the Manchester Road corridor follows the patterns of any busy retail spine &mdash; rear-end collisions, left-turn intersection cases, parking-lot incidents &mdash; and the routine traffic and DWI cases come out of the same corridor. The estate work runs typical middle-class West County: a will, two powers of attorney, beneficiary deed for the home, a trust when the facts call for one.",
        ],
        "pull_quote": "Missouri workers&rsquo; comp is not symmetric with the employee. The notice deadline, the doctor choice, the rating &mdash; each one is a place a represented worker fares meaningfully better.",
        "cta_eb": "Manchester &middot; Free Consultation",
        "cta_h_a": "Workers&rsquo; comp,",
        "cta_h_b": "done right.",
    },
    {
        "slug": "valley-park",
        "name": "Valley Park",
        "h1_a": "The Meramec",
        "h1_b": "edge.",
        "eyebrow": "Valley Park · West County",
        "title_kicker": "Meramec River &amp; I-44",
        "meta_desc": "Attorney serving Valley Park, MO. Flood-zone real estate, estate planning, personal injury, and traffic work along the Meramec and the I-44 corridor. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Valley Park — a West County city of about 7,000 residents along the Meramec River and the I-44 corridor, south of Manchester.",
        "tw_desc": "A Florissant attorney for Valley Park — the Meramec River, the I-44 corridor, the flood-zone real estate, the routine residential work.",
        "schema_area": "Valley Park, Missouri",
        "trust_metric": ("MO", "State Bar Admissions"),
        "from_eyebrow": "From Valley Park",
        "from_h2_a": "Thirty minutes,",
        "from_h2_b": "via I-270.",
        "from_lead": "From Valley Park our office is about thirty minutes north via I-270. We are happy to drive out for home signings when that makes sense for the client.",
        "courts_lead": "Three courts decide Valley Park matters &mdash; the city&rsquo;s municipal bench, the county Circuit in Clayton, and the Probate Division.",
        "courts": [
            ("Municipal", "Valley Park Municipal Court", "City Hall &middot; Valley Park, MO 63088", "Ordinance violations, traffic citations from the I-44 / Highway 141 frontage and the Manchester Road edge inside city limits, careless-driving citations, and minor misdemeanors."),
            ("County Circuit", "St. Louis County Circuit Court", "105 South Central Avenue &middot; Clayton, MO 63105", "Valley Park felony charges, dissolution, contested civil matters, and probate. About twenty-five minutes east."),
            ("Probate", "St. Louis County Probate Division", "105 South Central Avenue &middot; Clayton, MO 63105", "Estate administration, conservatorships, guardianships. Same Clayton building."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Valley Park work runs a fairly even split &mdash; personal injury from the I-44 / Highway 141 interchange, the routine traffic and DWI work the same corridor produces, and a steady estate-planning workload that often involves flood-zone real estate considerations.",
        "practice_lead_order": "mixed",
        "local_eyebrow": "Meramec River",
        "local_h2_a": "Flood-zone",
        "local_h2_b": "real estate.",
        "local_paragraphs": [
            "Valley Park is a West County city of about 7,000 residents along the Meramec River, with the I-44 / Highway 141 interchange anchoring its commercial corridor. The Meramec floodplain is a real factor in the residential profile of the city &mdash; flood insurance, FEMA flood-zone classifications, and the long-tail impact of major flood events all show up in the estate-planning conversations more than in any other city we serve.",
            "When a Valley Park family is planning, the question often runs in two directions. First: what happens to the home if there is a flood event and the structure is damaged or condemned? Insurance proceeds, lender requirements, and the heirs&rsquo; ability to sell or rebuild all become operative questions, and the trust or beneficiary deed has to be drafted with those scenarios in mind. Second: what is the realistic resale value of a home in a flood-prone zone, and does that change the plan?",
            "The injury and traffic work out of the I-44 / Highway 141 interchange is what one would expect of a busy interchange in a freight corridor &mdash; rear-end collisions, ramp incidents, and the occasional truck case. The municipal traffic work covers the routine careless-driving and speeding citations from the same corridor.",
        ],
        "pull_quote": "A Valley Park estate plan often has a flood-zone footnote built into it &mdash; what happens to the home, the insurance, and the heirs&rsquo; options if the river decides for everyone.",
        "cta_eb": "Valley Park &middot; Free Consultation",
        "cta_h_a": "Counsel for",
        "cta_h_b": "the Meramec edge.",
    },
    {
        "slug": "eureka",
        "name": "Eureka",
        "h1_a": "The far southwest",
        "h1_b": "edge.",
        "eyebrow": "Eureka · Far West County",
        "title_kicker": "Highway 109 &amp; I-44",
        "meta_desc": "Attorney serving Eureka, MO. Rural-suburban injury, traffic, estate, and workers' comp work in the far southwest corner of St. Louis County. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Eureka — the far southwest edge of St. Louis County, about 10,000 residents along Highway 109 and the I-44 corridor.",
        "tw_desc": "A Florissant attorney for Eureka — Highway 109, the I-44 corridor, the rural-suburban edge of St. Louis County.",
        "schema_area": "Eureka, Missouri",
        "trust_metric": ("MO", "State Bar Admissions"),
        "from_eyebrow": "From Eureka",
        "from_h2_a": "Forty minutes,",
        "from_h2_b": "via I-270 and I-44.",
        "from_lead": "From Eureka our Florissant office is about forty minutes north via I-270 and I-44. For most Eureka clients we open with a phone consult and follow up in person only where the matter requires it.",
        "courts_lead": "Three courts decide Eureka matters &mdash; the city&rsquo;s municipal bench, the county Circuit in Clayton, and the Probate Division.",
        "courts": [
            ("Municipal", "Eureka Municipal Court", "City Hall &middot; Eureka, MO 63025", "Ordinance violations, traffic citations from the Highway 109 and I-44 frontage inside city limits, careless-driving and accident citations from the same, and minor misdemeanors."),
            ("County Circuit", "St. Louis County Circuit Court", "105 South Central Avenue &middot; Clayton, MO 63105", "Eureka felony charges, dissolution, contested civil matters, and probate. The drive from Eureka to Clayton is the longest in-county route we make &mdash; about forty minutes east."),
            ("Probate", "St. Louis County Probate Division", "105 South Central Avenue &middot; Clayton, MO 63105", "Estate administration, conservatorships, guardianships. Same Clayton building."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Eureka work covers the rural-suburban mix &mdash; personal injury from the I-44 corridor, traffic and DWI from Highway 109, workers&rsquo; comp from the light-commercial and warehouse employers, and a steady estate-planning workload from longtime homeowners.",
        "practice_lead_order": "mixed",
        "local_eyebrow": "Rural-Suburban Edge",
        "local_h2_a": "Where EMS response",
        "local_h2_b": "is longer.",
        "local_paragraphs": [
            "Eureka is the far southwest edge of St. Louis County &mdash; about 10,000 residents anchored along Highway 109 and the I-44 corridor, with substantial residential acreage on the periphery. The character of the city is somewhere between a suburb and a rural town, and that mix shows up in the case patterns. EMS response times on Highway 109 and the residential outskirts can run longer than they do in close-in North or Mid County, which changes the early-evidence and treatment-record picture for a personal injury case.",
            "The I-44 corridor produces the kind of collisions one would expect of a major freight artery at the metro&rsquo;s edge &mdash; high-speed rear-end cases, multi-vehicle pileups during weather events, and the occasional commercial-vehicle case. The Highway 109 cases are different in character: lower speeds, narrower roads, and more single-vehicle incidents involving wildlife or weather.",
            "The estate work from Eureka follows the South County and West County patterns &mdash; a will, two powers of attorney, a beneficiary deed for the home, and a trust where the family or asset picture genuinely calls for one. The asset base is generally lower than the affluent enclaves to the east but the planning discipline is the same.",
        ],
        "pull_quote": "On Highway 109, the EMS response time is longer than it is in close-in county. That single fact changes the early-evidence picture for an injury case more than people expect.",
        "cta_eb": "Eureka &middot; Free Consultation",
        "cta_h_a": "Counsel for the",
        "cta_h_b": "far southwest.",
    },
    # --------------------------------------------------- ST. CHARLES COUNTY
    {
        "slug": "lake-saint-louis",
        "name": "Lake Saint Louis",
        "h1_a": "The planned",
        "h1_b": "community.",
        "eyebrow": "Lake Saint Louis · St. Charles County",
        "title_kicker": "I-70 &amp; Lake Saint Louis Boulevard",
        "meta_desc": "Attorney serving Lake Saint Louis, MO. HOA-aware estate planning, personal injury from the I-70 corridor, traffic, and workers' comp for a planned St. Charles County community. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Lake Saint Louis — a planned-community city of about 17,000 residents in St. Charles County, anchored on Lake Saint Louis Boulevard.",
        "tw_desc": "A Florissant attorney for Lake Saint Louis — the planned community, the HOA structures, the I-70 corridor caseload.",
        "schema_area": "Lake Saint Louis, Missouri",
        "trust_metric": ("MO", "St. Charles County · Same Bar"),
        "from_eyebrow": "From Lake Saint Louis",
        "from_h2_a": "Thirty-five minutes,",
        "from_h2_b": "down I-70.",
        "from_lead": "From Lake Saint Louis our Florissant office is about thirty-five minutes east on I-70 / I-270. We handle most of the first conversations by phone.",
        "courts_lead": "Three courts decide Lake Saint Louis matters &mdash; the city&rsquo;s municipal bench, the St. Charles County Circuit Court, and the Probate Division.",
        "courts": [
            ("Municipal", "Lake Saint Louis Municipal Court", "City Hall &middot; Lake Saint Louis, MO 63367", "Ordinance violations, traffic citations from the I-70 frontage and Lake Saint Louis Boulevard inside city limits, and minor misdemeanors."),
            ("County Circuit", "St. Charles County Circuit Court", "300 N. 2nd Street &middot; St. Charles, MO 63301", "Lake Saint Louis felony charges, dissolution, contested civil matters, and probate. About fifteen minutes east on I-70."),
            ("Probate", "St. Charles County Probate Division", "300 N. 2nd Street &middot; St. Charles, MO 63301", "Estate administration, conservatorships, guardianships. Same St. Charles building."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Lake Saint Louis work runs a fairly even split &mdash; personal injury from the I-70 corridor, traffic and DWI from the same, estate planning that is aware of HOA structures and lake-association restrictions, and the routine workers&rsquo; comp work the city&rsquo;s commercial employers generate.",
        "practice_lead_order": "mixed",
        "local_eyebrow": "HOA + Lake-Association",
        "local_h2_a": "Planning that",
        "local_h2_b": "knows the covenants.",
        "local_paragraphs": [
            "Lake Saint Louis is a planned community built around two private lakes, with a strong homeowners&rsquo; association structure and recorded covenants that affect everything from external paint colors to dock access to the use of common-area amenities. For estate planning, those covenants matter. A trust that holds residential property in a Lake Saint Louis HOA needs to be drafted with attention to the association&rsquo;s assignment, transfer, and notification rules, and the trustee&rsquo;s reporting duties around the property need to account for the same.",
            "When we draft a Lake Saint Louis estate plan, we ask explicitly about the lake-association membership, the assessment history, and any active enforcement matters. None of those are estate-planning issues in the usual sense, but they all become operative when a property changes hands through a trust or beneficiary deed, and getting them right at the planning stage prevents the awkward conversations later.",
            "The personal injury and traffic work out of Lake Saint Louis follows the I-70 patterns &mdash; rear-end collisions on the ramps, high-speed cases in the main travel lanes, and the routine careless-and-imprudent citations from the same corridor. We handle injury work on contingency.",
        ],
        "pull_quote": "A Lake Saint Louis estate plan that ignores the HOA and the lake association is a plan with a footnote. Better to get the covenants into the conversation at the start.",
        "cta_eb": "Lake Saint Louis &middot; Free Consultation",
        "cta_h_a": "Planning that knows",
        "cta_h_b": "the covenants.",
    },
    {
        "slug": "dardenne-prairie",
        "name": "Dardenne Prairie",
        "h1_a": "Between Lake",
        "h1_b": "Saint Louis and O&rsquo;Fallon.",
        "eyebrow": "Dardenne Prairie · St. Charles County",
        "title_kicker": "Highway N &amp; the Western County edge",
        "meta_desc": "Attorney serving Dardenne Prairie, MO. Estate planning, personal injury, traffic, and routine residential work for a growing St. Charles County city. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Dardenne Prairie — a fast-growing St. Charles County city of about 13,000 residents along Highway N, between Lake Saint Louis and O'Fallon.",
        "tw_desc": "A Florissant attorney for Dardenne Prairie — Highway N, the western county edge, the fast-growth subdivision caseload.",
        "schema_area": "Dardenne Prairie, Missouri",
        "trust_metric": ("MO", "St. Charles County · Same Bar"),
        "from_eyebrow": "From Dardenne Prairie",
        "from_h2_a": "Thirty-five minutes,",
        "from_h2_b": "down I-70.",
        "from_lead": "Dardenne Prairie sits along Highway N between Lake Saint Louis and O&rsquo;Fallon. From our Florissant office it is about thirty-five minutes east via I-70.",
        "courts_lead": "Three courts decide Dardenne Prairie matters &mdash; the city&rsquo;s municipal bench, the St. Charles County Circuit Court, and the Probate Division.",
        "courts": [
            ("Municipal", "Dardenne Prairie Municipal Court", "City Hall &middot; Dardenne Prairie, MO 63368", "Ordinance violations, traffic citations from Highway N and the surrounding residential grid, and minor misdemeanors inside city limits."),
            ("County Circuit", "St. Charles County Circuit Court", "300 N. 2nd Street &middot; St. Charles, MO 63301", "Dardenne Prairie felony charges, dissolution, contested civil matters, and probate. About fifteen minutes east on I-70."),
            ("Probate", "St. Charles County Probate Division", "300 N. 2nd Street &middot; St. Charles, MO 63301", "Estate administration, conservatorships, guardianships. Same St. Charles building."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Dardenne Prairie work runs estate planning heavy &mdash; the city has grown fast and a lot of the call volume is first-time planning for younger families &mdash; with steady personal injury, traffic, and workers&rsquo; comp matters alongside.",
        "practice_lead_order": "senior",
        "local_eyebrow": "Fast-Growing Subdivisions",
        "local_h2_a": "First-time",
        "local_h2_b": "planning calls.",
        "local_paragraphs": [
            "Dardenne Prairie has grown faster than almost any of the cities we serve &mdash; from a small village to a city of about 13,000 residents in two decades, with extensive new-subdivision development along Highway N and Bryan Road. The estate-planning call mix reflects that growth. Many of our Dardenne Prairie calls are first-time planning conversations: young families with children, a recently purchased home, and the sober realization that the responsibility for a guardianship designation and a basic plan now actually matters.",
            "For a first-time plan in that situation, the work is usually straightforward but it is not optional: a will (with guardianship designations for minor children), a revocable trust where the family situation warrants one, two durable powers of attorney for finances and healthcare, a HIPAA authorization, and where there is a home, the beneficiary deed under RSMo &sect;461.025. We do this kind of plan often enough that we keep the fee predictable.",
            "Personal injury work from Highway N follows the patterns of a fast-developing arterial &mdash; intersection collisions where new traffic-control signals have not yet been installed, rear-end cases where the signal phasing creates queuing issues, and the occasional bicycle or pedestrian case as the subdivision sidewalks come online unevenly.",
        ],
        "pull_quote": "A Dardenne Prairie first-time plan is a young-family plan. Guardianship designation, basic powers of attorney, and a small but real estate document &mdash; not a trust pitch.",
        "cta_eb": "Dardenne Prairie &middot; Free Consultation",
        "cta_h_a": "First plan,",
        "cta_h_b": "done right.",
    },
    {
        "slug": "cottleville",
        "name": "Cottleville",
        "h1_a": "Just south of",
        "h1_b": "St. Charles.",
        "eyebrow": "Cottleville · St. Charles County",
        "title_kicker": "Mid Rivers Mall Drive",
        "meta_desc": "Attorney serving Cottleville, MO. Estate planning, traffic, injury, and routine residential work for a small St. Charles County city near St. Charles Community College. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Cottleville — a small St. Charles County city of about 5,000 residents along Mid Rivers Mall Drive, near St. Charles Community College.",
        "tw_desc": "A Florissant attorney for Cottleville — the small footprint, the college edge, the routine St. Charles County caseload.",
        "schema_area": "Cottleville, Missouri",
        "trust_metric": ("MO", "St. Charles County · Same Bar"),
        "from_eyebrow": "From Cottleville",
        "from_h2_a": "Thirty minutes,",
        "from_h2_b": "down I-70.",
        "from_lead": "From Cottleville our Florissant office is about thirty minutes east on I-70. For most Cottleville matters we open with a phone call.",
        "courts_lead": "Three courts decide Cottleville matters &mdash; the city&rsquo;s municipal bench, the St. Charles County Circuit Court, and the Probate Division.",
        "courts": [
            ("Municipal", "Cottleville Municipal Court", "City Hall &middot; Cottleville, MO 63304", "Ordinance violations, traffic citations from Mid Rivers Mall Drive and the surrounding grid, and minor misdemeanors inside city limits."),
            ("County Circuit", "St. Charles County Circuit Court", "300 N. 2nd Street &middot; St. Charles, MO 63301", "Cottleville felony charges, dissolution, contested civil matters, and probate. About ten minutes north."),
            ("Probate", "St. Charles County Probate Division", "300 N. 2nd Street &middot; St. Charles, MO 63301", "Estate administration, conservatorships, guardianships. Same St. Charles building."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Cottleville work runs a fairly even split &mdash; estate planning for the growing residential subdivisions, personal injury from Mid Rivers Mall Drive, and the routine traffic and DWI work that the same corridor generates.",
        "practice_lead_order": "mixed",
        "local_eyebrow": "Small &amp; Growing",
        "local_h2_a": "Routine work,",
        "local_h2_b": "growing city.",
        "local_paragraphs": [
            "Cottleville is a small St. Charles County city of about 5,000 residents along Mid Rivers Mall Drive, anchored near St. Charles Community College. The city has grown steadily without the explosive subdivision-build pace of Dardenne Prairie, and the case mix runs accordingly: routine traffic and injury work from the corridor, first-time estate plans for younger families, and a slow but steady drip of probate work as longer-tenure homeowners age into it.",
            "The traffic work out of Mid Rivers Mall Drive follows the patterns of a commercial-residential mix &mdash; routine speeding citations, careless-driving from the parking-lot interfaces, and the occasional suspended-license case. The injury work is what one would expect: rear-end collisions, left-turn intersection cases, and a small number of pedestrian incidents near the college.",
            "Estate planning runs the standard St. Charles County package for first-time clients: a will, the two powers of attorney, a beneficiary deed for the home, and a HIPAA authorization. Trusts come up only when the family situation actually warrants one.",
        ],
        "pull_quote": "Cottleville is small and growing in roughly equal measure. The work we do there is the standard St. Charles County package, done by name, kept simple.",
        "cta_eb": "Cottleville &middot; Free Consultation",
        "cta_h_a": "Small city,",
        "cta_h_b": "real plan.",
    },
    # ----------------------------------------------------- JEFFERSON COUNTY
    {
        "slug": "imperial",
        "name": "Imperial",
        "h1_a": "Unincorporated",
        "h1_b": "I-55 country.",
        "eyebrow": "Imperial · Jefferson County",
        "title_kicker": "I-55 frontage",
        "meta_desc": "Attorney serving Imperial, MO. Workers' comp from the I-55 freight corridor, personal injury, traffic, and estate work for unincorporated Jefferson County. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Imperial — an unincorporated Jefferson County community of about 22,000 residents along the I-55 corridor.",
        "tw_desc": "A Florissant attorney for Imperial — unincorporated I-55, the trucking and warehouse workers' comp work, the routine Jefferson County matters.",
        "schema_area": "Imperial, Missouri",
        "trust_metric": ("MO", "Jefferson County · Same Bar"),
        "from_eyebrow": "From Imperial",
        "from_h2_a": "Forty minutes,",
        "from_h2_b": "up I-55.",
        "from_lead": "From Imperial our Florissant office is about forty minutes north on I-55. For most Imperial matters we open by phone and follow up in person only where it&rsquo;s warranted.",
        "courts_lead": "Imperial is unincorporated &mdash; there is no Imperial Municipal Court. Traffic citations from the area are heard by the Municipal Division of the Jefferson County Circuit Court, with felonies and probate in the same Hillsboro building.",
        "courts": [
            ("County Circuit", "Jefferson County Circuit Court", "300 Main Street &middot; Hillsboro, MO 63050", "Imperial felony charges, dissolution, contested civil matters, probate, and the Municipal Division that handles traffic and minor misdemeanors for unincorporated areas. About twenty minutes south."),
            ("Probate", "Jefferson County Probate Division", "300 Main Street &middot; Hillsboro, MO 63050", "Estate administration, conservatorships, guardianships. Same Hillsboro building."),
            ("Note", "No Imperial Municipal Court", "Unincorporated area", "Imperial residents do not have a separate municipal court. Traffic citations and ordinance-equivalent matters within the area route to the Jefferson County Circuit Court&rsquo;s Municipal Division in Hillsboro."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Imperial work tilts heavily toward workers&rsquo; compensation and personal injury from the I-55 freight corridor &mdash; with steady traffic, DWI, and the routine estate-planning workload that a working community generates.",
        "practice_lead_order": "workers",
        "local_eyebrow": "I-55 Freight",
        "local_h2_a": "Blue-collar",
        "local_h2_b": "workers&rsquo; comp.",
        "local_paragraphs": [
            "Imperial is one of the largest unincorporated communities in Jefferson County &mdash; about 22,000 residents stretched along the I-55 frontage south of Arnold. The economic profile is heavily blue-collar: trucking, warehouse, construction, manufacturing, and the related light-commercial trades. The workers&rsquo; comp caseload that comes out of that profile is substantial.",
            "The mechanics of a Missouri workers&rsquo; comp claim are easy to get wrong if no one walks the worker through them: notice within thirty days under RSMo &sect;287.420, the claim filed within two years under RSMo &sect;287.430, the authorized treating physician chosen by the employer under RSMo &sect;287.140, and the permanent-disability rating that drives the long-term value. For a back injury from a warehouse lift, a hand injury from a press, or a knee injury from a construction site, each of those points is a place where a represented worker fares meaningfully better than an unrepresented one.",
            "The I-55 corridor also produces the trucking and high-speed rear-end cases one would expect of a major freight artery. We treat the trucking cases as multi-defendant matters &mdash; driver, carrier, broker, sometimes shipper &mdash; and we work the FMCSA-regulated records aggressively. The available insurance is a function of the filings, not a fixed number.",
            "Because Imperial is unincorporated, there is no Imperial Municipal Court. Routine traffic citations route to the Municipal Division of the Jefferson County Circuit Court in Hillsboro, and that is where most of the Imperial traffic and minor-misdemeanor work ultimately lands.",
        ],
        "pull_quote": "A warehouse back injury in Imperial is not a small case. The notice deadline, the doctor choice, and the permanent-disability rating each move the long-term value by years.",
        "cta_eb": "Imperial &middot; Free Consultation",
        "cta_h_a": "Workers&rsquo; comp,",
        "cta_h_b": "on the I-55.",
    },
    {
        "slug": "festus",
        "name": "Festus",
        "h1_a": "Half of the",
        "h1_b": "Twin Cities.",
        "eyebrow": "Festus · Jefferson County",
        "title_kicker": "Twin Cities &middot; with Crystal City",
        "meta_desc": "Attorney serving Festus, MO. Personal injury, workers' comp, DWI, traffic, and estate work for the larger of Jefferson County's Twin Cities. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Festus — a Jefferson County city of about 12,000 residents, the larger of the Twin Cities pair with Crystal City.",
        "tw_desc": "A Florissant attorney for Festus — half of the Twin Cities pair, the industrial heritage, the routine working-family caseload.",
        "schema_area": "Festus, Missouri",
        "trust_metric": ("MO", "Jefferson County · Same Bar"),
        "from_eyebrow": "From Festus",
        "from_h2_a": "Forty-five minutes,",
        "from_h2_b": "up I-55.",
        "from_lead": "From Festus our Florissant office is about forty-five minutes north on I-55. We handle most of the first conversations by phone &mdash; the drive is long enough that we want to be sure an in-person visit is worth the time.",
        "courts_lead": "Three courts decide Festus matters &mdash; the city&rsquo;s municipal bench, the Jefferson County Circuit Court in Hillsboro, and the Probate Division.",
        "courts": [
            ("Municipal", "Festus Municipal Court", "City Hall &middot; Festus, MO 63028", "Ordinance violations, traffic citations from U.S. 61/67 and the I-55 frontage inside city limits, and the routine misdemeanor work the dense commercial corridor generates."),
            ("County Circuit", "Jefferson County Circuit Court", "300 Main Street &middot; Hillsboro, MO 63050", "Festus felony charges, dissolution, contested civil matters, and probate. About twenty minutes west."),
            ("Probate", "Jefferson County Probate Division", "300 Main Street &middot; Hillsboro, MO 63050", "Estate administration, conservatorships, guardianships. Same Hillsboro building."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Festus work tilts toward personal injury, workers&rsquo; comp, and traffic from the U.S. 61/67 and I-55 corridors, with steady DWI defense and the routine estate planning the residential blocks generate.",
        "practice_lead_order": "injury",
        "local_eyebrow": "Twin Cities History",
        "local_h2_a": "Shared heritage,",
        "local_h2_b": "separate cities.",
        "local_paragraphs": [
            "Festus and Crystal City are the Twin Cities of Jefferson County &mdash; physically adjacent, historically intertwined, and economically connected by a shared industrial past anchored on the river and the rail. Festus is the larger of the pair, about 12,000 residents, and serves as the main commercial spine of southern Jefferson County along U.S. 61/67 and the I-55 frontage.",
            "The injury work out of Festus reflects the corridor traffic. The I-55 freight flows through here at full highway speed, U.S. 61/67 runs as a high-volume secondary, and the city&rsquo;s own commercial grid produces a steady stream of intersection, parking-lot, and rear-end cases. We see the same patterns we see further north along I-55, with the additional element of more pedestrian and bicycle exposure on the older downtown blocks.",
            "Workers&rsquo; comp matters in Festus are an extension of the broader Jefferson County working-family economy &mdash; manufacturing, construction, warehouse, and the related trades. The mechanics are the same: thirty-day notice, two-year claim deadline, employer-chosen authorized treating physician, and a permanent-disability rating driven by the medical evidence.",
            "Estate planning runs typical for a working-family Jefferson County city: a will, the two powers of attorney, a beneficiary deed for the home, and a trust only when the facts actually warrant one. We are direct about that when a trust is not the right tool.",
        ],
        "pull_quote": "Festus and Crystal City share a heritage but they are separate municipalities. The line matters because it determines which municipal court a citation lands in.",
        "cta_eb": "Festus &middot; Free Consultation",
        "cta_h_a": "Counsel for",
        "cta_h_b": "the Twin Cities.",
    },
    {
        "slug": "hillsboro",
        "name": "Hillsboro",
        "h1_a": "The county seat",
        "h1_b": "of Jefferson County.",
        "eyebrow": "Hillsboro · Jefferson County",
        "title_kicker": "300 Main Street",
        "meta_desc": "Attorney serving Hillsboro, MO. The Jefferson County seat — every county circuit case in Jefferson County lands here. Personal injury, criminal, estate, and probate. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Hillsboro — the Jefferson County seat at 300 Main Street, where every county circuit case in Jefferson County is ultimately decided.",
        "tw_desc": "A Florissant attorney for Hillsboro — the Jefferson County seat, the central role on the county docket, the routine residential matters.",
        "schema_area": "Hillsboro, Missouri",
        "trust_metric": ("MO", "Jefferson County · Same Bar"),
        "from_eyebrow": "From Hillsboro",
        "from_h2_a": "Fifty minutes,",
        "from_h2_b": "up I-55 / Highway 21.",
        "from_lead": "Hillsboro is the Jefferson County seat. From our Florissant office it is about fifty minutes south via I-270, I-55, and Highway 21. We appear in the Hillsboro courthouse on Jefferson County circuit and probate work regularly.",
        "courts_lead": "Two courts decide Hillsboro&rsquo;s county-level matters &mdash; the Jefferson County Circuit Court (which also houses the Municipal Division that handles minor matters for the city as the county seat) and the Probate Division in the same building.",
        "courts": [
            ("County Circuit", "Jefferson County Circuit Court", "300 Main Street &middot; Hillsboro, MO 63050", "Every felony charge, dissolution, contested civil matter, and probate case in Jefferson County is ultimately decided in this building &mdash; including Hillsboro&rsquo;s own. The Municipal Division here also handles traffic and minor-misdemeanor work for the city."),
            ("Probate", "Jefferson County Probate Division", "300 Main Street &middot; Hillsboro, MO 63050", "Estate administration, conservatorships, guardianships. Same Hillsboro building. The probate volume reflects the entire county."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Hillsboro work is a fairly even split &mdash; the city itself generates routine traffic, injury, and estate matters, but because Hillsboro is the county seat, our appearances there cover Jefferson County matters that originated anywhere from Arnold to Festus.",
        "practice_lead_order": "mixed",
        "local_eyebrow": "Where Jefferson County Ends Up",
        "local_h2_a": "The county",
        "local_h2_b": "seat&rsquo;s role.",
        "local_paragraphs": [
            "Hillsboro is the Jefferson County seat &mdash; a small city of about 3,000 residents centered on the courthouse at 300 Main Street, and the place where every county-level case in Jefferson County is ultimately heard. Felony filings from Arnold, dissolution cases from Imperial, probate from Festus, contested civil matters from Hillsboro itself &mdash; all of them route through the building on Main Street.",
            "That makes Hillsboro a slightly different kind of city for us. Our appearances there are not driven primarily by the resident population of the city. They are driven by the county docket, and the work we have in Hillsboro on any given week represents Jefferson County clients who live in many of the other cities we serve. We know the building, we know the procedural rhythm of the docket, and we appear there as part of the normal practice.",
            "For Hillsboro&rsquo;s own residents, the case mix runs typical of a small Missouri county-seat town: routine traffic and ordinance work in the Municipal Division of the Circuit Court, estate planning for longer-tenure homeowners, and the occasional injury claim from Highway 21 or the surrounding county roads.",
        ],
        "pull_quote": "Hillsboro&rsquo;s population is small, but it is the building where every county-level Jefferson County case lands. Our weekly work there reflects the county, not just the city.",
        "cta_eb": "Hillsboro &middot; Free Consultation",
        "cta_h_a": "The county",
        "cta_h_b": "seat practice.",
    },
    {
        "slug": "pevely",
        "name": "Pevely",
        "h1_a": "Along the I-55",
        "h1_b": "south of Imperial.",
        "eyebrow": "Pevely · Jefferson County",
        "title_kicker": "I-55 &amp; Highway Z",
        "meta_desc": "Attorney serving Pevely, MO. Workers' comp, traffic, personal injury, and estate work for a working-family Jefferson County city along the I-55. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Pevely — a Jefferson County city of about 6,000 residents along the I-55 corridor, south of Imperial and Arnold.",
        "tw_desc": "A Florissant attorney for Pevely — the I-55 corridor, the working-family caseload, the routine Jefferson County matters.",
        "schema_area": "Pevely, Missouri",
        "trust_metric": ("MO", "Jefferson County · Same Bar"),
        "from_eyebrow": "From Pevely",
        "from_h2_a": "Forty-five minutes,",
        "from_h2_b": "up I-55.",
        "from_lead": "From Pevely our Florissant office is about forty-five minutes north on I-55. For most Pevely matters the first call covers the diagnosis &mdash; we drive down for the meaningful in-person work when it&rsquo;s genuinely needed.",
        "courts_lead": "Three courts decide Pevely matters &mdash; the city&rsquo;s municipal bench, the Jefferson County Circuit Court in Hillsboro, and the Probate Division.",
        "courts": [
            ("Municipal", "Pevely Municipal Court", "City Hall &middot; Pevely, MO 63070", "Ordinance violations, traffic citations from the I-55 frontage and Highway Z inside city limits, and minor misdemeanors."),
            ("County Circuit", "Jefferson County Circuit Court", "300 Main Street &middot; Hillsboro, MO 63050", "Pevely felony charges, dissolution, contested civil matters, and probate. About fifteen minutes west."),
            ("Probate", "Jefferson County Probate Division", "300 Main Street &middot; Hillsboro, MO 63050", "Estate administration, conservatorships, guardianships. Same Hillsboro building."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Pevely work tilts toward workers&rsquo; compensation and personal injury from the I-55 freight flow, with steady traffic, DWI, and the routine estate-planning workload a working-family Jefferson County city generates.",
        "practice_lead_order": "workers",
        "local_eyebrow": "I-55 South of Imperial",
        "local_h2_a": "Working-family",
        "local_h2_b": "Jefferson County.",
        "local_paragraphs": [
            "Pevely is a city of about 6,000 residents along the I-55 corridor south of Imperial and Herculaneum. The economic profile is similar to Imperial&rsquo;s &mdash; heavily blue-collar, with trucking, warehouse, construction, and manufacturing dominating the employer mix. The workers&rsquo; comp caseload follows.",
            "We handle Pevely workers&rsquo; comp cases the same way we handle the Imperial cases and the Manchester cases &mdash; with attention to the thirty-day notice rule under RSMo &sect;287.420, the two-year filing deadline under RSMo &sect;287.430, the employer&rsquo;s choice of authorized treating physician under RSMo &sect;287.140, and the permanent-disability rating that ultimately drives the value of the claim. The differences between cases are factual, not procedural.",
            "The I-55 corridor produces the injury patterns one would expect &mdash; rear-end collisions, ramp incidents, and the occasional commercial-vehicle case. The traffic and DWI work follows the same corridor.",
            "Estate planning runs the routine working-family Jefferson County pattern: a will, two powers of attorney, a beneficiary deed for the home, and a trust only when there is a reason for one.",
        ],
        "pull_quote": "Pevely is working-family Jefferson County. The workers&rsquo; comp file is the case file that matters most for most families. We treat it that way.",
        "cta_eb": "Pevely &middot; Free Consultation",
        "cta_h_a": "Working-family",
        "cta_h_b": "counsel.",
    },
    {
        "slug": "crystal-city",
        "name": "Crystal City",
        "h1_a": "The other half",
        "h1_b": "of the Twin Cities.",
        "eyebrow": "Crystal City · Jefferson County",
        "title_kicker": "Twin Cities &middot; with Festus",
        "meta_desc": "Attorney serving Crystal City, MO. Personal injury, workers' comp, traffic, and estate work for the smaller of Jefferson County's Twin Cities. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Crystal City — a Jefferson County city of about 5,000 residents, the smaller of the Twin Cities pair with Festus.",
        "tw_desc": "A Florissant attorney for Crystal City — the smaller of the Twin Cities, the shared industrial heritage, the routine working-family matters.",
        "schema_area": "Crystal City, Missouri",
        "trust_metric": ("MO", "Jefferson County · Same Bar"),
        "from_eyebrow": "From Crystal City",
        "from_h2_a": "Forty-five minutes,",
        "from_h2_b": "up I-55.",
        "from_lead": "From Crystal City our Florissant office is about forty-five minutes north on I-55. Most first conversations happen by phone.",
        "courts_lead": "Three courts decide Crystal City matters &mdash; the city&rsquo;s municipal bench, the Jefferson County Circuit Court in Hillsboro, and the Probate Division.",
        "courts": [
            ("Municipal", "Crystal City Municipal Court", "City Hall &middot; Crystal City, MO 63019", "Ordinance violations, traffic citations from U.S. 61/67 and the I-55 frontage inside city limits, and minor misdemeanors."),
            ("County Circuit", "Jefferson County Circuit Court", "300 Main Street &middot; Hillsboro, MO 63050", "Crystal City felony charges, dissolution, contested civil matters, and probate. About twenty minutes west."),
            ("Probate", "Jefferson County Probate Division", "300 Main Street &middot; Hillsboro, MO 63050", "Estate administration, conservatorships, guardianships. Same Hillsboro building."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Crystal City work runs similar to Festus &mdash; personal injury and workers&rsquo; comp from the shared commercial corridor, traffic and DWI from the same, and a steady estate-planning workload from longer-tenure homeowners.",
        "practice_lead_order": "injury",
        "local_eyebrow": "Twin Cities",
        "local_h2_a": "Adjacent,",
        "local_h2_b": "but distinct.",
        "local_paragraphs": [
            "Crystal City sits immediately adjacent to Festus &mdash; the two are commonly referred to together as Jefferson County&rsquo;s Twin Cities &mdash; but they are separate municipalities with their own city halls, their own municipal courts, and their own ordinances. For an attorney, the line between the two matters because a traffic citation issued on one side of a street may land in a different court than a citation issued ten feet to the south.",
            "The case mix in Crystal City runs close to the Festus mix &mdash; the underlying commercial corridor is shared &mdash; but the population is smaller and the residential profile slightly more long-tenure. Personal injury from the U.S. 61/67 and I-55 corridor, workers&rsquo; comp from the working-family employer base, and estate planning that handles the small but meaningful share of long-time homeowner files.",
            "We handle the Crystal City work and the Festus work as a continuous practice. The drive from one to the other is a few minutes; the underlying analysis is the same; the careful attention to the boundary line is what keeps the procedural side straight.",
        ],
        "pull_quote": "Festus and Crystal City are easy to confuse, but the procedural line between the two municipal courts is real. The first thing we do on a Twin Cities citation is verify which court is hearing it.",
        "cta_eb": "Crystal City &middot; Free Consultation",
        "cta_h_a": "Twin Cities,",
        "cta_h_b": "same firm.",
    },
    {
        "slug": "herculaneum",
        "name": "Herculaneum",
        "h1_a": "South of",
        "h1_b": "Imperial, on I-55.",
        "eyebrow": "Herculaneum · Jefferson County",
        "title_kicker": "I-55 &amp; the Mississippi",
        "meta_desc": "Attorney serving Herculaneum, MO. Workers' comp, personal injury, traffic, and estate work for a Jefferson County riverfront city with deep industrial roots. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for Herculaneum — a Jefferson County city of about 4,000 residents along the I-55 and the Mississippi, south of Imperial.",
        "tw_desc": "A Florissant attorney for Herculaneum — the riverfront, the I-55 corridor, the deep industrial heritage, the routine residential matters.",
        "schema_area": "Herculaneum, Missouri",
        "trust_metric": ("MO", "Jefferson County · Same Bar"),
        "from_eyebrow": "From Herculaneum",
        "from_h2_a": "Forty-five minutes,",
        "from_h2_b": "up I-55.",
        "from_lead": "From Herculaneum our Florissant office is about forty-five minutes north on I-55. Most first conversations happen by phone &mdash; the route is long enough that we plan in-person follow-ups carefully.",
        "courts_lead": "Three courts decide Herculaneum matters &mdash; the city&rsquo;s municipal bench, the Jefferson County Circuit Court in Hillsboro, and the Probate Division.",
        "courts": [
            ("Municipal", "Herculaneum Municipal Court", "City Hall &middot; Herculaneum, MO 63048", "Ordinance violations, traffic citations from the I-55 frontage and Highway 61/67 inside city limits, and minor misdemeanors."),
            ("County Circuit", "Jefferson County Circuit Court", "300 Main Street &middot; Hillsboro, MO 63050", "Herculaneum felony charges, dissolution, contested civil matters, and probate. About twenty minutes west."),
            ("Probate", "Jefferson County Probate Division", "300 Main Street &middot; Hillsboro, MO 63050", "Estate administration, conservatorships, guardianships. Same Hillsboro building."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "Herculaneum work tilts toward workers&rsquo; comp and personal injury &mdash; the city&rsquo;s industrial heritage produces an ongoing caseload of work-related health and injury matters &mdash; with steady traffic, DWI, and estate work alongside.",
        "practice_lead_order": "workers",
        "local_eyebrow": "Industrial Heritage",
        "local_h2_a": "A workers&rsquo; comp",
        "local_h2_b": "ledger that runs long.",
        "local_paragraphs": [
            "Herculaneum is a small Jefferson County city of about 4,000 residents along the Mississippi River, with an industrial heritage that runs deeper than the current employer base would suggest. The city was historically anchored on lead processing, and a non-trivial share of the workers&rsquo; comp and occupational-exposure matters we field from Herculaneum residents involve health questions whose origin traces back decades.",
            "The Missouri workers&rsquo; comp framework handles occupational disease alongside acute injury under RSMo &sect;287.067, and the analytical questions are different from a slip-and-fall: causation, the period of last exposure, the date of medical diagnosis, and the application of the statute of limitations all require careful handling. We treat occupational-disease cases with the same seriousness as the acute-injury cases.",
            "Apart from the occupational-disease work, the case mix in Herculaneum runs typical of a small Jefferson County riverfront city: I-55 corridor injury work, routine traffic and DWI, and an estate-planning workload that skews toward longer-tenure homeowners. Beneficiary deeds, short wills, and two powers of attorney are the workhorse tools.",
        ],
        "pull_quote": "An occupational-disease claim in Herculaneum is not a slip-and-fall case. Causation, last exposure, diagnosis date, and the statute clock all require careful handling on their own terms.",
        "cta_eb": "Herculaneum &middot; Free Consultation",
        "cta_h_a": "Counsel for the",
        "cta_h_b": "riverfront city.",
    },
    {
        "slug": "de-soto",
        "name": "De Soto",
        "h1_a": "The interior",
        "h1_b": "of Jefferson County.",
        "eyebrow": "De Soto · Jefferson County",
        "title_kicker": "Highway 21 &middot; the interior",
        "meta_desc": "Attorney serving De Soto, MO. Traffic, workers' comp, injury, and estate work for a Jefferson County interior city along Highway 21. Free consultation: (314) 831-9350.",
        "og_desc": "Counsel for De Soto — a Jefferson County city of about 6,000 residents along Highway 21, deeper into the interior of the county.",
        "tw_desc": "A Florissant attorney for De Soto — the Highway 21 corridor, the interior-county geography, the working-family caseload.",
        "schema_area": "De Soto, Missouri",
        "trust_metric": ("MO", "Jefferson County · Same Bar"),
        "from_eyebrow": "From De Soto",
        "from_h2_a": "About an hour,",
        "from_h2_b": "via I-55 and Highway 21.",
        "from_lead": "From De Soto our Florissant office is about an hour north via Highway 21 and I-55. We do most De Soto consults by phone, with selective in-person follow-up.",
        "courts_lead": "Three courts decide De Soto matters &mdash; the city&rsquo;s municipal bench, the Jefferson County Circuit Court in Hillsboro, and the Probate Division.",
        "courts": [
            ("Municipal", "De Soto Municipal Court", "City Hall &middot; De Soto, MO 63020", "Ordinance violations, traffic citations from Highway 21 and the surrounding grid inside city limits, and minor misdemeanors."),
            ("County Circuit", "Jefferson County Circuit Court", "300 Main Street &middot; Hillsboro, MO 63050", "De Soto felony charges, dissolution, contested civil matters, and probate. About twenty minutes north on Highway 21."),
            ("Probate", "Jefferson County Probate Division", "300 Main Street &middot; Hillsboro, MO 63050", "Estate administration, conservatorships, guardianships. Same Hillsboro building."),
        ],
        "practice_eyebrow": "What We See Most",
        "practice_h2_a": "Eight practices,",
        "practice_h2_b": "one phone number.",
        "practice_lead": "De Soto work runs a fairly even split &mdash; traffic and minor criminal from Highway 21, workers&rsquo; comp from the interior-county employer base, the routine personal-injury work the corridor produces, and a steady estate-planning workload from longer-tenure homeowners.",
        "practice_lead_order": "mixed",
        "local_eyebrow": "The Interior Corridor",
        "local_h2_a": "Working-family",
        "local_h2_b": "interior Jefferson.",
        "local_paragraphs": [
            "De Soto is a city of about 6,000 residents along Highway 21 in the interior of Jefferson County. It is a longer drive from our Florissant office than most of the cities we serve, and we are upfront about that &mdash; most of the De Soto work that justifies the engagement is workers&rsquo; comp, personal injury with meaningful damages, or estate planning where the family wants the experience of a firm that has been doing the work since 1979. Routine, low-stakes matters are sometimes better served closer to home.",
            "When the case is the right fit, the work is the same work we do anywhere. Highway 21 produces the rear-end and intersection injury cases one would expect of a high-volume rural-suburban arterial, the local employer base produces the routine workers&rsquo; comp claims, and the residential profile produces the estate-planning workload &mdash; a will, the two powers of attorney, a beneficiary deed for the home, and a trust where the family situation actually warrants one.",
            "On the courts, every De Soto felony, dissolution, contested civil matter, and probate file goes to Hillsboro. Our appearances in Hillsboro on De Soto matters are part of the normal Jefferson County practice.",
        ],
        "pull_quote": "De Soto is an hour from our door. For the routine matters, closer counsel may be the right answer. For the matters that deserve a forty-nine-year practice, we are glad to handle the drive.",
        "cta_eb": "De Soto &middot; Free Consultation",
        "cta_h_a": "The interior",
        "cta_h_b": "of the county.",
    },
]

assert len(CITIES) == 26, f"expected 26 cities, got {len(CITIES)}"


# ---------------------------------------------------------------- practice block

PRACTICE_BLOCKS = {
    "personal_injury": (
        "<p><strong>Personal injury:</strong> car wrecks, truck collisions, slip-and-fall, "
        "wrongful death &mdash; see <a href=\"personal-injury-lawyer-missouri.html\">Personal "
        "Injury Lawyer Missouri</a>, <a href=\"car-accident-lawyer-missouri.html\">car "
        "accidents</a>, <a href=\"truck-accident-lawyer-missouri.html\">truck accidents</a>, "
        "and <a href=\"wrongful-death-attorney-missouri.html\">wrongful death</a>. No fee "
        "unless we recover.</p>"
    ),
    "traffic": (
        "<p><strong>Traffic tickets:</strong> speeding, careless driving, CDL violations "
        "&mdash; see <a href=\"traffic-ticket-lawyer-missouri.html\">Missouri traffic "
        "ticket lawyer</a>.</p>"
    ),
    "dwi": (
        "<p><strong>DWI &amp; DUI defense:</strong> both the criminal case and the parallel "
        "administrative license proceeding &mdash; see <a href=\"dwi-lawyer-missouri.html\">"
        "Missouri DWI lawyer</a> and the <a href=\"blog/15-days-missouri-dwi-license.html\">"
        "15-day rule</a>.</p>"
    ),
    "criminal": (
        "<p><strong>Criminal defense:</strong> felony, misdemeanor, drug offenses, assault, "
        "weapons, federal &mdash; see <a href=\"criminal-defense-lawyer-missouri.html\">"
        "Missouri criminal defense</a>.</p>"
    ),
    "estate": (
        "<p><strong>Estate planning:</strong> wills, trusts, powers of attorney, probate "
        "&mdash; see <a href=\"estate-planning-lawyer-missouri.html\">estate planning "
        "attorney Missouri</a>.</p>"
    ),
    "workers": (
        "<p><strong>Workers&rsquo; compensation:</strong> work injuries, denied claims, "
        "permanent disability &mdash; see <a href=\"workers-comp-lawyer-missouri.html\">"
        "Missouri workers&rsquo; comp lawyer</a>.</p>"
    ),
    "expungement": (
        "<p><strong>Expungement:</strong> sealing eligible misdemeanor and felony records "
        "&mdash; see <a href=\"expungement-lawyer-missouri.html\">Missouri expungement "
        "attorney</a>.</p>"
    ),
    "license": (
        "<p><strong>License restoration:</strong> hardship petitions and full reinstatement "
        "&mdash; see <a href=\"license-restoration-missouri.html\">license restoration in "
        "Missouri</a>.</p>"
    ),
}

# Per-page practice-area ordering — varies by city tilt.
PRACTICE_ORDER = {
    "senior":   ["estate", "personal_injury", "traffic", "workers", "criminal", "dwi", "expungement", "license"],
    "criminal": ["criminal", "dwi", "traffic", "personal_injury", "expungement", "license", "workers", "estate"],
    "workers":  ["workers", "personal_injury", "traffic", "estate", "criminal", "dwi", "expungement", "license"],
    "injury":   ["personal_injury", "traffic", "workers", "dwi", "criminal", "estate", "expungement", "license"],
    "mixed":    ["personal_injury", "criminal", "dwi", "traffic", "workers", "estate", "expungement", "license"],
}


# ---------------------------------------------------------------- footer block

FOOTER_AREAS_STRIP = """    <div class=\"foot-areas\">
      <div class=\"foot-areas-head\"><h5>Areas Served &middot; St. Louis Metro</h5><a href=\"locations.html\" class=\"foot-areas-all\">View all 55+ locations &rarr;</a></div>
      <div class=\"foot-areas-cols\">
        <ul><li class=\"foot-areas-h\">North County</li><li><a href=\"florissant-mo-attorney.html\">Florissant</a></li><li><a href=\"hazelwood-mo-attorney.html\">Hazelwood</a></li><li><a href=\"bellefontaine-neighbors-mo-attorney.html\">Bellefontaine Neighbors</a></li><li><a href=\"ferguson-mo-attorney.html\">Ferguson</a></li><li><a href=\"jennings-mo-attorney.html\">Jennings</a></li><li><a href=\"dellwood-mo-attorney.html\">Dellwood</a></li><li><a href=\"normandy-mo-attorney.html\">Normandy</a></li><li><a href=\"locations.html#north-county\" class=\"foot-areas-more\">&hellip;and 8 more</a></li></ul>
        <ul><li class=\"foot-areas-h\">Mid &amp; West County</li><li><a href=\"clayton-mo-attorney.html\">Clayton</a></li><li><a href=\"ladue-mo-attorney.html\">Ladue</a></li><li><a href=\"frontenac-mo-attorney.html\">Frontenac</a></li><li><a href=\"town-and-country-mo-attorney.html\">Town &amp; Country</a></li><li><a href=\"chesterfield-mo-attorney.html\">Chesterfield</a></li><li><a href=\"manchester-mo-attorney.html\">Manchester</a></li><li><a href=\"olivette-mo-attorney.html\">Olivette</a></li><li><a href=\"locations.html#mid-west\" class=\"foot-areas-more\">&hellip;and 9 more</a></li></ul>
        <ul><li class=\"foot-areas-h\">South &amp; Southwest</li><li><a href=\"kirkwood-mo-attorney.html\">Kirkwood</a></li><li><a href=\"webster-groves-mo-attorney.html\">Webster Groves</a></li><li><a href=\"crestwood-mo-attorney.html\">Crestwood</a></li><li><a href=\"sunset-hills-mo-attorney.html\">Sunset Hills</a></li><li><a href=\"affton-mo-attorney.html\">Affton</a></li><li><a href=\"eureka-mo-attorney.html\">Eureka</a></li><li><a href=\"valley-park-mo-attorney.html\">Valley Park</a></li><li><a href=\"locations.html#south\" class=\"foot-areas-more\">&hellip;and 3 more</a></li></ul>
        <ul><li class=\"foot-areas-h\">St. Charles, Jefferson &amp; the City</li><li><a href=\"st-louis-city-attorney.html\">St. Louis City</a></li><li><a href=\"st-charles-county-attorney.html\">St. Charles County</a></li><li><a href=\"jefferson-county-attorney.html\">Jefferson County</a></li><li><a href=\"st-peters-mo-attorney.html\">St. Peters</a></li><li><a href=\"ofallon-mo-attorney.html\">O&rsquo;Fallon</a></li><li><a href=\"arnold-mo-attorney.html\">Arnold</a></li><li><a href=\"festus-mo-attorney.html\">Festus</a></li><li><a href=\"locations.html#counties\" class=\"foot-areas-more\">&hellip;and 11 more</a></li></ul>
      </div>
    </div>
"""


def build_practice_section(order_key):
    order = PRACTICE_ORDER[order_key]
    return "\n      ".join(PRACTICE_BLOCKS[k] for k in order)


def build_courts(courts):
    """Render the courts grid with 2 or 3 cards."""
    parts = []
    for eb, name, addr, body in courts:
        parts.append(f"""      <div class=\"court-card\">
        <span class=\"court-card-eb\">{eb}</span>
        <h3 class=\"court-card-name\">{name}</h3>
        <p class=\"court-card-addr\">{addr}</p>
        <p class=\"court-card-body\">{body}</p>
      </div>""")
    return "\n".join(parts)


def build_local_paragraphs(paragraphs):
    return "\n      ".join(f"<p>{p}</p>" for p in paragraphs)


# ---------------------------------------------------------------- main template

PAGE = """<!doctype html>
<html lang=\"en\">
<head>
<meta charset=\"utf-8\">
<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">
<meta name=\"referrer\" content=\"strict-origin-when-cross-origin\">
<title>{name}, MO Attorney &mdash; David Naumann &amp; Associates &middot; {title_kicker}</title>
<meta name=\"description\" content=\"{meta_desc}\">
<meta name=\"theme-color\" content=\"#0f1d33\">
<meta name=\"robots\" content=\"index, follow, max-image-preview:large\">
<meta name=\"author\" content=\"David L. Naumann\">
<link rel=\"icon\" type=\"image/png\" sizes=\"32x32\" href=\"assets/img/favicon-32.png\">
<link rel=\"icon\" type=\"image/png\" sizes=\"16x16\" href=\"assets/img/favicon-16.png\">
<link rel=\"icon\" type=\"image/png\" sizes=\"192x192\" href=\"assets/img/favicon-192.png\">
<link rel=\"apple-touch-icon\" sizes=\"180x180\" href=\"assets/img/apple-touch-icon.png\">
<link rel=\"manifest\" href=\"assets/img/site.webmanifest\">
<meta name=\"apple-mobile-web-app-title\" content=\"Naumann Law\">
<meta name=\"application-name\" content=\"David Naumann &amp; Associates\">
<meta name=\"msapplication-TileColor\" content=\"#0f1d33\">
<meta name=\"msapplication-TileImage\" content=\"assets/img/favicon-192.png\">
<link rel=\"canonical\" href=\"https://www.davidnaumannlaw.com/{slug}-mo-attorney.html\">
<meta property=\"og:type\" content=\"website\">
<meta property=\"og:title\" content=\"{name}, MO Attorney &mdash; David Naumann &amp; Associates\">
<meta property=\"og:description\" content=\"{og_desc}\">
<meta property=\"og:url\" content=\"https://www.davidnaumannlaw.com/{slug}-mo-attorney.html\">
<meta property=\"og:image\" content=\"https://www.davidnaumannlaw.com/assets/img/apple-touch-icon.png\">
<meta property=\"og:site_name\" content=\"David Naumann &amp; Associates\">
<meta name=\"twitter:card\" content=\"summary_large_image\">
<meta name=\"twitter:title\" content=\"{name}, MO Attorney &mdash; David Naumann &amp; Associates\">
<meta name=\"twitter:description\" content=\"{tw_desc}\">
<meta name=\"twitter:image\" content=\"https://www.davidnaumannlaw.com/assets/img/apple-touch-icon.png\">
<script type=\"application/ld+json\">
{json_ld}
</script>
<link rel=\"preconnect\" href=\"https://fonts.googleapis.com\">
<link rel=\"preconnect\" href=\"https://fonts.gstatic.com\" crossorigin>
<link rel=\"preload\" as=\"style\" href=\"https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght,SOFT@0,9..144,300..700,30..100;1,9..144,300..700,30..100&family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap\"><link rel=\"stylesheet\" media=\"print\" onload=\"this.media='all'\" href=\"https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght,SOFT@0,9..144,300..700,30..100;1,9..144,300..700,30..100&family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap\"><noscript><link rel=\"stylesheet\" href=\"https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght,SOFT@0,9..144,300..700,30..100;1,9..144,300..700,30..100&family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap\"></noscript>
<link rel=\"stylesheet\" href=\"assets/css/styles.css\">
<style id=\"page-loader-css\">
.page-loader{{position:fixed;inset:0;z-index:99999;background:#0f1d33;display:flex;align-items:center;justify-content:center;flex-direction:column;gap:28px;opacity:1;pointer-events:none;transition:opacity 0.55s cubic-bezier(0.4,0,0.2,1)}}
.page-loader.done{{opacity:0;pointer-events:none}}
.page-loader-logo{{width:260px;height:auto;opacity:0;transform:translateY(8px);animation:plLogoIn 0.7s cubic-bezier(0.2,0.7,0.2,1) 0.05s forwards}}
.page-loader-bar{{width:260px;height:1px;background:rgba(255,255,255,0.08);position:relative;overflow:hidden;opacity:0;animation:plLogoIn 0.5s ease 0.35s forwards}}
.page-loader-bar::after{{content:'';position:absolute;inset:0;background:#c9a66b;transform:scaleX(0);transform-origin:left;animation:plBar 1.4s cubic-bezier(0.4,0,0.2,1) 0.45s forwards}}
@keyframes plLogoIn{{to{{opacity:1;transform:translateY(0)}}}}
@keyframes plBar{{to{{transform:scaleX(1)}}}}
html.loader-skip .page-loader{{display:none!important}}
@media (prefers-reduced-motion:reduce){{.page-loader-logo,.page-loader-bar{{animation:none;opacity:1;transform:none}}.page-loader-bar::after{{animation:none;transform:scaleX(1)}}}}
</style>
<script>(function(){{try{{if(sessionStorage.getItem('dnl_visited')){{document.documentElement.classList.add('loader-skip')}}}}catch(e){{}}}})();</script>
</head>
<body>
<div class=\"page-loader\" id=\"page-loader\" aria-hidden=\"true\"><img src=\"assets/img/logo-color.webp\" alt=\"\" class=\"page-loader-logo\" width=\"260\" height=\"260\" decoding=\"async\" fetchpriority=\"high\" aria-hidden=\"true\"><div class=\"page-loader-bar\"></div></div>
<a class=\"skip\" href=\"#main\">Skip to content</a>
<div class=\"scroll-prog\" id=\"scroll-prog\" aria-hidden=\"true\"></div>
<header class=\"site-header\" id=\"hdr\"><div class=\"header-inner\">
    <a class=\"brand\" href=\"index.html\"><span class=\"brand-mark\"><img src=\"assets/img/mark-brass.webp\" alt=\"\" loading=\"eager\" decoding=\"async\" width=\"64\" height=\"64\" aria-hidden=\"true\"></span><span class=\"brand-text\"><span class=\"brand-name\">David L. Naumann &amp; Associates</span><span class=\"brand-tag\">Attorneys at Law</span></span></a><nav class=\"nav-primary\" aria-label=\"Primary\"><a href=\"index.html\">Home</a><a href=\"about.html\">About</a><a href=\"practice-areas.html\">Practice</a><a href=\"results.html\">Results</a><a href=\"blog.html\">Articles</a><a href=\"faq.html\">FAQ</a><a href=\"glossary.html\">Glossary</a><a href=\"contact.html\">Contact</a></nav>
    <div class=\"header-cta\"><button type=\"button\" class=\"nav-search\" aria-label=\"Open search\" data-search-open><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\"><circle cx=\"11\" cy=\"11\" r=\"7\"></circle><path d=\"m20 20-3.5-3.5\"></path></svg></button><a href=\"tel:3148319350\" class=\"header-tel\" aria-label=\"Call David Naumann and Associates at (314) 831-9350\">
        <span class=\"header-tel-icon\" aria-hidden=\"true\"><svg viewBox=\"0 0 24 24\"><path d=\"M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z\"/></svg></span>
        <span class=\"header-tel-text\"><span class=\"header-tel-eb\">Free Consultation</span><span class=\"header-tel-num\">(314) 831-9350</span></span>
      </a><a href=\"tel:3148319350\" class=\"nav-tel-mobile\" aria-label=\"Call (314) 831-9350\"><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\"><path d=\"M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z\"/></svg></a><button class=\"nav-toggle\" aria-label=\"Open navigation\"><svg width=\"18\" height=\"18\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.5\"><path d=\"M3 7h18M3 17h18\"/></svg></button></div>
  </div>
</header>
<div class=\"mob-nav\" id=\"mob-nav\" aria-hidden=\"true\">
  <div class=\"mob-nav-head\"><span class=\"brand-name t-paper\">David Naumann &amp; Associates</span><button class=\"mob-nav-close\" aria-label=\"Close navigation\"><svg width=\"20\" height=\"20\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.5\"><path d=\"M6 6l12 12M18 6L6 18\"/></svg></button></div>
  <ul><li><a href=\"index.html\">Home</a></li><li><a href=\"about.html\">About</a></li><li><a href=\"practice-areas.html\">Practice Areas</a></li><li><a href=\"results.html\">Results</a></li><li><a href=\"blog.html\">Articles</a></li><li><a href=\"faq.html\">FAQ</a></li><li><a href=\"glossary.html\">Legal Terms</a></li><li><a href=\"contact.html\">Contact</a></li></ul>
  <div class=\"mob-nav-foot\"><a href=\"tel:3148319350\">(314) 831-9350</a><span>580 N. U.S. Hwy 67, Ste. 4 &middot; Florissant, MO 63031</span></div>
</div>
<main id=\"main\">
<section class=\"page-hero\">
  <div class=\"container\">
    <span class=\"eyebrow t-brass\">{eyebrow}</span>
    <h1>{h1_a}<br><em>{h1_b}</em></h1>
    <p class=\"lead read-w\">{hero_lead}</p>
  </div>
</section>
<section class=\"trust-row\" aria-label=\"At a glance\">
  <div class=\"trust-row-inner\">
    <div class=\"trust-item\"><div><strong>49 Years</strong><span class=\"label\">Same Office &middot; Same Phone</span></div></div>
    <div class=\"trust-divider\"></div>
    <div class=\"trust-item\"><div><strong>{trust_metric_a}</strong><span class=\"label\">{trust_metric_b}</span></div></div>
    <div class=\"trust-divider\"></div>
    <div class=\"trust-item\"><div><strong>Free</strong><span class=\"label\">Initial Consultation &middot; Same-Day Reply</span></div></div>
  </div>
</section>
<section class=\"section\">
  <div class=\"container\">
    <div class=\"section-head reveal\"><div><span class=\"eyebrow\">{from_eyebrow}</span><h2>{from_h2_a}<br><em class=\"serif-em\">{from_h2_b}</em></h2></div><div><p class=\"lead\">{from_lead}</p></div></div>
  </div>
</section>
<section class=\"section dark\">
  <div class=\"container\">
    <div class=\"section-head reveal\">
      <div><span class=\"eyebrow\">The Courts</span><h2>Where {name}<br><em class=\"serif-em\">cases get decided.</em></h2></div>
      <div><p class=\"lead\">{courts_lead}</p></div>
    </div>
    <div class=\"courts-grid reveal mt-l\">
{courts_html}
    </div>
  </div>
</section>
<section class=\"section\">
  <div class=\"container\">
    <div class=\"section-head reveal\"><div><span class=\"eyebrow\">{practice_eyebrow}</span><h2>{practice_h2_a}<br><em class=\"serif-em t-brass-d\">{practice_h2_b}</em></h2></div><div><p class=\"lead\">{practice_lead}</p></div></div>
    <div class=\"prose reveal mt-l\">
      {practice_html}
    </div>
  </div>
</section>
<section class=\"section bone\">
  <div class=\"container\">
    <div class=\"section-head reveal\"><div><span class=\"eyebrow\">{local_eyebrow}</span><h2>{local_h2_a}<br><em class=\"serif-em\">{local_h2_b}</em></h2></div></div>
    <div class=\"prose reveal\" style=\"margin-top:48px;max-width:72ch;\">
      {local_paragraphs}
      <blockquote style=\"border-left:3px solid var(--brass);padding:24px 32px;margin:48px 0;font-family:var(--serif);font-style:italic;font-size:21px;line-height:1.5;color:var(--ink);\">{pull_quote}</blockquote>
    </div>
  </div>
</section>
<section class=\"cta-section\">
  <div class=\"cta-inner reveal\">
    <span class=\"cta-eb\">{cta_eb}</span>
    <h2 class=\"cta-h\">{cta_h_a}<br><em>{cta_h_b}</em></h2>
    <a class=\"cta-phone\" href=\"tel:3148319350\">(314) 831-9350</a>
    <div class=\"cta-foot\"><span>Most calls returned the same business day</span></div>
  </div>
</section>
</main>
<footer class=\"site-footer\">
  <div class=\"container\">
    <div class=\"foot-grid\">
      <div class=\"foot-brand\">
        <a class=\"brand\" href=\"index.html\"><span class=\"brand-mark\"><img src=\"assets/img/mark-brass.webp\" alt=\"\" loading=\"lazy\" decoding=\"async\" width=\"64\" height=\"64\" aria-hidden=\"true\"></span><span class=\"brand-text\"><span class=\"brand-name\">David L. Naumann &amp; Associates</span></span></a>
        <p class=\"foot-tag\">Counsel that earned its reputation the only way that matters &mdash; case by case, client by client.</p>
        <a href=\"tel:3148319350\" class=\"foot-brand-cta\"><span class=\"foot-brand-cta-eb\">Free Consultation</span><span class=\"foot-brand-cta-num\">(314) 831-9350</span></a>
      </div>
      <div class=\"foot-col\"><h5>Practice</h5><ul>
        <li><a href=\"personal-injury-lawyer-missouri.html\">Personal Injury</a></li>
        <li><a href=\"car-accident-lawyer-missouri.html\" class=\"foot-sub\">Car Accidents</a></li>
        <li><a href=\"truck-accident-lawyer-missouri.html\" class=\"foot-sub\">Truck Accidents</a></li>
        <li><a href=\"wrongful-death-attorney-missouri.html\" class=\"foot-sub\">Wrongful Death</a></li>
        <li><a href=\"criminal-defense-lawyer-missouri.html\">Criminal Defense</a></li>
        <li><a href=\"dwi-lawyer-missouri.html\">DWI / DUI Defense</a></li>
        <li><a href=\"workers-comp-lawyer-missouri.html\">Workers&rsquo; Comp</a></li>
        <li><a href=\"traffic-ticket-lawyer-missouri.html\">Traffic Tickets</a></li>
        <li><a href=\"estate-planning-lawyer-missouri.html\">Estate Planning</a></li>
        <li><a href=\"practice-areas.html\" class=\"foot-more\">All practice areas &rarr;</a></li>
      </ul></div>
      <div class=\"foot-col\"><h5>Firm</h5><ul>
        <li><a href=\"about.html\">About David</a></li>
        <li><a href=\"results.html\">Case Results</a></li>
        <li><a href=\"results.html#reviews\">Reviews</a></li>
        <li><a href=\"contact.html\">Contact</a></li>
      </ul></div>
      <div class=\"foot-col\"><h5>Resources</h5><ul>
        <li><a href=\"blog.html\">Articles</a></li>
        <li><a href=\"glossary.html\">Legal Glossary</a></li>
        <li><a href=\"faq.html\">FAQ</a></li>
        <li><a href=\"missouri-statute-of-limitations-checker.html\">SOL Checker</a></li>
        <li><a href=\"locations.html\">All Locations</a></li>
        <li><a href=\"sitemap.html\">Sitemap</a></li>
      </ul></div>
      <address class=\"foot-contact\">
        <h5>Contact</h5>
        <div><strong>Office</strong>580 N. U.S. Highway 67, Ste. 4<br>Florissant, MO 63031</div>
        <div><strong>Phone</strong><a href=\"tel:3148319350\">(314) 831-9350</a></div>
        <div><strong>Fax</strong>314&middot;831&middot;5809</div>
        <div><strong>Hours</strong>Mon&ndash;Fri &middot; 9:00 AM &ndash; 5:00 PM<br>Sat &middot; 10:00 AM &ndash; 12:00 PM<br>Sun &middot; By appointment only</div>
      </address>
    </div>
{footer_areas}    <div class=\"foot-legal\">
      <div class=\"foot-legal-fineprint\">
        <span class=\"foot-legal-eb\">Attorney Advertising</span>
        <p>Contacting our firm does not create an attorney-client relationship. We will not represent you unless we agree in writing. Please do not send confidential or time-sensitive information before we have accepted your case. Information on this site is general in nature and does not constitute legal advice. Past results do not guarantee future outcomes.</p>
      </div>
      <div class=\"foot-legal-bar\">
        <span class=\"foot-legal-copy\">&copy; 2026 David Naumann &amp; Associates &middot; Attorneys at Law</span>
        <nav class=\"foot-legal-links\" aria-label=\"Legal\">
          <a href=\"privacy-policy.html\">Privacy</a><span class=\"sep\">&middot;</span>
          <a href=\"terms.html\">Terms</a><span class=\"sep\">&middot;</span>
          <a href=\"disclaimer.html\">Disclaimer</a><span class=\"sep\">&middot;</span>
          <a href=\"sitemap.html\">Sitemap</a>
        </nav>
      </div>
    </div>
  </div>
</footer>
<script src=\"assets/js/main.js\"></script>
<a href=\"tel:3148319350\" class=\"fab-call\" aria-label=\"Call David Naumann &amp; Associates\"><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\"><path d=\"M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z\"/></svg><span class=\"fab-tip\">Call &middot; Free Consultation</span></a>
<nav class=\"mob-cta\" aria-label=\"Quick contact\">
  <a href=\"tel:3148319350\" class=\"mob-cta-call\"><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\"><path d=\"M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z\"/></svg> Call Now</a>

</nav>

<div class=\"search-modal\" id=\"search-modal\" role=\"dialog\" aria-modal=\"true\" aria-labelledby=\"search-modal-eb\" hidden>
  <div class=\"search-modal-inner\">
    <div class=\"search-modal-head\">
      <span class=\"search-modal-eb\" id=\"search-modal-eb\">Search the firm</span>
      <span class=\"search-modal-eb-rule\" aria-hidden=\"true\"></span>
      <button type=\"button\" class=\"search-modal-close\" aria-label=\"Close search\" data-search-close>
        <svg viewBox=\"0 0 24 24\" aria-hidden=\"true\"><path d=\"M6 6l12 12M18 6 6 18\"/></svg>
      </button>
    </div>
    <div class=\"search-modal-form\">
      <span class=\"search-modal-icon\" aria-hidden=\"true\">
        <svg viewBox=\"0 0 24 24\"><circle cx=\"11\" cy=\"11\" r=\"7\"></circle><path d=\"m20 20-3.5-3.5\"></path></svg>
      </span>
      <input type=\"search\" class=\"search-modal-input\" id=\"search-modal-input\" placeholder=\"Articles, glossary terms, practice areas&hellip;\" autocomplete=\"off\" data-search-input>
    </div>
    <div class=\"search-results\" id=\"search-results\" data-url-prefix=\"\"></div>
    <div class=\"search-modal-foot\">
      <span>Try</span>
      <a href=\"blog.html\">Articles</a>
      <a href=\"glossary.html\">Glossary</a>
      <a href=\"practice-areas.html\">Practice areas</a>
      <a href=\"missouri-statute-of-limitations-checker.html\">SOL Checker</a>
      <span style=\"margin-left:auto;font-weight:500;letter-spacing:0.14em;text-transform:uppercase;color:var(--muted-l);\">Press <kbd>Enter</kbd> to open first result</span>
    </div>
  </div>
</div>

<script src=\"assets/js/search-index.js\"></script>
<script>(function(){{
  var modal = document.getElementById('search-modal');
  if (!modal) return;
  var input = document.getElementById('search-modal-input');
  var results = document.getElementById('search-results');
  var prefix = (results && results.getAttribute('data-url-prefix')) || '';
  var index = window.__DNL_SEARCH_INDEX__ || [];
  var activeIdx = -1;
  function open(){{
    modal.hidden = false;
    requestAnimationFrame(function(){{ modal.classList.add('open'); }});
    setTimeout(function(){{ if (input) input.focus(); }}, 60);
    document.body.style.overflow = 'hidden';
  }}
  function close(){{
    modal.classList.remove('open');
    setTimeout(function(){{ modal.hidden = true; }}, 280);
    document.body.style.overflow = '';
    if (input) input.value = '';
    if (results) results.innerHTML = '';
    activeIdx = -1;
  }}
  function escHtml(s){{ return s.replace(/[&<>\"']/g, function(c){{ return {{'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;',\"'\":'&#39;'}}[c]; }}); }}
  function escRe(s){{ return s.replace(/[.*+?^${{}}()|[\\]\\\\]/g, '\\\\$&'); }}
  function highlight(text, query){{
    if (!query) return escHtml(text);
    var re = new RegExp('(' + escRe(query) + ')', 'ig');
    return escHtml(text).replace(re, '<mark>$1</mark>');
  }}
  function score(item, q){{
    var t = (item.title||'').toLowerCase();
    var d = (item.desc||'').toLowerCase();
    var h = (item.h1||'').toLowerCase();
    var s = (item.section||'').toLowerCase();
    var Q = q.toLowerCase();
    var sc = 0;
    if (t.indexOf(Q) === 0) sc += 100;
    else if (t.indexOf(Q) > -1) sc += 60;
    if (h.indexOf(Q) > -1) sc += 30;
    if (d.indexOf(Q) > -1) sc += 15;
    if (s.indexOf(Q) > -1) sc += 5;
    var words = Q.split(/\\s+/).filter(Boolean);
    words.forEach(function(w){{
      if (w.length < 2) return;
      var bre = new RegExp('\\\\b' + escRe(w), 'i');
      if (bre.test(t)) sc += 15;
      if (bre.test(d)) sc += 6;
    }});
    return sc;
  }}
  function render(query){{
    if (!results) return;
    activeIdx = -1;
    if (!query || query.length < 2) {{ results.innerHTML = ''; return; }}
    var matches = [];
    for (var i = 0; i < index.length; i++) {{
      var sc = score(index[i], query);
      if (sc > 0) matches.push({{ item: index[i], score: sc }});
    }}
    matches.sort(function(a,b){{ return b.score - a.score; }});
    matches = matches.slice(0, 8);
    if (!matches.length) {{
      results.innerHTML = '<div class=\"search-empty\">No matches for &ldquo;' + escHtml(query) + '&rdquo;.</div>';
      return;
    }}
    var html = matches.map(function(m, i){{
      var it = m.item;
      var url = prefix + it.url;
      return '<a class=\"search-result\" href=\"' + url + '\" data-idx=\"' + i + '\">' +
        '<span class=\"search-result-section\">' + escHtml(it.section) + '</span>' +
        '<span class=\"search-result-body\">' +
          '<span class=\"search-result-title\">' + highlight(it.title, query) + '</span>' +
          (it.desc ? '<span class=\"search-result-desc\">' + highlight(it.desc, query) + '</span>' : '') +
        '</span>' +
      '</a>';
    }}).join('');
    results.innerHTML = html;
    activeIdx = 0;
    var first = results.querySelector('.search-result');
    if (first) first.classList.add('is-active');
  }}
  function moveActive(delta){{
    if (!results) return;
    var items = results.querySelectorAll('.search-result');
    if (!items.length) return;
    items[activeIdx] && items[activeIdx].classList.remove('is-active');
    activeIdx = (activeIdx + delta + items.length) % items.length;
    items[activeIdx].classList.add('is-active');
    items[activeIdx].scrollIntoView({{ block: 'nearest' }});
  }}
  function openActive(){{
    if (!results) return;
    var items = results.querySelectorAll('.search-result');
    if (items[activeIdx]) {{ window.location.href = items[activeIdx].getAttribute('href'); }}
  }}
  document.querySelectorAll('[data-search-open]').forEach(function(b){{ b.addEventListener('click', open); }});
  document.querySelectorAll('[data-search-close]').forEach(function(b){{ b.addEventListener('click', close); }});
  modal.addEventListener('click', function(e){{ if (e.target === modal) close(); }});
  document.addEventListener('keydown', function(e){{
    if (e.key === 'Escape' && !modal.hidden) close();
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {{
      e.preventDefault();
      if (modal.hidden) open(); else close();
    }}
  }});
  if (input) {{
    input.addEventListener('input', function(){{ render(input.value.trim()); }});
    input.addEventListener('keydown', function(e){{
      if (e.key === 'ArrowDown') {{ e.preventDefault(); moveActive(1); }}
      else if (e.key === 'ArrowUp') {{ e.preventDefault(); moveActive(-1); }}
      else if (e.key === 'Enter') {{ e.preventDefault(); openActive(); }}
    }});
  }}
}})();</script>
</body>
</html>
"""


def hero_lead_for(city):
    """Produce a unique hero lead from city-specific seed text."""
    return f"{city['name']} is one of the {city['eyebrow'].split('·')[-1].strip()} cities we cover from the Florissant office. {city['from_lead']} {' '.join(city['local_paragraphs'][0].split('. ')[:1])}."


def build_json_ld(city):
    """Construct schema graph with LegalService + BreadcrumbList."""
    url = f"https://www.davidnaumannlaw.com/{city['slug']}-mo-attorney.html"
    graph = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": ["LegalService", "LocalBusiness"],
                "@id": f"{url}#firm",
                "name": "David Naumann & Associates",
                "description": city["meta_desc"].replace("&amp;", "&"),
                "url": url,
                "telephone": "+1-314-831-9350",
                "faxNumber": "+1-314-831-5809",
                "address": {
                    "@type": "PostalAddress",
                    "streetAddress": "580 N. U.S. Highway 67, Ste. 4",
                    "addressLocality": "Florissant",
                    "addressRegion": "MO",
                    "postalCode": "63031",
                    "addressCountry": "US",
                },
                "areaServed": {"@type": "City", "name": city["schema_area"]},
                "openingHoursSpecification": [
                    {"@type": "OpeningHoursSpecification",
                     "dayOfWeek": ["Monday", "Tuesday", "Wednesday",
                                   "Thursday", "Friday"],
                     "opens": "09:00", "closes": "17:00"},
                    {"@type": "OpeningHoursSpecification",
                     "dayOfWeek": "Saturday",
                     "opens": "10:00", "closes": "12:00"},
                ],
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home",
                     "item": "https://www.davidnaumannlaw.com/"},
                    {"@type": "ListItem", "position": 2, "name": "Areas Served",
                     "item": "https://www.davidnaumannlaw.com/locations.html"},
                    {"@type": "ListItem", "position": 3, "name": city["name"],
                     "item": url},
                ],
            },
        ],
    }
    return json.dumps(graph, indent=2, ensure_ascii=False)


def build_page(city):
    courts_html = build_courts(city["courts"])
    practice_html = build_practice_section(city["practice_lead_order"])
    local_paragraphs = build_local_paragraphs(city["local_paragraphs"])
    hero_lead = city["local_paragraphs"][0]  # use the first body paragraph
    json_ld = build_json_ld(city)
    return PAGE.format(
        slug=city["slug"],
        name=city["name"],
        title_kicker=city["title_kicker"],
        meta_desc=city["meta_desc"],
        og_desc=city["og_desc"],
        tw_desc=city["tw_desc"],
        json_ld=json_ld,
        eyebrow=city["eyebrow"],
        h1_a=city["h1_a"],
        h1_b=city["h1_b"],
        hero_lead=hero_lead,
        trust_metric_a=city["trust_metric"][0],
        trust_metric_b=city["trust_metric"][1],
        from_eyebrow=city["from_eyebrow"],
        from_h2_a=city["from_h2_a"],
        from_h2_b=city["from_h2_b"],
        from_lead=city["from_lead"],
        courts_lead=city["courts_lead"],
        courts_html=courts_html,
        practice_eyebrow=city["practice_eyebrow"],
        practice_h2_a=city["practice_h2_a"],
        practice_h2_b=city["practice_h2_b"],
        practice_lead=city["practice_lead"],
        practice_html=practice_html,
        local_eyebrow=city["local_eyebrow"],
        local_h2_a=city["local_h2_a"],
        local_h2_b=city["local_h2_b"],
        local_paragraphs=local_paragraphs,
        pull_quote=city["pull_quote"],
        cta_eb=city["cta_eb"],
        cta_h_a=city["cta_h_a"],
        cta_h_b=city["cta_h_b"],
        footer_areas=FOOTER_AREAS_STRIP,
    )


def main():
    written = 0
    word_counts = []
    for city in CITIES:
        html = build_page(city)
        # Approximate body-content word count
        import re
        main_match = re.search(r"<main[^>]*>(.*?)</main>", html, re.DOTALL)
        body = main_match.group(1) if main_match else ""
        # Strip tags
        text = re.sub(r"<[^>]+>", " ", body)
        text = re.sub(r"\s+", " ", text)
        wc = len(text.split())
        word_counts.append((city["slug"], wc))
        out_path = os.path.join(ROOT, f"{city['slug']}-mo-attorney.html")
        safe_write(out_path, html, kind="html")
        written += 1
    print(f"wrote {written} city pages")
    for s, w in word_counts:
        print(f"  {s}: {w} words")
    if word_counts:
        print(f"word count range: {min(w for _,w in word_counts)} - {max(w for _,w in word_counts)}")


if __name__ == "__main__":
    main()
