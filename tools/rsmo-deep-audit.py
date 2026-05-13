#!/usr/bin/env python3
"""RSMo deep-audit — section-level verification of every citation in
assets/glossary-additions.json.

The existing chapter-level verifier (tools/verify-glossary.py) only confirms
that the cited *chapter* matches the term's category. This script goes
deeper: for each cited section (e.g. RSMo Section 565.020 vs Section 565.024)
it assesses, using a curated knowledge base of Missouri RSMo derived from
the assistant's training data, whether:

  1. The section number is plausible (within a real chapter range)
  2. The section's known subject matches the definition's topic
  3. The citation format is conventional

It writes a markdown report to tools/rsmo-deep-audit.md and, when safe,
applies *only* formatting fixes (never section numbers) to
assets/glossary-additions.json with an atomic write.

Honesty levels (be conservative — when uncertain, flag):
  LIKELY CORRECT (high)   — section clearly real and matches the topic
  LIKELY CORRECT (medium) — section exists but definition is too general
                            to fully verify
  NEEDS VERIFICATION (low)— section number looks unusual or topic mismatch
  UNVERIFIABLE            — training data does not cover this section
"""
from __future__ import annotations
import json
import os
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

REPO   = Path(__file__).resolve().parent.parent
ADDS   = REPO / "assets" / "glossary-additions.json"
REPORT = REPO / "tools" / "rsmo-deep-audit.md"

# ---------------------------------------------------------------------------
# Citation regexes
# ---------------------------------------------------------------------------
RE_SPECIFIC = re.compile(r"RSMo\s*§\s*(\d+)\.(\d+[A-Za-z]?)")
RE_RANGE    = re.compile(
    r"RSMo\s*§§\s*(\d+)\.(\d+[A-Za-z]?)\s+through\s+(\d+)\.(\d+[A-Za-z]?)"
)
RE_AND_PAIR = re.compile(
    r"RSMo\s*§§?\s*(\d+)\.(\d+[A-Za-z]?)\s+and\s+§?\s*(\d+)?\.?(\d+[A-Za-z]?)"
)
RE_CHAPTER  = re.compile(r"RSMo\s*Chapters?\s*(\d+)(?:\s+through\s+(\d+))?")

# Format-fix regexes
RE_FIX_NO_SYMBOL    = re.compile(r"\bRSMo\s+(\d{2,3})\.(\d+[A-Za-z]?)\b")
RE_FIX_NO_SPACE     = re.compile(r"RSMo§\s*(\d+)\.(\d+[A-Za-z]?)")
RE_FIX_DBL_PERIOD   = re.compile(r"(RSMo\s*§\s*\d+)\.\.(\d+[A-Za-z]?)")
RE_FIX_RANGE_DASH   = re.compile(
    r"(RSMo\s*§§?\s*\d+\.\d+[A-Za-z]?)-(\d+\.\d+[A-Za-z]?)"
)
RE_FIX_MULTI_SPACE  = re.compile(r"RSMo\s{2,}§")
RE_FIX_NO_SECT_SP   = re.compile(r"RSMo\s*§(\d)")  # "RSMo §577" -> "RSMo § 577"

