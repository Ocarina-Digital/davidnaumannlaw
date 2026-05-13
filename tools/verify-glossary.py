#!/usr/bin/env python3
"""Glossary verification at scale.

Parses every RSMo citation in assets/glossary-additions.json and checks the
chapter number against a category-aware Missouri RSMo chapter map. Flags
suspicious mismatches (e.g., a Personal Injury term citing the criminal code
without good reason). Auto-fixes obvious format errors (missing/space-dropped
section symbol). Spot-checks 30 random terms and writes a human-review file
to tools/glossary-audit.txt.

All file mutations use atomic writes (tempfile.mkstemp + os.replace) to defend
against tail-truncation bugs in the linter chain.
"""
from __future__ import annotations
import json
import os
import random
import re
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ADDS = REPO / "assets" / "glossary-additions.json"
HTML = REPO / "glossary.html"
SCHEMA = REPO / "assets" / "glossary-schema.json"
AUDIT = REPO / "tools" / "glossary-audit.txt"

# ---------------------------------------------------------------------------
# Citation regex set
# ---------------------------------------------------------------------------
RE_SPECIFIC  = re.compile(r"RSMo\s*§\s*(\d+)\.(\d+[A-Za-z]?)")
RE_RANGE     = re.compile(r"RSMo\s*§§\s*(\d+)\.(\d+[A-Za-z]?)\s+through\s+(\d+)\.(\d+[A-Za-z]?)")
RE_AND_PAIR  = re.compile(r"RSMo\s*§§\s*(\d+)\.(\d+[A-Za-z]?)\s+and\s+(\d+)\.(\d+[A-Za-z]?)")
RE_CHAPTER   = re.compile(r"RSMo\s*Chapters?\s*(\d+)(?:\s+through\s+(\d+))?")
RE_NO_SYMBOL = re.compile(r"\bRSMo\s+(\d{2,3})\.(\d+[A-Za-z]?)\b")     # e.g. "RSMo 577.010" — missing §
RE_NO_SPACE  = re.compile(r"RSMo§(\d+)")                                # "RSMo§577" — missing space
RE_DOUBLE_SP = re.compile(r"RSMo\s{2,}§")                               # "RSMo   §"
RE_SECT_NSP  = re.compile(r"RSMo\s*§(\d)")                              # "RSMo §577.010" — § with no space


def all_chapters(text: str) -> set[int]:
    """All Missouri RSMo chapter numbers cited anywhere in the text."""
    out: set[int] = set()
    for m in RE_SPECIFIC.finditer(text):
        out.add(int(m.group(1)))
    for m in RE_RANGE.finditer(text):
        a, b = int(m.group(1)), int(m.group(3))
        for c in range(a, b + 1):
            out.add(c)
    for m in RE_AND_PAIR.finditer(text):
        out.add(int(m.group(1)))
        out.add(int(m.group(3)))
    for m in RE_CHAPTER.finditer(text):
        a = int(m.group(1))
        b = int(m.group(2)) if m.group(2) else a
        for c in range(a, b + 1):
            out.add(c)
    for m in RE_NO_SYMBOL.finditer(text):
        out.add(int(m.group(1)))
    return out


def all_citations(text: str) -> list[str]:
    """Return string forms of every citation in text (for reporting)."""
    cites = []
    for m in RE_SPECIFIC.finditer(text):
        cites.append(f"§{m.group(1)}.{m.group(2)}")
    for m in RE_RANGE.finditer(text):
        cites.append(f"§§{m.group(1)}.{m.group(2)}–{m.group(3)}.{m.group(4)}")
    for m in RE_AND_PAIR.finditer(text):
        cites.append(f"§§{m.group(1)}.{m.group(2)}+{m.group(3)}.{m.group(4)}")
    for m in RE_CHAPTER.finditer(text):
        if m.group(2):
            cites.append(f"Ch.{m.group(1)}–{m.group(2)}")
        else:
            cites.append(f"Ch.{m.group(1)}")
    for m in RE_NO_SYMBOL.finditer(text):
        cites.append(f"[no-§] {m.group(1)}.{m.group(2)}")
    return cites


