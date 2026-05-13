#!/usr/bin/env python3
"""QA fix script — applies atomic fixes for issues found by qa-sweep.py."""
import os
import re
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

def atomic_write(path, data):
    d = path.parent
    fd, tmp = tempfile.mkstemp(prefix=".qafix_", dir=str(d))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(data)
        os.replace(tmp, path)
    except Exception:
        try: os.remove(tmp)
        except OSError: pass
        raise

def atomic_write_bytes(path, data):
    d = path.parent
    fd, tmp = tempfile.mkstemp(prefix=".qafix_", dir=str(d))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    except Exception:
        try: os.remove(tmp)
        except OSError: pass
        raise

def fix_article_css_nulls():
    p = REPO / "assets/css/article.css"
    raw = p.read_bytes()
    if b"\x00" in raw:
        cleaned = raw.replace(b"\x00", b"")
        cleaned = cleaned.rstrip() + b"\n"
        atomic_write_bytes(p, cleaned)
        nulls = raw.count(b"\x00")
        print(f"  Fixed article.css: stripped {nulls} null bytes")
    else:
        print("  article.css: no nulls")

MISSING_CSS = """
/* === FOOTER LEGAL BLOCK (added by qa-fix) === */
.foot-legal{display:grid;grid-template-columns:auto 1fr;gap:14px 28px;align-items:start;padding:28px 0 6px;border-top:1px solid rgba(255,255,255,0.08);margin-top:24px;font-family:var(--body)}
.foot-legal-eb{font-family:var(--mono);font-size:10px;letter-spacing:0.22em;text-transform:uppercase;color:var(--brass);font-weight:500;padding-top:2px;white-space:nowrap}
.foot-legal-disclaimer{font-size:12.5px;line-height:1.6;color:rgba(235,240,246,0.62);max-width:78ch;font-style:normal;letter-spacing:-0.002em}
.foot-legal-rule{grid-column:1 / -1;display:block;height:1px;background:rgba(255,255,255,0.06);margin:6px 0 4px}
.foot-legal-copy{grid-column:1 / -1;font-family:var(--mono);font-size:10.5px;letter-spacing:0.18em;text-transform:uppercase;color:rgba(235,240,246,0.55)}
.foot-legal-meta{grid-column:1 / -1;font-size:11.5px;line-height:1.55;color:rgba(235,240,246,0.42);max-width:78ch;font-style:italic;font-family:var(--serif)}
.foot-legal-links{grid-column:1 / -1;display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;font-family:var(--mono);font-size:10px;letter-spacing:0.16em;text-transform:uppercase;padding-top:8px}
.foot-legal-links a{color:rgba(235,240,246,0.55);transition:color 0.2s}
.foot-legal-links a:hover{color:var(--brass-l)}
.foot-legal-links .sep{color:rgba(235,240,246,0.22)}
@media (max-width:760px){.foot-legal{grid-template-columns:1fr;gap:10px}.foot-legal-eb{padding-top:0}}
/* === PRACTICE-AREA NUMBERED CARDS === */
.pa-item-card,.why-card{position:relative;display:grid;grid-template-columns:auto 1fr;gap:18px;padding:24px 28px;background:#fff;border:1px solid var(--rule);border-radius:8px;box-shadow:var(--shadow-sm);transition:transform 0.25s var(--ease),box-shadow 0.25s var(--ease),border-color 0.25s var(--ease)}
.pa-item-card:hover,.why-card:hover{transform:translateY(-2px);box-shadow:var(--shadow-md);border-color:var(--brass-l)}
.pa-item-num,.why-num{font-family:var(--mono);font-size:11px;font-weight:500;letter-spacing:0.2em;color:var(--brass-d);background:var(--bone);border-radius:4px;padding:6px 10px;height:fit-content;line-height:1;align-self:start;min-width:36px;text-align:center}
.pa-item-card h3,.why-card h3{font-family:var(--display);font-size:20px;font-weight:500;letter-spacing:-0.012em;color:var(--ink);margin:0 0 6px;line-height:1.25}
.pa-item-card p,.why-card p{font-size:15px;line-height:1.6;color:var(--muted);margin:0}
@media (max-width:640px){.pa-item-card,.why-card{padding:20px;gap:14px}.pa-item-card h3,.why-card h3{font-size:18px}}
/* === SOL CHECKER RESULT CTA === */
.sol-result-cta{display:inline-flex;align-items:center;gap:10px;margin-top:18px;padding:14px 22px;background:var(--ink);color:var(--paper);border-radius:6px;font-family:var(--mono);font-size:11.5px;font-weight:500;letter-spacing:0.16em;text-transform:uppercase;transition:background 0.25s,transform 0.25s}
.sol-result-cta:hover{background:var(--ink-2);transform:translateY(-1px)}
.sol-result-cta::after{content:'\\2192';font-family:var(--body);font-weight:300;font-size:16px}
"""

def append_missing_css():
    p = REPO / "assets/css/styles.css"
    txt = p.read_text(encoding="utf-8")
    if "=== FOOTER LEGAL BLOCK (added by qa-fix)" in txt:
        print("  styles.css: missing-class block already present")
        return
    new = txt.rstrip() + "\n" + MISSING_CSS.lstrip() + "\n"
    atomic_write(p, new)
    rules = MISSING_CSS.count("{")
    print(f"  Appended {rules} CSS rules to styles.css for missing classes")

def main():
    print("=== QA fix pass ===")
    fix_article_css_nulls()
    append_missing_css()
    print("Done.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