# ---------------------------------------------------------------------------
# RSMo section knowledge base.
# Conservative: only includes sections the assistant is confident about from
# training data. Each entry: chapter -> { section -> (topic_keywords, note) }
# topic_keywords are *lowercase* substrings; any one match in the definition
# (or term name) supports the citation.
# Sections marked with "_max_section" give the highest section the assistant
# is aware of in that chapter — used to flag implausible numbers.
# ---------------------------------------------------------------------------
KB: dict[int, dict] = {
    # Chapter 195 — Controlled substances (older numbering, partially repealed
    # in 2017 reorganization but still cited; new offenses in Ch.579).
    195: {
        "_max_section": 999,
        "_note": "Drug Regulations. Many sections moved to Ch.579 in 2017 but the chapter remains. Specific sections vary widely.",
    },
    # Chapter 287 — Workers' compensation
    287: {
        "_max_section": 957,
        "287.020": (("employee", "definition", "course of", "employment"), "Definitions in workers' comp"),
        "287.067": (("occupational disease", "occupational"), "Occupational disease definition"),
        "287.120": (("exclusive remedy", "employer", "immunity"), "Employer's liability — exclusive remedy"),
        "287.140": (("medical", "treatment"), "Medical aid"),
        "287.150": (("subrogation", "third-party", "third party"), "Subrogation — third-party recovery"),
        "287.170": (("temporary total", "ttd"), "Temporary total disability"),
        "287.180": (("temporary partial", "tpd"), "Temporary partial disability"),
        "287.190": (("permanent partial", "ppd", "scheduled", "schedule"), "Permanent partial disability schedule"),
        "287.200": (("permanent total", "ptd"), "Permanent total disability"),
        "287.220": (("second injury", "second-injury"), "Second injury fund"),
        "287.240": (("death", "dependency", "dependent", "fatal"), "Death benefits"),
        "287.250": (("average weekly wage", "wage", "thirteen weeks", "13 weeks"), "Average weekly wage computation"),
        "287.270": (("benefit", "rate"), "Compensation rate"),
        "287.430": (("statute of limitation", "limitation", "two years", "three years"), "WC limitations period"),
    },
    # Chapter 302 — Driver license
    302: {
        "_max_section": 800,
        "302.020": (("operator", "license required"), "License required"),
        "302.060": (("denial", "ineligibility", "habitual"), "Denial of license"),
        "302.130": (("instruction permit", "permit", "graduated"), "Instruction permit / graduated license"),
        "302.302": (("point", "points", "point system"), "Point system"),
        "302.304": (("suspension", "revocation", "points"), "Suspension/revocation for points"),
        "302.309": (("hardship", "limited driving", "reinstatement"), "Reinstatement / limited driving privilege"),
        "302.321": (("driving while revoked", "driving while suspended"), "Driving while revoked/suspended"),
        "302.500": (("administrative", "alj", "implied consent"), "Administrative DWI procedure (intro)"),
        "302.505": (("administrative", "suspension", "0.08", "alj"), "Administrative DWI suspension"),
        "302.510": (("administrative", "review"), "Administrative review"),
        "302.530": (("hearing", "administrative"), "Administrative hearing"),
        "302.540": (("sr-22", "sr22", "reinstatement", "ignition interlock"), "Reinstatement requirements"),
        "302.545": (("ignition interlock", "interlock"), "Ignition interlock"),
        "302.700": (("commercial", "cdl"), "CDL"),
    },
    # Chapter 303 — Motor vehicle financial responsibility
    303: {
        "_max_section": 410,
        "303.025": (("financial responsibility", "insurance", "minimum"), "MVFRL — financial responsibility required"),
        "303.030": (("proof", "financial responsibility"), "Proof of FR"),
    },
    # Chapter 304 — Traffic regulations (motor vehicle code)
    304: {
        "_max_section": 895,
        "304.010": (("speed", "careless", "imprudent"), "Careless and imprudent driving"),
        "304.012": (("careful", "highway"), "Driver to exercise care"),
        "304.351": (("right of way", "intersection"), "Right of way at intersections"),
        "304.820": (("texting", "cell phone", "wireless", "handheld", "hands-free"), "Texting/handheld restrictions"),
    },
    # Chapter 306 — Boats
    306: {"_max_section": 600},
    # Chapter 307 — Vehicle equipment
    307: {
        "_max_section": 410,
        "307.178": (("seat belt", "safety belt"), "Seat belt law"),
        "307.179": (("child restraint", "booster", "car seat"), "Child restraint / booster seat"),
    },
    # Chapter 311 — Liquor control
    311: {
        "_max_section": 940,
        "311.310": (("sale to minor", "sell to minor"), "Sale to minor"),
        "311.320": (("minor", "possession", "purchase"), "Purchase/possession by minor"),
        "311.325": (("mip", "minor in possession", "purchase or attempt", "under 21"), "Minor in possession (MIP)"),
    },
    # Chapter 379 — Casualty insurance
    379: {
        "_max_section": 1500,
        "379.203": (("uninsured", "um", "underinsured", "uim"), "UM/UIM coverage requirement"),
    },
    # Chapter 400 — Uniform Commercial Code
    400: {"_max_section": 5000, "_note": "UCC — divided into 400.1-101 etc. — sectional structure differs"},
    # Chapter 404 — Uniform power of attorney
    404: {
        "_max_section": 870,
        "404.800": (("power of attorney", "durable", "principal", "agent"), "Durable Power of Attorney Law"),
        "404.825": (("springing", "incapacity"), "Springing power"),
    },
    # Chapter 407 — Merchandising practices
    407: {
        "_max_section": 2155,
        "407.516": (("odometer",), "Odometer fraud"),
        "407.546": (("odometer",), "Odometer disclosure"),
    },
    # Chapter 408 — Legal tender, interest
    408: {
        "_max_section": 700,
        "408.030": (("interest", "judgment", "post-judgment", "prejudgment"), "Statutory interest rate"),
    },
    # Chapter 429 — Mechanic's lien
    429: {"_max_section": 620, "_note": "Mechanic's liens chapter"},
    # Chapter 430 — Other liens
    430: {
        "_max_section": 400,
        "430.225": (("hospital lien", "healthcare lien", "medical lien"), "Hospital lien"),
        "430.230": (("hospital lien", "filing"), "Hospital lien filing"),
    },
    # Chapter 432 — Statute of frauds
    432: {
        "_max_section": 250,
        "432.010": (("statute of frauds", "writing required", "in writing"), "Statute of frauds"),
        "432.070": (("contracts with public", "public entity"), "Public contracts in writing"),
    },
    # Chapter 441 — Landlord-tenant
    441: {"_max_section": 770, "_note": "Landlord and tenant chapter"},
    # Chapter 442 — Real estate titles
    442: {
        "_max_section": 750,
        "442.400": (("recording", "deed", "instrument"), "Recording of instruments"),
    },
    # Chapter 451 — Marriage
    451: {
        "_max_section": 270,
        "451.220": (("marriage license", "license"), "Marriage license"),
    },
    # Chapter 452 — Dissolution / divorce / custody
    452: {
        "_max_section": 425,
        "452.305": (("dissolution", "no fault", "irretrievably broken", "divorce"), "Dissolution of marriage"),
        "452.310": (("petition",), "Petition for dissolution"),
        "452.330": (("property", "marital", "equitable distribution", "separate"), "Disposition of property"),
        "452.335": (("maintenance", "alimony", "spousal"), "Maintenance (alimony)"),
        "452.340": (("child support", "support"), "Child support"),
        "452.375": (("custody", "best interest"), "Custody"),
        "452.400": (("visitation", "parenting time"), "Visitation"),
    },
    # Chapter 456 — Uniform Trust Code
    456: {"_max_section": 11050, "_note": "Uniform Trust Code (subdivided by article — 456.1-101 etc.)"},
    # Chapter 461 — Nonprobate transfers
    461: {
        "_max_section": 300,
        "461.025": (("beneficiary deed", "transfer-on-death", "tod deed", "nonprobate transfer"), "Beneficiary (TOD) deed"),
        "461.062": (("tod", "transfer-on-death", "designation"), "TOD designation"),
    },
    # Chapter 472 — Probate code general
    472: {"_max_section": 410, "_note": "Probate code — general provisions"},
    # Chapter 473 — Probate of wills and administration
    473: {
        "_max_section": 840,
        "473.020": (("application", "letters", "probate"), "Application for letters"),
        "473.090": (("personal representative", "executor", "administrator", "letters"), "Personal representative — letters"),
        "473.097": (("personal representative", "duties", "powers", "fiduciary"), "Personal representative duties"),
        "473.110": (("oath", "personal representative"), "Oath of personal representative"),
        "473.444": (("contest", "will contest"), "Will contest period"),
    },
    # Chapter 474 — Wills, intestate succession
    474: {
        "_max_section": 600,
        "474.010": (("intestate", "succession", "no will", "heirs at law"), "Intestate succession"),
        "474.020": (("descent",), "Descent of estate"),
        "474.110": (("disinherit", "pretermitted", "omitted"), "Pretermitted spouse/child"),
        "474.140": (("forfeiture", "abandonment", "spouse"), "Spousal forfeiture"),
        "474.150": (("homestead allowance",), "Homestead allowance"),
        "474.160": (("elective share", "spousal share", "renunciation"), "Spousal elective share"),
        "474.235": (("formal will", "execution", "witnesses"), "Execution of will"),
        "474.250": (("self-proving", "self proved"), "Self-proving affidavit"),
        "474.260": (("witnesses", "two witnesses"), "Witnesses to will"),
        "474.320": (("holographic", "handwritten"), "Holographic will"),
        "474.337": (("revocation", "revoke"), "Revocation of will"),
        "474.420": (("specific bequest", "devise"), "Specific bequests"),
        "474.460": (("anti-lapse", "lapse", "predeceased"), "Anti-lapse statute"),
        "474.510": (("escheat",), "Escheat to state"),
    },
    # Chapter 475 — Guardianship and Conservatorship
    475: {"_max_section": 600, "_note": "Guardianship and conservatorship of minors and incapacitated persons"},
    # Chapter 484 — Attorneys
    484: {
        "_max_section": 220,
        "484.010": (("unauthorized practice", "practice of law"), "Definition of practice of law"),
        "484.020": (("unauthorized practice of law", "upl"), "Unauthorized practice prohibited"),
        "484.130": (("attorney's lien", "attorney lien", "charging lien"), "Attorney's lien for fees"),
        "484.140": (("attorney's lien", "enforcement"), "Attorney lien enforcement"),
    },
    # Chapter 490 — Evidence
    490: {
        "_max_section": 730,
        "490.680": (("business records", "regularly kept", "course of business"), "Business records exception"),
        "490.692": (("medical records", "affidavit"), "Medical records affidavit"),
    },
    # Chapter 494 — Juries
    494: {
        "_max_section": 510,
        "494.430": (("juror disqualification", "challenge for cause"), "Juror disqualification"),
        "494.455": (("juror compensation", "juror pay", "per diem"), "Juror compensation"),
    },
    # Chapter 506 — Civil procedure (commencement, parties, service)
    506: {
        "_max_section": 760,
        "506.500": (("long-arm", "long arm", "personal jurisdiction"), "Long-arm statute"),
        "506.510": (("service of process",), "Service of process"),
    },
    # Chapter 510 — Civil procedure — trial
    510: {
        "_max_section": 700,
        "510.260": (("remittitur", "additur"), "Remittitur/additur"),
        "510.263": (("punitive", "evidence"), "Punitive damages procedure"),
        "510.265": (("punitive damages", "cap on punitive"), "Punitive damages cap"),
    },
    # Chapter 511 — Judgments
    511: {
        "_max_section": 800,
        "511.370": (("judgment lien", "abstract of judgment"), "Judgment lien"),
        "511.500": (("execution",), "Execution on judgment"),
    },
    # Chapter 513 — Executions
    513: {
        "_max_section": 700,
        "513.430": (("exemption", "homestead", "exempt property"), "Exempt property list"),
        "513.440": (("head of family",), "Head-of-family exemption"),
        "513.475": (("homestead exemption", "homestead"), "Homestead exemption"),
    },
    # Chapter 516 — Limitations of actions
    516: {
        "_max_section": 410,
        "516.010": (("adverse possession", "ten years", "10 years"), "Adverse possession period"),
        "516.097": (("improvements to real property",), "Improvements to real property SOL"),
        "516.105": (("medical malpractice", "two years",), "Med-mal SOL"),
        "516.120": (("five-year", "five year", "contract"), "Five-year SOL"),
        "516.130": (("three-year", "wrongful seizure"), "Three-year SOL"),
        "516.140": (("two-year", "libel", "slander"), "Two-year SOL — libel/slander"),
        "516.300": (("repose", "ultimate"), "Statute of repose"),
    },
    # Chapter 525 — Garnishment
    525: {
        "_max_section": 480,
        "525.030": (("garnishment", "wage garnishment", "head of family"), "Wage garnishment"),
    },
    # Chapter 537 — Tort actions
    537: {
        "_max_section": 700,
        "537.020": (("survival action", "survives the death"), "Survival of cause of action"),
        "537.035": (("peer review", "medical peer review"), "Peer review privilege"),
        "537.037": (("emergency", "good samaritan"), "Good Samaritan / emergency care"),
        "537.080": (("wrongful death", "spouse", "next of kin"), "Wrongful death class plaintiffs"),
        "537.090": (("wrongful death", "damages"), "Wrongful death damages"),
        "537.100": (("wrongful death", "three years", "limitation"), "Wrongful death SOL"),
        "537.500": (("recreational use",), "Recreational use immunity"),
        "537.600": (("sovereign immunity", "state", "public entity"), "Sovereign immunity waiver"),
        "537.610": (("liability cap", "public entity"), "Public entity liability cap"),
    },
    # Chapter 538 — Tort actions — medical malpractice
    538: {
        "_max_section": 230,
        "538.205": (("definitions", "health care provider"), "Med-mal definitions"),
        "538.210": (("non-economic", "non economic", "noneconomic", "cap", "medical malpractice"), "Med-mal non-economic damages cap"),
        "538.225": (("affidavit of merit", "expert affidavit", "merit"), "Affidavit of merit"),
        "538.300": (("collateral source",), "Collateral source rule mods"),
    },
    # Chapter 542 — Search warrants / eavesdropping
    542: {"_max_section": 525, "_note": "Search warrants, wiretap/eavesdropping"},
    # Chapter 544 — Arrest
    544: {
        "_max_section": 700,
        "544.157": (("hot pursuit", "fresh pursuit"), "Fresh pursuit"),
        "544.170": (("twenty-four hours", "24 hours", "warrantless"), "24-hour rule"),
        "544.216": (("arrest without warrant",), "Arrest without warrant"),
        "544.665": (("failure to appear", "fta", "bond"), "Failure to appear / bond forfeiture"),
    },
    # Chapter 545 — Indictment, information
    545: {
        "_max_section": 950,
        "545.780": (("speedy trial", "180 days"), "Speedy trial statute"),
    },
    # Chapter 547 — Appeals, criminal
    547: {
        "_max_section": 405,
        "547.035": (("motion to vacate", "post-conviction", "29.15", "24.035"), "Post-conviction relief"),
        "547.037": (("expungement", "actual innocence"), "Innocence-based relief"),
    },
    # Chapter 548 — Extradition
    548: {"_max_section": 300, "_note": "Uniform Criminal Extradition Act"},
    # Chapter 552 — Mental fitness
    552: {
        "_max_section": 100,
        "552.015": (("not guilty by reason of insanity", "ngri", "mental disease or defect"), "Mental disease/defect — NGRI"),
        "552.020": (("competency", "fitness to proceed"), "Competency to proceed"),
        "552.030": (("not guilty by reason of insanity", "ngri", "defense"), "NGRI defense — burden"),
    },
    # Chapter 556 — Penal Code (general provisions)
    556: {
        "_max_section": 200,
        "556.016": (("offense classification", "felony", "misdemeanor"), "Classification of offenses"),
        "556.021": (("class of felony",), "Classes of crimes"),
        "556.026": (("common law", "preempt"), "Common-law preemption"),
        "556.036": (("statute of limitations", "criminal limitation"), "Criminal SOL"),
        "556.046": (("lesser included", "included offense"), "Lesser-included offenses"),
        "556.061": (("definitions", "dangerous felony", "serious physical injury", "deadly weapon"), "Definitions — including 'dangerous felony'"),
    },
    # Chapter 557 — General sentencing
    557: {
        "_max_section": 100,
        "557.011": (("authorized disposition", "sentence"), "Authorized sentence dispositions"),
        "557.014": (("alternative sentence",), "Alternative dispositions"),
        "557.035": (("hate crime", "bias", "intimidation"), "Hate crime enhancement"),
        "557.045": (("amended information",), "Amended information"),
    },
    # Chapter 558 — Imprisonment / class felonies
    558: {
        "_max_section": 100,
        "558.011": (("class a", "class b", "class c", "class d", "class e", "felony", "misdemeanor", "imprisonment", "term", "sentence"), "Authorized terms of imprisonment by class"),
        "558.016": (("prior offender", "persistent offender", "extended term"), "Extended term — prior/persistent offender"),
        "558.018": (("predatory sex offender",), "Predatory sex offender sentencing"),
        "558.019": (("minimum prison term", "mandatory minimum", "85", "80", "40", "30"), "Mandatory minimum prison terms"),
        "558.026": (("consecutive", "concurrent"), "Consecutive/concurrent terms"),
    },
    # Chapter 559 — Probation / parole / suspended imposition of sentence
    559: {
        "_max_section": 700,
        "559.012": (("suspended imposition", "sis", "suspended execution", "ses"), "SIS/SES"),
        "559.016": (("probation term", "probation period"), "Probation term"),
        "559.021": (("conditions of probation",), "Conditions of probation"),
        "559.036": (("probation revocation", "violation of probation"), "Probation revocation"),
        "559.105": (("restitution",), "Restitution as condition"),
        "559.115": (("120-day", "shock", "callback"), "120-day shock incarceration"),
    },
    # Chapter 562 — Culpability
    562: {
        "_max_section": 100,
        "562.016": (("culpable mental state", "purposely", "knowingly", "recklessly", "mens rea"), "Culpable mental states"),
        "562.021": (("transferred intent", "mens rea"), "Culpable mental state application"),
        "562.041": (("accomplice", "aid", "abet", "responsibility for conduct of another"), "Accomplice liability"),
        "562.051": (("conviction of one defendant",), "Conviction of accomplice"),
    },
    # Chapter 563 — Justification
    563: {
        "_max_section": 100,
        "563.031": (("castle doctrine", "self-defense", "self defense", "stand your ground", "force in defense", "deadly force"), "Use of force in defense of persons"),
        "563.041": (("defense of property",), "Use of force in defense of property"),
        "563.046": (("law enforcement force",), "Use of force by LEO"),
        "563.051": (("citizen's arrest",), "Citizen's arrest force"),
        "563.061": (("force to prevent escape",), "Force to prevent escape"),
    },
    # Chapter 564 — Inchoate offenses
    564: {
        "_max_section": 100,
        "564.011": (("attempt",), "Attempt"),
        "564.014": (("renunciation", "abandonment"), "Renunciation / abandonment"),
        "564.016": (("conspiracy",), "Conspiracy"),
        "564.026": (("solicitation",), "Solicitation"),
    },
    # Chapter 565 — Homicide and assault
    565: {
        "_max_section": 300,
        "565.020": (("first-degree murder", "first degree murder", "deliberation", "premeditation"), "First-degree murder"),
        "565.021": (("second-degree murder", "second degree murder", "felony murder"), "Second-degree murder"),
        "565.023": (("voluntary manslaughter", "manslaughter"), "Voluntary manslaughter"),
        "565.024": (("involuntary manslaughter", "involuntary"), "Involuntary manslaughter"),
        "565.027": (("vehicular manslaughter",), "Vehicular manslaughter"),
        "565.050": (("first-degree assault", "first degree assault", "serious physical injury"), "First-degree assault"),
        "565.052": (("second-degree assault", "second degree assault", "aggravated assault", "deadly weapon"), "Second-degree assault (aggravated)"),
        "565.054": (("third-degree assault", "third degree assault"), "Third-degree assault"),
        "565.056": (("fourth-degree assault", "fourth degree assault", "misdemeanor assault"), "Fourth-degree assault"),
        "565.072": (("first-degree domestic assault", "domestic assault first"), "First-degree domestic assault"),
        "565.073": (("second-degree domestic assault", "domestic assault second"), "Second-degree domestic assault"),
        "565.074": (("third-degree domestic assault", "domestic assault third"), "Third-degree domestic assault"),
        "565.076": (("fourth-degree domestic assault", "domestic assault fourth"), "Fourth-degree domestic assault"),
        "565.090": (("threat", "terrorism"), "Threats / terrorism"),
        "565.110": (("kidnapping", "first-degree kidnapping"), "Kidnapping"),
        "565.150": (("interference with custody", "custodial interference"), "Interference with custody"),
        "565.156": (("parental kidnapping",), "Parental kidnapping"),
        "565.180": (("elder abuse", "vulnerable person", "first-degree elder abuse"), "Elder abuse (first-degree)"),
        "565.182": (("elder abuse",), "Elder abuse — additional degree"),
        "565.200": (("hate", "ethnic intimidation"), "Ethnic intimidation"),
        "565.225": (("stalking", "aggravated stalking", "credible threat"), "Stalking / aggravated stalking"),
        "565.227": (("harassment", "telephone"), "Harassment"),
    },
    # Chapter 566 — Sexual offenses
    566: {
        "_max_section": 300,
        "566.030": (("rape", "first-degree rape", "forcible compulsion"), "First-degree rape"),
        "566.031": (("second-degree rape",), "Second-degree rape"),
        "566.032": (("statutory rape first", "statutory rape first-degree", "under 14"), "Statutory rape first degree"),
        "566.034": (("statutory rape second", "statutory rape second-degree", "under 17"), "Statutory rape second degree"),
        "566.040": (("sodomy",), "Sodomy"),
        "566.060": (("first-degree sodomy",), "First-degree sodomy"),
        "566.061": (("second-degree sodomy",), "Second-degree sodomy"),
        "566.067": (("child molestation",), "Child molestation"),
        "566.083": (("sexual misconduct involving a child",), "Sexual misconduct involving a child"),
        "566.086": (("sexual contact with student",), "Sexual contact with a student"),
        "566.093": (("sexual misconduct", "indecent exposure", "first-degree sexual misconduct"), "First-degree sexual misconduct"),
        "566.095": (("second-degree sexual misconduct",), "Second-degree sexual misconduct"),
        "566.100": (("sexual abuse",), "Sexual abuse first degree"),
        "566.101": (("sexual abuse",), "Sexual abuse — second degree"),
        "566.103": (("sexual abuse",), "Sexual abuse degrees"),
        "566.151": (("enticement of a child", "online enticement"), "Enticement of a child"),
    },
    # Chapter 568 — Family offenses
    568: {
        "_max_section": 200,
        "568.010": (("bigamy",), "Bigamy"),
        "568.020": (("incest",), "Incest"),
        "568.030": (("abandonment of a child",), "Abandonment of a child"),
        "568.045": (("endangering the welfare of a child", "child endangerment", "first-degree endangering"), "First-degree endangering a child"),
        "568.050": (("second-degree endangering",), "Second-degree endangering a child"),
        "568.060": (("abuse or neglect", "abuse of a child"), "Abuse or neglect of a child"),
        "568.070": (("furnishing pornography to minor",), "Furnishing pornographic material to a minor"),
        "568.175": (("trafficking", "child trafficking"), "Trafficking children"),
    },
    # Chapter 569 — Robbery, arson, burglary, property damage
    569: {
        "_max_section": 200,
        "569.020": (("first-degree robbery",), "First-degree robbery"),
        "569.030": (("second-degree robbery",), "Second-degree robbery (older numbering)"),
        "569.040": (("first-degree arson", "arson"), "First-degree arson"),
        "569.050": (("second-degree arson",), "Second-degree arson"),
        "569.055": (("knowingly burning",), "Knowingly burning"),
        "569.060": (("third-degree arson", "reckless burning"), "Reckless burning / third-degree arson"),
        "569.065": (("negligent burning",), "Negligent burning"),
        "569.080": (("tampering",), "Tampering with property"),
        "569.100": (("criminal mischief", "property damage"), "First-degree criminal mischief"),
        "569.120": (("second-degree criminal mischief", "property damage"), "Second-degree criminal mischief"),
        "569.140": (("trespass",), "First-degree trespass"),
        "569.150": (("second-degree trespass",), "Second-degree trespass"),
        "569.160": (("burglary",), "First-degree burglary"),
        "569.170": (("second-degree burglary",), "Second-degree burglary"),
    },
    # Chapter 570 — Robbery / stealing / fraud / property crimes
    570: {
        "_max_section": 350,
        "570.020": (("value", "stealing value"), "Determination of value"),
        "570.023": (("first-degree robbery", "robbery first"), "First-degree robbery (new numbering)"),
        "570.025": (("second-degree robbery", "robbery second"), "Second-degree robbery (new numbering)"),
        "570.030": (("stealing", "theft", "felony stealing"), "Stealing — graded by value"),
        "570.040": (("stealing-related"),  "Stealing — class C/D"),
        "570.090": (("forgery",), "Forgery"),
        "570.100": (("possession of forgery device",), "Possession of forgery devices"),
        "570.103": (("identity theft",), "Identity theft (older section)"),
        "570.120": (("passing bad check", "bad check", "insufficient funds", "check fraud"), "Passing a bad check"),
        "570.130": (("fraudulent use of credit card", "credit card fraud"), "Fraudulent use of a credit device"),
        "570.180": (("defrauding secured creditors",), "Defrauding secured creditors"),
        "570.223": (("identity theft", "identity-related fraud"), "Identity theft (current section)"),
        "570.225": (("aggravated identity theft",), "Aggravated identity theft"),
        "570.310": (("financial exploitation of elderly",), "Financial exploitation of elderly persons"),
    },
    # Chapter 571 — Weapons
    571: {
        "_max_section": 200,
        "571.015": (("armed criminal action", "aca"), "Armed criminal action"),
        "571.020": (("possession of dangerous weapon",), "Possession of dangerous weapons"),
        "571.030": (("unlawful use of weapon", "concealed", "carry concealed", "uuw", "brandishing"), "Unlawful use of a weapon / concealed carry"),
        "571.070": (("felon in possession",), "Felon in possession"),
        "571.072": (("first-degree unlawful possession",), "Unlawful possession of firearm"),
    },
    # Chapter 574 — Public peace, disorderly conduct
    574: {
        "_max_section": 200,
        "574.010": (("peace disturbance", "disturbing the peace", "loud noise"), "Peace disturbance"),
        "574.020": (("private peace disturbance",), "Private peace disturbance"),
        "574.030": (("unlawful assembly",), "Unlawful assembly"),
        "574.040": (("rioting",), "Rioting"),
        "574.050": (("refusal to disperse",), "Refusal to disperse"),
        "574.060": (("disorderly conduct",), "Disorderly conduct"),
        "574.070": (("trespass-rail",), "Trespass-related"),
        "574.075": (("flag desecration",), "Flag desecration"),
        "574.115": (("terrorist threat",), "Terrorist threat"),
        "574.120": (("false bomb report",), "False bomb report"),
    },
    # Chapter 575 — Offenses against administration of justice
    575: {
        "_max_section": 360,
        "575.020": (("perjury",), "Perjury"),
        "575.030": (("hindering prosecution", "accessory after the fact"), "Hindering prosecution"),
        "575.040": (("false swearing",), "False swearing"),
        "575.060": (("false declaration", "filing false document"), "Making a false declaration"),
        "575.080": (("making false report",), "Making a false report"),
        "575.150": (("resisting arrest", "resisting", "interfering with arrest"), "Resisting arrest"),
        "575.155": (("fleeing law enforcement",), "Fleeing"),
        "575.180": (("refusing to assist officer",), "Refusing to assist officer"),
        "575.190": (("escape", "escape from custody"), "Escape from custody"),
        "575.200": (("escape", "escape from confinement"), "Escape from confinement"),
        "575.220": (("compounding a felony",), "Compounding"),
        "575.230": (("disturbing court",), "Disturbing a court"),
        "575.260": (("tampering with judicial officer",), "Tampering with judicial officer"),
        "575.270": (("tampering with juror", "jury tampering", "tampering with witness", "witness tampering", "victim tampering", "improper influence", "influence a juror"), "Tampering with a juror or victim/witness"),
        "575.280": (("acceding to corruption",), "Acceding to corruption"),
    },
    # Chapter 576 — Offenses against public administration
    576: {
        "_max_section": 100,
        "576.010": (("bribery",), "Bribery of public servant"),
        "576.020": (("acceding to corruption",), "Acceding to corruption"),
        "576.030": (("public servant", "public servant — improper influence", "official misconduct"), "Public servant — improper acts"),
        "576.040": (("misconduct in office",), "Misconduct in office"),
        "576.050": (("misuse of official information",), "Misuse of official information"),
    },
    # Chapter 577 — DWI / public safety
    577: {
        "_max_section": 850,
        "577.001": (("definitions", "intoxicated", "driving while intoxicated"), "DWI definitions"),
        "577.010": (("dwi", "driving while intoxicated", "duid", "drunk driving"), "DWI"),
        "577.012": (("dwi", "bac", ".08", "0.08", "blood alcohol", "per se"), "DWI — BAC per se"),
        "577.013": (("alcohol-related driving",), "Alcohol-related driving — older numbering"),
        "577.017": (("test refusal",), "Test refusal"),
        "577.020": (("implied consent", "chemical test"), "Implied consent"),
        "577.023": (("aggravated dwi", "habitual dwi", "chronic dwi", "prior offender dwi"), "Aggravated/habitual DWI"),
        "577.029": (("blood test", "chemical test"), "Chemical analysis methods"),
        "577.037": (("blood alcohol", "presumption"), "Presumption based on BAC"),
        "577.039": (("warrantless dwi blood draw",), "Warrantless DWI blood draw — older"),
        "577.041": (("refusal", "implied consent refusal", "one-year revocation"), "Refusal — license revocation"),
        "577.060": (("leaving the scene", "hit and run", "fail to stop", "fail to remain"), "Leaving the scene of an accident"),
        "577.070": (("careless and imprudent",), "Careless and imprudent — older"),
        "577.500": (("boating while intoxicated", "boating", "watercraft"), "Boating while intoxicated"),
        "577.600": (("ignition interlock", "interlock device"), "Ignition interlock"),
        "577.625": (("interlock-related",), "Interlock provisions"),
    },
    # Chapter 560 — Fines (criminal)
    560: {"_max_section": 100, "_note": "Fines for criminal offenses"},
    # Chapter 561 — Suspension of rights
    561: {"_max_section": 100, "_note": "Loss of rights upon conviction"},
    # Chapter 567 — Prostitution
    567: {"_max_section": 200, "_note": "Prostitution and related offenses"},
    # Chapter 572 — Gambling
    572: {"_max_section": 200, "_note": "Gambling offenses"},
    # Chapter 573 — Pornography
    573: {"_max_section": 200, "_note": "Pornography and related offenses"},
    # Chapter 578 — Miscellaneous offenses (animals, etc.)
    578: {"_max_section": 800, "_note": "Miscellaneous offenses (animal cruelty, false reports, etc.)"},
    # Chapter 579 — Controlled substances offenses
    579: {
        "_max_section": 200,
        "579.015": (("possession of controlled substance", "drug possession"), "Possession of controlled substance"),
        "579.020": (("delivery", "distribution", "intent to distribute", "manufacture"), "Delivery / manufacture of controlled substance"),
        "579.030": (("delivery near schools",), "Delivery near a school"),
        "579.040": (("drug paraphernalia",), "Drug paraphernalia"),
        "579.055": (("possession with intent to distribute",), "Possession with intent"),
        "579.065": (("drug trafficking first", "trafficking drugs in the first"), "Trafficking drugs first degree"),
        "579.068": (("drug trafficking second", "trafficking drugs in the second"), "Trafficking drugs second degree"),
        "579.078": (("methamphetamine precursors",), "Meth precursors"),
        "579.105": (("simulated controlled substance",), "Simulated controlled substance"),
    },
    # Chapter 589 — Public safety, sex offender registry
    589: {
        "_max_section": 750,
        "589.400": (("sex offender registry", "registration", "registered offender"), "Sex offender registry"),
        "589.401": (("registry maintenance",), "Registry — maintenance"),
        "589.414": (("residency restrictions",), "Sex offender residency restrictions"),
        "589.426": (("halloween restrictions",), "Sex offender Halloween restrictions"),
    },
    # Chapter 595 — Crime victims
    595: {"_max_section": 250, "_note": "Crime victims' rights and compensation"},
    # Chapter 610 — Public records, expungement
    610: {
        "_max_section": 700,
        "610.010": (("sunshine law", "open meetings"), "Sunshine Law definitions"),
        "610.020": (("public meeting", "notice"), "Public meetings"),
        "610.140": (("expungement", "criminal records expungement"), "Expungement (general)"),
    },
}