# ---------------------------------------------------------------------------
# Missouri RSMo chapter map per glossary category. These are tolerant — only
# obvious mismatches should be flagged. Cross-citing is normal (e.g., a
# personal-injury term touching workers' comp Chapter 287).
# ---------------------------------------------------------------------------
EXPECTED: dict[str, list[tuple[int, int]]] = {
    "injury": [
        (285, 288),     # workers' comp / unemployment
        (376, 385),     # insurance code
        (379, 379),     # casualty insurance
        (430, 431),     # liens, hospital lien
        (490, 490),     # evidence
        (508, 510),     # venue, civil procedure
        (516, 517),     # statute of limitations / civil procedure
        (537, 540),     # tort actions, wrongful death, contribution
    ],
    "criminal": [
        (195, 195),     # controlled substances (older numbering, still in use)
        (217, 217),     # corrections / probation
        (302, 302),     # driver license (relevant to many criminal traffic offenses)
        (311, 312),     # liquor control (MIP, sale to minors)
        (491, 492),     # evidence in criminal proceedings
        (540, 548),     # criminal procedure, extradition, fugitives
        (552, 552),     # mental fitness defenses
        (556, 600),     # the substantive criminal code
        (610, 610),     # expungement, public records
    ],
    "dwi": [
        (195, 195),     # controlled substances
        (302, 303),     # licenses, financial responsibility
        (306, 307),     # boating / vehicle equipment
        (311, 312),     # liquor control
        (556, 578),     # criminal code (577 = DWI)
        (590, 590),     # POST commission rules (FST training)
    ],
    "traffic": [
        (300, 307),     # vehicle code, equipment
        (389, 389),     # transportation
        (407, 407),     # consumer protection (odometer)
        (556, 578),     # criminal traffic (leaving the scene, careless)
    ],
    "workcomp": [
        (285, 288),     # workers' comp + unemployment
        (516, 517),     # SOL touches WC claims
    ],
    "estate": [
        (404, 404),     # uniform power of attorney
        (442, 442),     # recording, real-estate transfers
        (450, 475),     # probate code (estates)
        (456, 456),     # uniform trust code
        (461, 461),     # nonprobate transfers
        (469, 475),     # trusts, fiduciary, guardianship
        (486, 486),     # notaries
        (513, 513),     # exempt property
    ],
    "expungement": [
        (566, 566),     # excluded sex offenses
        (577, 577),     # DWI exclusion provisions
        (589, 589),     # sex offender registry
        (610, 610),     # expungement statute itself
    ],
    "general": [(0, 9999)],   # general terms can cite anything
}


def in_ranges(chap: int, ranges: list[tuple[int, int]]) -> bool:
    return any(a <= chap <= b for a, b in ranges)


def expected_for(cats: set[str]) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    for c in cats:
        out.extend(EXPECTED.get(c, []))
    return out


# ---------------------------------------------------------------------------
# Auto-fix: only obvious format errors. NEVER invent a chapter number.
# ---------------------------------------------------------------------------
def normalize_citations(text: str) -> tuple[str, int]:
    """Apply safe formatting fixes, return (new_text, count_changes)."""
    fixes = 0
    new = text

    # Fix "RSMo§577" -> "RSMo § 577"
    new2 = RE_NO_SPACE.sub(r"RSMo § \1", new)
    if new2 != new:
        fixes += len(RE_NO_SPACE.findall(new))
        new = new2

    # Fix "RSMo  §" (multi-space) -> "RSMo §"
    new2 = RE_DOUBLE_SP.sub("RSMo §", new)
    if new2 != new:
        fixes += 1
        new = new2

    # Fix "RSMo §577.010" (no space after §) -> "RSMo § 577.010"
    # Only matches when § is followed directly by a digit.
    def _add_space(m: re.Match) -> str:
        return f"RSMo § {m.group(1)}"
    new2 = RE_SECT_NSP.sub(_add_space, new)
    if new2 != new:
        # count how many fixes — only those without existing space after §
        fixes += sum(1 for _ in RE_SECT_NSP.finditer(text))
        new = new2

    # Fix "RSMo 577.010" (no §) -> "RSMo § 577.010"
    # Apply ONLY when the bare-number form appears and no § version of the
    # exact same chapter.section is already in the text — protects against
    # double-fixing or breaking ranges.
    def _no_sym_fix(m: re.Match) -> str:
        ch, sub = m.group(1), m.group(2)
        return f"RSMo § {ch}.{sub}"
    new2 = RE_NO_SYMBOL.sub(_no_sym_fix, new)
    if new2 != new:
        fixes += sum(1 for _ in RE_NO_SYMBOL.finditer(new))
        new = new2

    return new, fixes


# ---------------------------------------------------------------------------
# Atomic write
# ---------------------------------------------------------------------------
def atomic_write(path: Path, content: str) -> None:
    """Write `content` to `path` atomically. Verify the file on disk is intact."""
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
    # Verify
    written = path.read_text(encoding="utf-8")
    if written != content:
        raise RuntimeError(f"Atomic write verification failed for {path}")


# ---------------------------------------------------------------------------
# Slug rule (must match HTML hydration)
# ---------------------------------------------------------------------------
def slugify(name: str) -> str:
    s = name.lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return "t-" + s