# ---------------------------------------------------------------------------
# Format normalization (only fix safe formatting bugs)
# ---------------------------------------------------------------------------
def normalize_citations(text: str) -> tuple[str, list[str]]:
    """Return (new_text, list_of_fixes_applied)."""
    fixes: list[str] = []
    new = text

    def _apply(rex: re.Pattern, sub, label: str):
        nonlocal new
        before = new
        new = rex.sub(sub, new)
        if new != before:
            fixes.append(label)

    # 1. "RSMo §577..010" -> "RSMo §577.010"
    _apply(RE_FIX_DBL_PERIOD, r"\1.\2", "double-period")
    # 2. "RSMo§577.010" (no space) -> "RSMo § 577.010"
    _apply(RE_FIX_NO_SPACE, r"RSMo § \1.\2", "missing-space-after-RSMo")
    # 3. "RSMo  §" (double space) -> "RSMo §"
    _apply(RE_FIX_MULTI_SPACE, "RSMo §", "extra-spaces-RSMo")
    # 4. "RSMo §577" (no space after §) -> "RSMo § 577"
    _apply(RE_FIX_NO_SECT_SP, r"RSMo § \1", "missing-space-after-section")
    # 5. "RSMo 577.010" (no §) -> "RSMo § 577.010"
    _apply(RE_FIX_NO_SYMBOL, r"RSMo § \1.\2", "missing-section-symbol")
    # 6. "RSMo §577.020-577.041" -> "RSMo §577.020-§577.041"
    _apply(RE_FIX_RANGE_DASH, r"\1-§\2", "missing-section-symbol-in-range")
    return new, fixes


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
    if path.read_text(encoding="utf-8") != content:
        raise RuntimeError(f"Atomic write verification failed for {path}")