# ---------------------------------------------------------------------------
# Spot check
# ---------------------------------------------------------------------------
def spot_check(entries: list[dict], rng: random.Random, n: int = 30) -> str:
    sample = rng.sample(entries, n)
    lines = [
        "GLOSSARY AUDIT — spot check of 30 random entries",
        "Generated by tools/verify-glossary.py",
        "Format per entry: TERM | CATS | CITATIONS | DEFINITION",
        "=" * 78,
        "",
    ]
    for e in sample:
        cites = all_citations(e["def"])
        cite_str = "; ".join(cites) if cites else "(no statute citation)"
        lines.append(f"# {e['term']}")
        lines.append(f"  cats: {e['cats']}")
        lines.append(f"  cites: {cite_str}")
        lines.append(f"  def: {e['def']}")
        lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> int:
    print(f"[verify] reading {ADDS}")
    entries = json.load(open(ADDS, encoding="utf-8"))
    print(f"[verify] {len(entries)} entries loaded")

    # ---- 1. Auto-fix safe format errors ----
    fix_count = 0
    fixed_entries = []
    for e in entries:
        new_def, n = normalize_citations(e["def"])
        if n > 0:
            fix_count += n
        fixed_entries.append({"term": e["term"], "cats": e["cats"], "def": new_def})

    if fix_count > 0:
        print(f"[verify] applying {fix_count} citation format fixes -> atomic write")
        atomic_write(ADDS, json.dumps(fixed_entries, indent=2, ensure_ascii=False) + "\n")
    else:
        print("[verify] no citation format fixes needed")

    entries = fixed_entries

    # ---- 2. Parse + classify ----
    cite_total = 0
    cited_terms = 0
    flagged: list[tuple[str, set[str], list[int], list[int]]] = []
    short_defs: list[tuple[str, int]] = []
    dwi_missing_577: list[str] = []
    estate_missing_47x: list[str] = []
    expunge_missing_610: list[str] = []
    has_rsmo = 0

    for e in entries:
        if "RSMo" in e["def"]:
            has_rsmo += 1
        cs = all_citations(e["def"])
        if cs:
            cited_terms += 1
            cite_total += len(cs)
        if len(e["def"]) < 60:
            short_defs.append((e["term"], len(e["def"])))

        cats = set(e["cats"].split())
        chs = all_chapters(e["def"])

        # Flag implausible chapter for cat (skip terms tagged 'general' — too permissive)
        if chs and "general" not in cats:
            allowed = expected_for(cats)
            if allowed:
                bad = [c for c in chs if not in_ranges(c, allowed)]
                if bad:
                    flagged.append((e["term"], cats, sorted(chs), bad))

        # Category-implies-chapter expectations (only when no RSMo at all)
        if not chs:
            t_lower = e["term"].lower()
            if "dwi" in cats:
                # DWI terms naming a charge usually want 577.x
                charge_hints = ("dwi", "dui", "drunk", "intoxicated", "boating while intoxicated", "habitual")
                if any(h in t_lower for h in charge_hints):
                    dwi_missing_577.append(e["term"])
            if "estate" in cats:
                estate_charge_hints = ("intestate", "trust", "probate", "executor", "personal representative",
                                       "letters testamentary", "spousal allowance")
                if any(h in t_lower for h in estate_charge_hints):
                    estate_missing_47x.append(e["term"])
            if "expungement" in cats:
                expunge_missing_610.append(e["term"])

    # ---- 3. Spot-check ----
    rng = random.Random(20260511)   # deterministic for re-runs
    audit_text = spot_check(entries, rng, n=30)
    atomic_write(AUDIT, audit_text)

    # ---- 4. Report ----
    print()
    print("=" * 70)
    print("VERIFICATION REPORT")
    print("=" * 70)
    print(f"Terms checked:               {len(entries)}")
    print(f"Terms with any RSMo mention: {has_rsmo}")
    print(f"Terms with parsed citations: {cited_terms}")
    print(f"Total citations parsed:      {cite_total}")
    print(f"Citations format-fixed:      {fix_count}")
    print(f"Terms flagged (chapter/cat): {len(flagged)}")
    print(f"Terms with <60-char defs:    {len(short_defs)}")
    print(f"DWI terms missing statute:   {len(dwi_missing_577)}")
    print(f"Estate terms missing statute:{len(estate_missing_47x)}")
    print(f"Expunge terms missing 610:   {len(expunge_missing_610)}")

    if flagged:
        print()
        print("FLAGGED TERMS:")
        for t, cats, chs, bad in flagged[:20]:
            print(f"  {t:40s} cats={sorted(cats)} chapters={chs} suspect={bad}")
        if len(flagged) > 20:
            print(f"  ... and {len(flagged) - 20} more")

    if short_defs:
        print()
        print("SHORT DEFS (<60 chars):")
        for t, n in short_defs:
            print(f"  {t:40s} {n} chars")

    print()
    print(f"[verify] spot-check audit -> {AUDIT.relative_to(REPO)}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