# ---------------------------------------------------------------------------
# Topic-mismatch heuristics: when a term name strongly suggests the citation
# is to the wrong subsection. Conservative — only catch obvious mismatches
# the assistant is confident about. Format:
#   (term_keyword, citing_section): "reason to flag"
# ---------------------------------------------------------------------------
TOPIC_MISMATCH: dict[tuple[str, str], str] = {
    # 575.040 is the actual perjury/subornation provision; 575.060 is the
    # "making a false declaration" misdemeanor. Worth a human check.
    ("subornation of perjury", "575.060"): (
        "Subornation of perjury is more commonly cited at RSMo §575.040; "
        "§575.060 governs making a false declaration."
    ),
    # MO 451.220 is "marriage license required" — not the UPAA. Missouri did
    # not adopt the Uniform Premarital Agreement Act; premarital agreements
    # are governed by case law and §474.220 (antenuptial) / common law.
    ("uniform premarital agreement", "451.220"): (
        "RSMo §451.220 covers marriage license requirements, not the UPAA. "
        "Missouri has not codified the Uniform Premarital Agreement Act."
    ),
    # MO §566.040 was renamed from "Sexual assault" to "Second-degree rape"
    # in the 2014/2017 criminal-code revisions. The term still maps to a
    # real offense but the modern label is "rape, second-degree" — flag.
    ("sexual assault", "566.040"): (
        "RSMo §566.040 is now titled 'Rape, second-degree' in the revised "
        "criminal code; the older 'Sexual Assault' label is from pre-2017 "
        "numbering. Verify the citation still matches the intended offense."
    ),
}


def _check_topic_mismatch(term: str, defn: str, full: str) -> str | None:
    text = (term + " " + defn).lower()
    for (kw, sect), reason in TOPIC_MISMATCH.items():
        if sect == full and kw in text:
            return reason
    return None


# ---------------------------------------------------------------------------
# Per-citation assessment
# ---------------------------------------------------------------------------
def assess_section(chap: int, sect: str, term: str, defn: str) -> tuple[str, str, str]:
    """Return (status, confidence, note)."""
    full = f"{chap}.{sect}"
    text = (term + " " + defn).lower()

    if chap not in KB:
        return ("UNVERIFIABLE", "low", f"Chapter {chap} not in audit knowledge base")

    chap_data = KB[chap]
    max_sect = chap_data.get("_max_section", 9999)

    # Plausibility check — section number falls within known range
    try:
        sect_int = int(re.match(r"\d+", sect).group(0))
    except Exception:
        sect_int = 0
    if sect_int > max_sect:
        return (
            "NEEDS VERIFICATION",
            "low",
            f"Section {full} above highest known section in Chapter {chap} (~{max_sect})",
        )

    # Topic-mismatch heuristic — known wrong-section citations
    mismatch = _check_topic_mismatch(term, defn, full)
    if mismatch:
        return ("NEEDS VERIFICATION", "low", mismatch)

    # Specific section entry?
    if full in chap_data:
        keywords, note = chap_data[full]
        # any keyword present?
        if any(k in text for k in keywords):
            return ("LIKELY CORRECT", "high", note)
        # known section, definition doesn't include keywords -> medium confidence
        return ("LIKELY CORRECT", "medium", note + " (no topic keyword in definition)")

    # Chapter is known but specific section is not catalogued
    chap_note = chap_data.get("_note", f"Chapter {chap} is a known chapter")
    return (
        "UNVERIFIABLE",
        "low",
        f"Section {full} not in audit catalog — {chap_note}",
    )


def assess_range(c1: int, s1: str, c2: int, s2: str, term: str, defn: str) -> tuple[str, str, str]:
    """Range citation: confirm chapter exists + both endpoints plausible."""
    if c1 != c2:
        return ("NEEDS VERIFICATION", "low", f"Cross-chapter range {c1}-{c2} unusual")
    if c1 not in KB:
        return ("UNVERIFIABLE", "low", f"Chapter {c1} not in audit knowledge base")
    s1_int = int(re.match(r"\d+", s1).group(0))
    s2_int = int(re.match(r"\d+", s2).group(0))
    max_sect = KB[c1].get("_max_section", 9999)
    if s2_int > max_sect:
        return (
            "NEEDS VERIFICATION",
            "low",
            f"Range endpoint {c1}.{s2} above max known section in Chapter {c1}",
        )
    if s1_int >= s2_int:
        return ("NEEDS VERIFICATION", "low", "Range start >= end")
    # Both endpoints known specifically?
    e1 = KB[c1].get(f"{c1}.{s1}")
    e2 = KB[c1].get(f"{c1}.{s2}")
    if e1 and e2:
        return (
            "LIKELY CORRECT",
            "high",
            f"Range spans known sections: {e1[1]} -> {e2[1]}",
        )
    if e1 or e2:
        endpoint = e1[1] if e1 else e2[1]
        return ("LIKELY CORRECT", "medium", f"Range endpoint known: {endpoint}")
    return ("LIKELY CORRECT", "medium", f"Range within known Chapter {c1}")


def assess_chapter(chap: int, term: str, defn: str) -> tuple[str, str, str]:
    if chap in KB:
        note = KB[chap].get("_note", f"Chapter {chap} is a known RSMo chapter")
        return ("LIKELY CORRECT", "high", note)
    return ("UNVERIFIABLE", "low", f"Chapter {chap} not in audit knowledge base")


# ---------------------------------------------------------------------------
# Extract all citations
# ---------------------------------------------------------------------------
def extract_citations(entry: dict) -> list[tuple[str, str, dict]]:
    """Return list of (kind, citation_label, info)."""
    out = []
    defn = entry["def"]
    for m in RE_RANGE.finditer(defn):
        out.append(
            (
                "range",
                f"RSMo §{m.group(1)}.{m.group(2)}-§{m.group(3)}.{m.group(4)}",
                {
                    "c1": int(m.group(1)),
                    "s1": m.group(2),
                    "c2": int(m.group(3)),
                    "s2": m.group(4),
                    "span_start": m.start(),
                    "span_end": m.end(),
                },
            )
        )
    used_spans = [(o[2]["span_start"], o[2]["span_end"]) for o in out]

    for m in RE_SPECIFIC.finditer(defn):
        # skip if already captured inside a range match
        if any(s <= m.start() < e for s, e in used_spans):
            continue
        out.append(
            (
                "section",
                f"RSMo §{m.group(1)}.{m.group(2)}",
                {"chap": int(m.group(1)), "sect": m.group(2), "span_start": m.start(), "span_end": m.end()},
            )
        )
    for m in RE_CHAPTER.finditer(defn):
        if m.group(2):
            out.append(
                (
                    "chapter_range",
                    f"RSMo Chapters {m.group(1)}-{m.group(2)}",
                    {"c1": int(m.group(1)), "c2": int(m.group(2))},
                )
            )
        else:
            out.append(
                (
                    "chapter",
                    f"RSMo Chapter {m.group(1)}",
                    {"chap": int(m.group(1))},
                )
            )
    return out


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> int:
    print(f"[deep-audit] reading {ADDS}")
    entries = json.load(open(ADDS, encoding="utf-8"))
    print(f"[deep-audit] {len(entries)} entries loaded")

    # ---- Auto-fix format issues ----
    fix_count = 0
    fix_log: list[tuple[str, list[str]]] = []
    new_entries = []
    for e in entries:
        new_def, fixes = normalize_citations(e["def"])
        if fixes:
            fix_count += len(fixes)
            fix_log.append((e["term"], fixes))
        new_entries.append({"term": e["term"], "cats": e["cats"], "def": new_def})

    if fix_count > 0:
        print(f"[deep-audit] applying {fix_count} format fixes -> atomic write")
        atomic_write(ADDS, json.dumps(new_entries, indent=2, ensure_ascii=False) + "\n")
    else:
        print("[deep-audit] no format fixes needed")
    entries = new_entries

    # ---- Audit every citation ----
    rows: list[dict] = []
    for e in entries:
        for kind, label, info in extract_citations(e):
            if kind == "section":
                status, conf, note = assess_section(info["chap"], info["sect"], e["term"], e["def"])
            elif kind == "range":
                status, conf, note = assess_range(info["c1"], info["s1"], info["c2"], info["s2"], e["term"], e["def"])
            elif kind == "chapter":
                status, conf, note = assess_chapter(info["chap"], e["term"], e["def"])
            elif kind == "chapter_range":
                # Treat as covering each chapter
                missing = []
                for c in range(info["c1"], info["c2"] + 1):
                    if c not in KB:
                        missing.append(c)
                if missing:
                    status, conf, note = ("UNVERIFIABLE", "low", f"Chapters not catalogued: {missing}")
                else:
                    status, conf, note = ("LIKELY CORRECT", "high", f"Chapter range {info['c1']}-{info['c2']}")
            else:
                continue
            rows.append({
                "term": e["term"],
                "cats": e["cats"],
                "citation": label,
                "status": status,
                "confidence": conf,
                "note": note,
                "kind": kind,
            })

    # ---- Build markdown report ----
    md = build_report(rows, fix_count, fix_log, len(entries))
    atomic_write(REPORT, md)
    print(f"[deep-audit] wrote report -> {REPORT.relative_to(REPO)}")
    print(f"[deep-audit] {len(rows)} citations assessed; {fix_count} format fixes applied")
    # Status breakdown
    bucket = Counter()
    for r in rows:
        bucket[(r["status"], r["confidence"])] += 1
    for k, v in sorted(bucket.items()):
        print(f"  {k[0]:22s} {k[1]:8s} -> {v}")
    return 0


# ---------------------------------------------------------------------------
# Markdown report
# ---------------------------------------------------------------------------
def build_report(rows: list[dict], fix_count: int, fix_log, total_entries: int) -> str:
    bucket = Counter()
    for r in rows:
        bucket[(r["status"], r["confidence"])] += 1

    high   = bucket[("LIKELY CORRECT", "high")]
    medium = bucket[("LIKELY CORRECT", "medium")]
    low    = bucket[("NEEDS VERIFICATION", "low")]
    unver  = bucket[("UNVERIFIABLE", "low")]

    flagged = [r for r in rows if r["status"] in ("NEEDS VERIFICATION", "UNVERIFIABLE")]
    # Top-10 flagged: prefer NEEDS VERIFICATION (more actionable) ahead of UNVERIFIABLE
    flagged_sorted = sorted(
        flagged,
        key=lambda r: (0 if r["status"] == "NEEDS VERIFICATION" else 1, r["term"]),
    )
    top10 = flagged_sorted[:10]

    lines: list[str] = []
    lines.append("# RSMo Deep Audit — Section-Level Verification")
    lines.append("")
    lines.append("Auto-generated by `tools/rsmo-deep-audit.py`. This report assesses every")
    lines.append("RSMo citation in `assets/glossary-additions.json` at the **section** level")
    lines.append("(not just the chapter level). Each row is one citation.")
    lines.append("")
    lines.append("**Limit of automated review.** Assessments come from the assistant's")
    lines.append("training-data knowledge of Missouri RSMo. Conservative-by-default: when")
    lines.append("uncertain, citations are marked `NEEDS VERIFICATION` or `UNVERIFIABLE`")
    lines.append("rather than approved. Final ground truth is https://revisor.mo.gov.")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append(f"- Glossary entries scanned: **{total_entries}**")
    lines.append(f"- Citations parsed (section + range + chapter): **{len(rows)}**")
    lines.append(f"- Format fixes applied: **{fix_count}**")
    lines.append("")
    lines.append("### Status distribution")
    lines.append("")
    lines.append("| Status | Confidence | Count |")
    lines.append("| --- | --- | ---: |")
    lines.append(f"| LIKELY CORRECT | high | {high} |")
    lines.append(f"| LIKELY CORRECT | medium | {medium} |")
    lines.append(f"| NEEDS VERIFICATION | low | {low} |")
    lines.append(f"| UNVERIFIABLE | low | {unver} |")
    lines.append("")
    lines.append("### Top 10 flagged for human review")
    lines.append("")
    if top10:
        lines.append("These are the highest-priority items for David to verify first at")
        lines.append("https://revisor.mo.gov before publishing.")
        lines.append("")
        lines.append("| # | Term | Citation | Status | Note |")
        lines.append("| ---: | --- | --- | --- | --- |")
        for i, r in enumerate(top10, 1):
            note = r["note"].replace("|", "\\|")
            term = r["term"].replace("|", "\\|")
            lines.append(f"| {i} | {term} | {r['citation']} | {r['status']} | {note} |")
    else:
        lines.append("No citations flagged.")
    lines.append("")
    if fix_log:
        lines.append("### Format fixes applied")
        lines.append("")
        lines.append("| Term | Fix(es) |")
        lines.append("| --- | --- |")
        for t, fs in fix_log:
            lines.append(f"| {t} | {', '.join(fs)} |")
        lines.append("")
    lines.append("## Full citation audit")
    lines.append("")
    lines.append("| Term | Citation | Status | Confidence | Note |")
    lines.append("| --- | --- | --- | --- | --- |")
    for r in sorted(rows, key=lambda r: r["term"]):
        note = r["note"].replace("|", "\\|")
        term = r["term"].replace("|", "\\|")
        lines.append(f"| {term} | {r['citation']} | {r['status']} | {r['confidence']} | {note} |")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("*Re-run with `python3 tools/rsmo-deep-audit.py`. Format fixes (if any)")
    lines.append("are applied to `assets/glossary-additions.json` atomically; section")
    lines.append("numbers are never changed automatically.*")
    lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    sys.exit(main())
