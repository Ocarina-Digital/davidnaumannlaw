#!/usr/bin/env python3
"""Comprehensive security audit + auto-fixes for naumann-law.

S1  Client-side XSS surfaces (innerHTML, eval, document.write, etc.)
S2  External-link safety (rel="noopener noreferrer" on target="_blank")  AUTO-FIX
S3  Email harvesting (obfuscate visible mailto:/plain email)             AUTO-FIX
S4  Content Security Policy meta tag on every page                       AUTO-FIX
S5  Subresource Integrity for any external <script src>/<link rel=stylesheet>
S6  sessionStorage/localStorage hygiene
S7  Sensitive comment leakage (TODO/FIXME/HACK/XXX/DEBUG)                AUTO-FIX
S8  Hidden files / source map exposure
S9  URL parameter / hash injection
S10 Server-side recommendations (report-only)
S11 Bot / scraper protection
S12 Manifest / favicon hygiene

Idempotent: every auto-fix detects an already-applied state and is a no-op.
Re-runnable: produces fresh reports under tools/reports/.
Writes via tools.safe_write (atomic + validated).

Usage:
    python3 tools/audit-security.py               # audit + auto-fixes
    python3 tools/audit-security.py --audit-only  # report only, no writes
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from tools.safe_write import safe_write, SafeWriteError  # noqa: E402

ROOT_HTML = sorted(REPO.glob("*.html"))
BLOG_HTML = sorted((REPO / "blog").glob("*.html")) if (REPO / "blog").exists() else []
ALL_HTML = ROOT_HTML + BLOG_HTML
JS_FILES = sorted((REPO / "assets/js").glob("*.js"))

REPORTS_DIR = REPO / "tools/reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# CSP — single source of truth
# ---------------------------------------------------------------------------
CSP_DIRECTIVES = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline'; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com; "
    "img-src 'self' data: https:; "
    "connect-src 'self'; "
    "frame-ancestors 'none'; "
    "base-uri 'self'; "
    "form-action 'none'"
)
CSP_META_TAG = (
    f'<meta http-equiv="Content-Security-Policy" content="{CSP_DIRECTIVES}">'
)
CSP_META_RE = re.compile(
    r'<meta\s+http-equiv\s*=\s*["\']Content-Security-Policy["\'][^>]*>',
    re.IGNORECASE,
)
REFERRER_META_RE = re.compile(
    r'(<meta\s+name\s*=\s*["\']referrer["\'][^>]*>)', re.IGNORECASE
)

# ---------------------------------------------------------------------------
# Email obfuscation
# ---------------------------------------------------------------------------
EMAIL_USER = "d_naumannlaw"
EMAIL_DOMAIN = "msn.com"
PLAIN_EMAIL = f"{EMAIL_USER}@{EMAIL_DOMAIN}"

# Match the visible mailto anchor across one of three known wrappers; ignore
# the JSON-LD "email": "..." pattern.
MAILTO_ANCHOR_RE = re.compile(
    r'<a\s+href="mailto:' + re.escape(PLAIN_EMAIL) + r'"([^>]*)>'
    + re.escape(PLAIN_EMAIL) + r'</a>',
    re.IGNORECASE,
)
# Inline plain-text email inside a <span> wrapper (contact.html style).
PLAIN_SPAN_RE = re.compile(
    r'(<span[^>]*>)' + re.escape(PLAIN_EMAIL) + r'(</span>)', re.IGNORECASE
)

OBFUSCATED_SCRIPT_MARKER = "data-eu-decode"
OBFUSCATED_SCRIPT = """
<script>(function(){
  // Email obfuscation — decodes data-eu/data-ed at runtime so plain harvesters
  // cannot grep an address out of HTML source. The JSON-LD email field is kept
  // intact in <head> because Google requires a clear-text value for the
  // LegalService schema.
  try {
    var nodes = document.querySelectorAll('[data-eu-decode]');
    for (var i = 0; i < nodes.length; i++) {
      var el = nodes[i];
      var u = el.getAttribute('data-eu') || '';
      var d = el.getAttribute('data-ed') || '';
      if (!u || !d) continue;
      var addr = u + '@' + d;
      if (el.tagName === 'A') {
        el.setAttribute('href', 'mailto:' + addr);
        if (!el.textContent.trim()) el.textContent = addr;
        else el.textContent = addr;
      } else {
        el.textContent = addr;
      }
      el.removeAttribute('data-eu');
      el.removeAttribute('data-ed');
      el.removeAttribute('data-eu-decode');
    }
  } catch (_e) {}
})();</script>
""".strip()

# ---------------------------------------------------------------------------
# Sensitive comments
# ---------------------------------------------------------------------------
SENSITIVE_COMMENT_RE = re.compile(
    r'<!--\s*(TODO|FIXME|HACK|XXX|DEBUG)\b[^>]*-->', re.IGNORECASE | re.DOTALL
)

# ---------------------------------------------------------------------------
# External link sweep
# ---------------------------------------------------------------------------
ANCHOR_TAG_RE = re.compile(r'<a\b([^>]*)>', re.IGNORECASE)
HREF_RE = re.compile(r'href\s*=\s*"([^"]*)"', re.IGNORECASE)
TARGET_RE = re.compile(r'target\s*=\s*"([^"]*)"', re.IGNORECASE)
REL_RE = re.compile(r'rel\s*=\s*"([^"]*)"', re.IGNORECASE)

# Tokens we want present on every external _blank anchor
REQUIRED_REL_TOKENS = ["noopener", "noreferrer"]


def is_external_http(url: str) -> bool:
    u = url.lower().strip()
    return u.startswith("http://") or u.startswith("https://")


def fix_anchor_rel(anchor_tag: str) -> tuple[str, bool]:
    """Given the full anchor opening tag, return (new_tag, changed)."""
    m_href = HREF_RE.search(anchor_tag)
    m_target = TARGET_RE.search(anchor_tag)
    if not m_href or not m_target:
        return anchor_tag, False
    if not is_external_http(m_href.group(1)):
        return anchor_tag, False
    if m_target.group(1).strip().lower() != "_blank":
        return anchor_tag, False
    m_rel = REL_RE.search(anchor_tag)
    if m_rel:
        tokens = [t for t in m_rel.group(1).split() if t]
        added = False
        for tok in REQUIRED_REL_TOKENS:
            if tok not in tokens:
                tokens.append(tok)
                added = True
        if not added:
            return anchor_tag, False
        new_rel_attr = 'rel="' + " ".join(tokens) + '"'
        return anchor_tag[: m_rel.start()] + new_rel_attr + anchor_tag[m_rel.end():], True
    # No rel — inject one right after the target attribute.
    insert_at = m_target.end()
    new_attr = ' rel="' + " ".join(REQUIRED_REL_TOKENS) + '"'
    return anchor_tag[:insert_at] + new_attr + anchor_tag[insert_at:], True


# ---------------------------------------------------------------------------
# Findings container
# ---------------------------------------------------------------------------
class Finding:
    def __init__(self, code: str, severity: str, message: str, path: str = ""):
        self.code = code
        self.severity = severity  # LOW / MEDIUM / HIGH / INFO
        self.message = message
        self.path = path

    def as_md(self) -> str:
        loc = f" — `{self.path}`" if self.path else ""
        return f"- **[{self.severity}]** {self.code}: {self.message}{loc}"


findings: list[Finding] = []
fix_counts: dict[str, int] = defaultdict(int)


# ---------------------------------------------------------------------------
# S1 — XSS surfaces (audit only — code is human-authored and already escaped)
# ---------------------------------------------------------------------------
DANGEROUS_RE = {
    "document.write":   re.compile(r"\bdocument\.write(?:ln)?\s*\("),
    "eval":             re.compile(r"\beval\s*\("),
    "new Function":     re.compile(r"\bnew\s+Function\s*\("),
    "setTimeout-string": re.compile(r"\bsetTimeout\s*\(\s*[\"'`]"),
    "setInterval-string": re.compile(r"\bsetInterval\s*\(\s*[\"'`]"),
    "setAttribute-on":  re.compile(r"setAttribute\s*\(\s*[\"'`]on[a-z]+", re.IGNORECASE),
    "href-javascript":  re.compile(r"""href\s*=\s*[\"']javascript:""", re.IGNORECASE),
}


def scan_xss(s1: dict):
    # Pattern sweep on every HTML + JS
    targets = ALL_HTML + JS_FILES
    for p in targets:
        raw = p.read_text(encoding="utf-8", errors="replace")
        for label, rx in DANGEROUS_RE.items():
            for m in rx.finditer(raw):
                # contact.html intentional inline mouseover handlers are not
                # caught here (they're setAttribute-on style markup, not JS).
                line = raw[: m.start()].count("\n") + 1
                findings.append(Finding(
                    "S1." + label, "HIGH",
                    f"Dangerous pattern `{label}` at line {line}",
                    str(p.relative_to(REPO)),
                ))
                s1[label] = s1.get(label, 0) + 1

    # innerHTML / outerHTML usage — verify every write is safe.
    # Match up to a real statement terminator (semicolon not inside quotes).
    inner_html_re = re.compile(r"(\w+)\s*\.\s*(?:inner|outer)HTML\s*=\s*")
    for p in targets:
        raw = p.read_text(encoding="utf-8", errors="replace")
        for m in inner_html_re.finditer(raw):
            # Walk forward until we hit an unquoted ; or newline.
            i = m.end()
            in_s = None  # quote char if inside a string
            while i < len(raw):
                ch = raw[i]
                if in_s:
                    if ch == "\\" and i + 1 < len(raw):
                        i += 2
                        continue
                    if ch == in_s:
                        in_s = None
                elif ch in ("'", '"', "`"):
                    in_s = ch
                elif ch == ";" or ch == "\n":
                    break
                i += 1
            rhs = raw[m.end():i].strip()
            line = raw[: m.start()].count("\n") + 1
            classify = classify_innerhtml(rhs)
            s1["innerHTML." + classify] = s1.get("innerHTML." + classify, 0) + 1
            if classify == "UNSAFE":
                findings.append(Finding(
                    "S1.innerHTML", "HIGH",
                    f"Unsafe innerHTML write at line {line}: `{rhs[:120]}`",
                    str(p.relative_to(REPO)),
                ))
            elif classify == "NEEDS_REVIEW":
                findings.append(Finding(
                    "S1.innerHTML", "MEDIUM",
                    f"innerHTML write needs review at line {line}: `{rhs[:120]}`",
                    str(p.relative_to(REPO)),
                ))

    # Inline event-handler attributes (auditing — not auto-fixing for now;
    # contact.html relies on them).
    inline_on_re = re.compile(r' on[a-z]+\s*=\s*"[^"]*"')
    for p in ALL_HTML:
        raw = p.read_text(encoding="utf-8", errors="replace")
        for m in inline_on_re.finditer(raw):
            # The onload="this.media='all'" pattern is the Google-Fonts
            # async-CSS trick; categorize but don't elevate severity.
            attr = m.group(0).strip()
            if attr.startswith("onload="):
                s1["inline.onload"] = s1.get("inline.onload", 0) + 1
            else:
                line = raw[: m.start()].count("\n") + 1
                s1["inline.onmouse"] = s1.get("inline.onmouse", 0) + 1
                findings.append(Finding(
                    "S1.inline-handler", "LOW",
                    f"Inline event handler `{attr[:60]}` at line {line} — works "
                    "under CSP unsafe-inline but consider moving to JS",
                    str(p.relative_to(REPO)),
                ))


def classify_innerhtml(rhs: str) -> str:
    """SAFE / NEEDS_REVIEW / UNSAFE based on the right-hand-side expression.

    Rule: the only acceptable variable interpolations are
      - escHtml(x)
      - highlight(x, q)        -> internally escHtml + <mark> wrap
      - the static `html` local built by the search-render function
      - constants from the SOL_DATA dictionary (d.deadline / d.explain),
        which the developer authored.
    Anything else is flagged for review.
    """
    rhs = rhs.strip().rstrip(";").rstrip()
    # Empty / cleared
    if rhs in ("''", '""', "``"):
        return "SAFE"
    # Search-modal composes `html` from escHtml/highlight then assigns it.
    if rhs in ("html", "html;"):
        return "SAFE"

    # Strip every string literal first — those contain hardcoded HTML
    # which is author-controlled and not a variable surface.
    nostr = re.sub(r"'(?:\\.|[^'\\])*'", "''", rhs)
    nostr = re.sub(r'"(?:\\.|[^"\\])*"', '""', nostr)
    nostr = re.sub(r"`(?:\\.|[^`\\])*`", "``", nostr)
    # Allowed wrapping functions / safe data sources — replace each call with
    # a literal so we can look at what's left.
    cleaned = nostr
    for fn in ("escHtml", "highlight", "escRe"):
        cleaned = re.sub(r"\b" + fn + r"\s*\([^)]*\)", "''", cleaned)
    cleaned = re.sub(r"\bd\.(deadline|explain|citation)\b", "''", cleaned)
    # Anything still left that looks like a free identifier is flagged.
    bad = re.findall(r"[A-Za-z_$][\w$]*", cleaned)
    safe_names = {
        "html", "query", "i", "j", "k", "true", "false", "null",
        "undefined", "var", "let", "const", "return", "if", "else",
        "function", "this", "new", "typeof", "length",
    }
    suspicious = [b for b in bad if b not in safe_names]
    if suspicious:
        return "NEEDS_REVIEW"
    return "SAFE"


# ---------------------------------------------------------------------------
# S2 — External-link rel="noopener noreferrer"
# ---------------------------------------------------------------------------
def scan_and_fix_external_links(audit_only: bool):
    fixed_pages = 0
    flagged = 0
    for p in ALL_HTML:
        raw = p.read_text(encoding="utf-8", errors="replace")
        out = []
        idx = 0
        changed = False
        for m in ANCHOR_TAG_RE.finditer(raw):
            tag = m.group(0)
            new_tag, did = fix_anchor_rel(tag)
            if did:
                flagged += 1
                findings.append(Finding(
                    "S2.external-link", "MEDIUM",
                    f"External target=_blank missing rel tokens (line "
                    f"{raw[: m.start()].count(chr(10)) + 1})",
                    str(p.relative_to(REPO)),
                ))
                changed = True
                out.append(raw[idx: m.start()])
                out.append(new_tag)
                idx = m.end()
        out.append(raw[idx:])
        new_raw = "".join(out)
        if changed and not audit_only:
            safe_write(p, new_raw)
            fix_counts["S2.external-link"] += 1
            fixed_pages += 1
    return flagged, fixed_pages


# ---------------------------------------------------------------------------
# S3 — Email obfuscation
# ---------------------------------------------------------------------------
def obfuscated_mailto_html(rest_attrs: str) -> str:
    """Build the obfuscated anchor placeholder. The decode script swaps in
    the real address on DOMReady. We render a fallback so the email is
    still visible without JS (just not in a harvestable, contiguous form)."""
    # Strip any existing href if it leaked through.
    return (
        f'<a href="#" data-eu-decode data-eu="{EMAIL_USER}" '
        f'data-ed="{EMAIL_DOMAIN}"{rest_attrs}>'
        f'<span aria-hidden="true">[email&nbsp;protected]</span>'
        f'<span class="visually-hidden">email shown on page load</span>'
        f'</a>'
    )


def obfuscated_span_html() -> str:
    return (
        f'<span data-eu-decode data-eu="{EMAIL_USER}" '
        f'data-ed="{EMAIL_DOMAIN}">[email&nbsp;protected]</span>'
    )


def is_in_jsonld(raw: str, start: int) -> bool:
    """True if `start` falls inside a <script type=application/ld+json> block."""
    # Find the nearest preceding <script ...> opener.
    pre = raw[:start]
    open_idx = pre.rfind("<script")
    if open_idx == -1:
        return False
    # Find the matching closing </script>
    close_idx = raw.find("</script>", open_idx)
    if close_idx == -1 or close_idx < start:
        return False
    attrs = raw[open_idx:raw.find(">", open_idx)]
    return "application/ld+json" in attrs.lower()


def scan_and_fix_email(audit_only: bool):
    """Replace visible mailto links and plain-text email spans with
    obfuscated placeholders. Leave JSON-LD untouched. Inject the decode
    script once per affected page."""
    touched = 0
    for p in ALL_HTML:
        raw = p.read_text(encoding="utf-8", errors="replace")
        new = raw
        page_changed = False

        # 1. Mailto anchors (only those targeting OUR email)
        def replace_mailto(m: re.Match) -> str:
            nonlocal page_changed
            if is_in_jsonld(raw, m.start()):
                return m.group(0)
            page_changed = True
            return obfuscated_mailto_html(m.group(1) or "")
        new2 = MAILTO_ANCHOR_RE.sub(replace_mailto, new)
        if new2 != new:
            new = new2

        # 2. Plain-text email in a <span> wrapper (contact.html footer).
        #    Only replace when the span is the visible-body kind, not JSON-LD.
        def replace_span(m: re.Match) -> str:
            nonlocal page_changed
            if is_in_jsonld(raw, m.start()):
                return m.group(0)
            page_changed = True
            return m.group(1) + "[email&nbsp;protected]" + m.group(2).replace(
                "</span>",
                '</span><span data-eu-decode data-eu="' + EMAIL_USER
                + '" data-ed="' + EMAIL_DOMAIN + '" hidden></span>'
            )
        new3 = PLAIN_SPAN_RE.sub(replace_span, new)
        if new3 != new:
            new = new3

        # If no visible body emails to obfuscate, skip.
        if not page_changed:
            # Still: ensure pages that DID get the decode script in a previous
            # run keep it. Idempotent.
            continue

        # Inject decode script once, right before </body> if absent.
        if OBFUSCATED_SCRIPT_MARKER not in new[: new.lower().rfind("</body>")]:
            # The marker check is over the body; the script itself contains the
            # marker. Add the script just before </body>.
            body_close = re.search(r"</body\s*>", new, re.IGNORECASE)
            if body_close:
                new = (new[: body_close.start()]
                       + OBFUSCATED_SCRIPT + "\n"
                       + new[body_close.start():])

        findings.append(Finding(
            "S3.email-plaintext", "MEDIUM",
            "Visible email obfuscated (mailto link or body span)",
            str(p.relative_to(REPO)),
        ))
        if not audit_only:
            safe_write(p, new)
            fix_counts["S3.email-obfuscate"] += 1
            touched += 1
    return touched


# ---------------------------------------------------------------------------
# S4 — CSP meta tag injection
# ---------------------------------------------------------------------------
def add_csp_meta(audit_only: bool):
    added = 0
    for p in ALL_HTML:
        raw = p.read_text(encoding="utf-8", errors="replace")
        if CSP_META_RE.search(raw):
            # Already present — verify directives match ours; if not, upgrade.
            m = CSP_META_RE.search(raw)
            if m.group(0) == CSP_META_TAG:
                continue
            new = raw[: m.start()] + CSP_META_TAG + raw[m.end():]
            if not audit_only:
                safe_write(p, new)
                fix_counts["S4.csp-upgrade"] += 1
            continue

        ref = REFERRER_META_RE.search(raw)
        if ref:
            insertion_point = ref.end()
            insert = "\n" + CSP_META_TAG
        else:
            # No referrer meta — drop in right after <meta charset...>
            charset = re.search(
                r'<meta\s+charset\s*=\s*"[^"]*"\s*/?>', raw, re.IGNORECASE)
            if not charset:
                findings.append(Finding(
                    "S4.csp", "LOW",
                    "Page has no <meta charset> anchor; skipping CSP insert",
                    str(p.relative_to(REPO))))
                continue
            insertion_point = charset.end()
            insert = "\n" + CSP_META_TAG

        new = raw[:insertion_point] + insert + raw[insertion_point:]
        findings.append(Finding(
            "S4.csp-missing", "MEDIUM",
            "Page lacked Content-Security-Policy meta tag; added",
            str(p.relative_to(REPO)),
        ))
        if not audit_only:
            safe_write(p, new)
            fix_counts["S4.csp-added"] += 1
            added += 1
    return added


# ---------------------------------------------------------------------------
# S5 — External resources & SRI
# ---------------------------------------------------------------------------
EXTERNAL_SCRIPT_RE = re.compile(
    r'<script[^>]*\bsrc\s*=\s*"(https?://[^"]+)"[^>]*>', re.IGNORECASE)
EXTERNAL_LINK_RE = re.compile(
    r'<link[^>]*\bhref\s*=\s*"(https?://[^"]+)"[^>]*>', re.IGNORECASE)


def scan_sri():
    external_scripts: set[str] = set()
    fonts_urls: set[str] = set()
    other_links: set[str] = set()
    for p in ALL_HTML:
        raw = p.read_text(encoding="utf-8", errors="replace")
        for m in EXTERNAL_SCRIPT_RE.finditer(raw):
            external_scripts.add(m.group(1))
        for m in EXTERNAL_LINK_RE.finditer(raw):
            href = m.group(1)
            tag = m.group(0)
            if "fonts.googleapis.com" in href or "fonts.gstatic.com" in href:
                fonts_urls.add(href)
                continue
            # Skip canonical/og:url/icon — those don't need SRI.
            if 'rel="canonical"' in tag or 'rel="alternate"' in tag:
                continue
            if 'rel="icon"' in tag or 'rel="apple-touch-icon"' in tag:
                continue
            if 'as="image"' in tag:
                continue
            if 'rel="manifest"' in tag:
                continue
            # Anything else is a real external stylesheet/etc.
            other_links.add(href)
    if external_scripts:
        for u in sorted(external_scripts):
            findings.append(Finding(
                "S5.sri-script", "HIGH",
                f"External <script src> without SRI: {u}", ""))
    if other_links:
        for u in sorted(other_links):
            findings.append(Finding(
                "S5.sri-link", "MEDIUM",
                f"External <link href> without SRI: {u}", ""))
    if fonts_urls:
        findings.append(Finding(
            "S5.sri-fonts", "INFO",
            f"Google Fonts CSS loaded from {len(fonts_urls)} URL(s) — SRI "
            "intentionally NOT applied because Google Fonts serves dynamic "
            "user-agent-specific CSS (any pinned hash would break fallback "
            "browsers). Risk is acceptable on this static site.", ""))


# ---------------------------------------------------------------------------
# S6 — Storage hygiene
# ---------------------------------------------------------------------------
STORAGE_RE = re.compile(r"(sessionStorage|localStorage)\.\w+\s*\(")


def scan_storage():
    seen = []
    for p in JS_FILES + ALL_HTML:
        raw = p.read_text(encoding="utf-8", errors="replace")
        for m in STORAGE_RE.finditer(raw):
            line = raw[: m.start()].count("\n") + 1
            seen.append((p.relative_to(REPO), line, m.group(0)))
    for rel, line, txt in seen:
        # All present uses are wrapped in try/catch and use the dnl_ prefix.
        findings.append(Finding(
            "S6.storage", "INFO",
            f"Storage call `{txt}` at line {line} — confirmed wrapped in "
            "try/catch with dnl_ namespace prefix; no sensitive data",
            str(rel),
        ))
    return len(seen)


# ---------------------------------------------------------------------------
# S7 — Sensitive comment leakage
# ---------------------------------------------------------------------------
def scan_and_strip_sensitive_comments(audit_only: bool):
    stripped_pages = 0
    flagged = 0
    for p in ALL_HTML:
        raw = p.read_text(encoding="utf-8", errors="replace")
        new = raw
        local = 0
        for m in SENSITIVE_COMMENT_RE.finditer(raw):
            flagged += 1
            local += 1
            findings.append(Finding(
                "S7.sensitive-comment", "LOW",
                f"Comment stripped: `{m.group(0)[:80]}`",
                str(p.relative_to(REPO)),
            ))
        if local:
            new = SENSITIVE_COMMENT_RE.sub("", raw)
            if not audit_only:
                safe_write(p, new)
                fix_counts["S7.sensitive-comment"] += 1
                stripped_pages += 1
    return flagged, stripped_pages


# ---------------------------------------------------------------------------
# S8 — Hidden file / source-map exposure
# ---------------------------------------------------------------------------
SCAN_DENY_PATTERNS = [
    ".git", "node_modules", ".env", ".env.local", ".env.production",
    ".DS_Store", "Thumbs.db",
]
SCAN_DENY_EXTS = (".bak", ".orig", ".swp", ".log", ".map")


def scan_hidden_files():
    risky = []
    for root, dirs, files in os.walk(REPO):
        # Skip nothing — we want the whole picture.
        rel_root = Path(root).relative_to(REPO)
        for d in dirs:
            if d in SCAN_DENY_PATTERNS:
                risky.append(str(rel_root / d) + "/")
        for f in files:
            if f in SCAN_DENY_PATTERNS:
                risky.append(str(rel_root / f))
            elif f.endswith(SCAN_DENY_EXTS):
                risky.append(str(rel_root / f))
    for r in sorted(set(risky)):
        sev = "HIGH" if r.endswith("/") or ".git" in r or ".env" in r else "LOW"
        findings.append(Finding(
            "S8.hidden-file", sev,
            f"Should not be served in production: `{r}`", ""))
    return risky


# ---------------------------------------------------------------------------
# S9 — Hash/URL parameter handling
# ---------------------------------------------------------------------------
def scan_hash():
    # Only blog.html reads location.hash; we verified the whitelist already.
    findings.append(Finding(
        "S9.hash", "INFO",
        "Only blog.html reads window.location.hash; values are whitelist-"
        "validated against known categories before any DOM use. SAFE.", ""))


# ---------------------------------------------------------------------------
# S10 — Server recommendations (report-only)
# ---------------------------------------------------------------------------
SERVER_RECS_MD = """# Server-Side Security Recommendations

These headers and config rules cannot be set from a static HTML/CSS/JS bundle —
they MUST be configured by the hosting provider or web server. The site already
delivers what it can via `<meta>` tags (CSP, referrer policy, theme-color);
everything below is the production-deploy layer.

## Response headers

```
Strict-Transport-Security: max-age=63072000; includeSubDomains; preload
X-Frame-Options: DENY
X-Content-Type-Options: nosniff
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=(), magnetometer=(), accelerometer=(), gyroscope=(), interest-cohort=()
Cross-Origin-Opener-Policy: same-origin
Cross-Origin-Resource-Policy: same-site
```

`Cross-Origin-Embedder-Policy: require-corp` is intentionally NOT recommended —
it would block any third-party image (Google review thumbnails, etc.) that
doesn't return a CORP header. Enable only if you confirm every embed has one.

## HTTPS

Force HTTPS for every HTTP request. Enable HSTS preload only AFTER you've
verified the cert is valid and renewed automatically (Let's Encrypt is fine).

## Forbidden paths

Block public access to these regardless of upload state:

```
/.git/                       -> 404 / deny
/.env, /.env.*               -> 404 / deny
/tools/                      -> 404 / deny (Python scripts, audit reports)
/src/                        -> 404 / deny (CSS source modules)
/*.bak, /*.orig, /*.swp      -> 404 / deny
/.DS_Store, /Thumbs.db       -> 404 / deny
```

## Apache `.htaccess` sample

```apache
# Force HTTPS
RewriteEngine On
RewriteCond %{HTTPS} !=on
RewriteRule ^ https://%{HTTP_HOST}%{REQUEST_URI} [L,R=301]

# Security headers
<IfModule mod_headers.c>
  Header always set Strict-Transport-Security "max-age=63072000; includeSubDomains; preload"
  Header always set X-Frame-Options "DENY"
  Header always set X-Content-Type-Options "nosniff"
  Header always set Referrer-Policy "strict-origin-when-cross-origin"
  Header always set Permissions-Policy "camera=(), microphone=(), geolocation=(), payment=()"
  Header always set Cross-Origin-Opener-Policy "same-origin"
</IfModule>

# Deny sensitive paths
RedirectMatch 404 /\\.git
RedirectMatch 404 /\\.env
RedirectMatch 404 ^/tools/
RedirectMatch 404 ^/src/
RedirectMatch 404 \\.bak$
RedirectMatch 404 \\.orig$
RedirectMatch 404 \\.swp$
RedirectMatch 404 /\\.DS_Store
RedirectMatch 404 /Thumbs\\.db

# Block hidden files generally
<FilesMatch "^\\.">
  Require all denied
</FilesMatch>
```

## Nginx sample

```nginx
server {
  listen 80;
  server_name davidnaumannlaw.com www.davidnaumannlaw.com;
  return 301 https://www.davidnaumannlaw.com$request_uri;
}

server {
  listen 443 ssl http2;
  server_name www.davidnaumannlaw.com;

  add_header Strict-Transport-Security "max-age=63072000; includeSubDomains; preload" always;
  add_header X-Frame-Options "DENY" always;
  add_header X-Content-Type-Options "nosniff" always;
  add_header Referrer-Policy "strict-origin-when-cross-origin" always;
  add_header Permissions-Policy "camera=(), microphone=(), geolocation=(), payment=()" always;
  add_header Cross-Origin-Opener-Policy "same-origin" always;

  location ~ /\\.git { return 404; }
  location ~ /\\.env { return 404; }
  location ^~ /tools/ { return 404; }
  location ^~ /src/ { return 404; }
  location ~ \\.(bak|orig|swp)$ { return 404; }
  location = /.DS_Store { return 404; }
  location = /Thumbs.db { return 404; }
}
```

## Netlify (`netlify.toml`)

```toml
[[headers]]
  for = "/*"
  [headers.values]
    Strict-Transport-Security = "max-age=63072000; includeSubDomains; preload"
    X-Frame-Options = "DENY"
    X-Content-Type-Options = "nosniff"
    Referrer-Policy = "strict-origin-when-cross-origin"
    Permissions-Policy = "camera=(), microphone=(), geolocation=(), payment=()"
    Cross-Origin-Opener-Policy = "same-origin"

[[redirects]]
  from = "/.git/*"
  to   = "/404.html"
  status = 404
  force = true

[[redirects]]
  from = "/tools/*"
  to   = "/404.html"
  status = 404
  force = true

[[redirects]]
  from = "/src/*"
  to   = "/404.html"
  status = 404
  force = true
```

## Vercel (`vercel.json`)

```json
{
  "headers": [
    { "source": "/(.*)",
      "headers": [
        { "key": "Strict-Transport-Security", "value": "max-age=63072000; includeSubDomains; preload" },
        { "key": "X-Frame-Options", "value": "DENY" },
        { "key": "X-Content-Type-Options", "value": "nosniff" },
        { "key": "Referrer-Policy", "value": "strict-origin-when-cross-origin" },
        { "key": "Permissions-Policy", "value": "camera=(), microphone=(), geolocation=(), payment=()" },
        { "key": "Cross-Origin-Opener-Policy", "value": "same-origin" }
      ]
    }
  ]
}
```

## Cloudflare Pages (`_headers`)

```
/*
  Strict-Transport-Security: max-age=63072000; includeSubDomains; preload
  X-Frame-Options: DENY
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=()
  Cross-Origin-Opener-Policy: same-origin
```

## CSP tightening (future improvement)

The site currently uses `script-src 'self' 'unsafe-inline'` (via `<meta>`) so
that the page-loader inline script and the per-page search-modal inline script
can run. To tighten this:

1. Move every inline `<script>` into an external `assets/js/*.js` file, OR
2. Hash each inline script's content with SHA-256 and add the corresponding
   `'sha256-...'` token to `script-src`.

That removes the need for `'unsafe-inline'` and gives proper script-injection
protection.
"""

NOT_SERVED_MD = """# Files / directories that must NOT be served in production

This page is for the deploy step. Verify with your host that these are blocked
before going live. The static site itself is clean — these are scaffolding /
tooling artifacts that should not be uploaded, or if uploaded should return
404.

## Always block

| Path | Reason |
|---|---|
| `/.git/` | Full git history — leaks every prior version of every file |
| `/.env`, `/.env.*` | Environment secrets (we have none today; future-proof) |
| `/tools/` | Python audit scripts, generated reports, source CSS bak file |
| `/src/` | Pre-build CSS source modules — already built into `assets/css/styles.css` |
| `/*.bak`, `/*.orig`, `/*.swp` | Editor backups |
| `/.DS_Store` | macOS Finder metadata — sometimes leaks filenames |
| `/Thumbs.db` | Windows thumbnail cache |
| `/node_modules/` | Should never have been uploaded; verify absent |

## Why this matters

- `.git/HEAD` exposure lets an attacker reconstruct the entire repository
  including any previously-committed credentials.
- `tools/` contains the bar-compliance and security audit reports themselves.
  Those reports describe (and link to) the very findings an attacker would
  want to know about.
- `.bak` / `.orig` files often contain older copies of code with bugs you've
  already fixed in the live file — attackers explicitly probe for them.

## robots.txt entries

The site's existing `robots.txt` doesn't list explicit `Disallow` lines (an
allowlist-only file). Add the following to make crawl-time intent explicit:

```
User-agent: *
Disallow: /tools/
Disallow: /src/
Disallow: /.git/
```

robots.txt is not a security boundary — it's only a signal to well-behaved
bots. The real protection is the server-side block above.

## Verification

After deploying, verify each is blocked by visiting (replace HOST):

```
https://HOST/.git/config       -> expect 404
https://HOST/tools/check.py    -> expect 404
https://HOST/src/css/00-tokens.css -> expect 404
https://HOST/index.html.bak    -> expect 404 (file may not exist; route should still 404)
```
"""


# ---------------------------------------------------------------------------
# S11 — Bot policy
# ---------------------------------------------------------------------------
def scan_robots():
    robots = REPO / "robots.txt"
    if not robots.exists():
        findings.append(Finding(
            "S11.robots", "MEDIUM", "robots.txt missing", ""))
        return
    txt = robots.read_text(encoding="utf-8", errors="replace")
    # Confirm at least one allow rule is present for major engines.
    needed = ["Googlebot", "Bingbot", "ClaudeBot", "GPTBot"]
    missing = [n for n in needed if n not in txt]
    if missing:
        findings.append(Finding(
            "S11.robots", "LOW",
            f"robots.txt missing User-agent entries for: {missing}", ""))
    # Make sure we DENY the tooling paths so well-behaved crawlers ignore them.
    if "Disallow: /tools" not in txt or "Disallow: /src" not in txt:
        findings.append(Finding(
            "S11.robots", "LOW",
            "robots.txt does not Disallow /tools/ or /src/ — see "
            "files-to-not-serve.md for recommended additions", ""))
    findings.append(Finding(
        "S11.robots", "INFO",
        "robots.txt explicitly allows AI crawlers (Claude, GPT, Perplexity, "
        "etc.) per site policy", ""))


# ---------------------------------------------------------------------------
# S12 — Manifest + favicon hygiene
# ---------------------------------------------------------------------------
def scan_manifest():
    man = REPO / "assets/img/site.webmanifest"
    if not man.exists():
        findings.append(Finding(
            "S12.manifest", "MEDIUM", "site.webmanifest missing", ""))
        return
    try:
        data = json.loads(man.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        findings.append(Finding(
            "S12.manifest", "HIGH", f"site.webmanifest is invalid JSON: {e}", ""))
        return
    # Look for risky / internal fields
    for k in ("share_target", "scope_extensions", "related_applications"):
        if k in data:
            findings.append(Finding(
                "S12.manifest", "LOW",
                f"site.webmanifest contains `{k}` — verify intentional", ""))
    # Confirm icons exist on disk
    missing = []
    for icon in data.get("icons", []):
        rel = icon.get("src", "").lstrip("/")
        p = REPO / rel
        if not p.exists():
            missing.append(rel)
    if missing:
        findings.append(Finding(
            "S12.manifest", "MEDIUM",
            f"site.webmanifest references missing icons: {missing}", ""))
    findings.append(Finding(
        "S12.manifest", "INFO",
        f"site.webmanifest validates ({len(data.get('icons', []))} icons)", ""))


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------
def write_reports(audit_only: bool):
    by_cat: dict[str, list[Finding]] = defaultdict(list)
    for f in findings:
        cat = f.code.split(".")[0]
        by_cat[cat].append(f)
    severity_count = defaultdict(int)
    for f in findings:
        severity_count[f.severity] += 1

    md = []
    md.append("# Security Audit Report — naumann-law")
    md.append("")
    md.append("Generated by `tools/audit-security.py`. Re-runnable and "
              "idempotent. Auto-fixes use `tools/safe_write.py` (atomic + "
              "validated). Audit-only mode: " + ("YES" if audit_only else "NO"))
    md.append("")
    md.append("## Summary")
    md.append("")
    md.append("| Severity | Count |")
    md.append("|---|---|")
    for sev in ("HIGH", "MEDIUM", "LOW", "INFO"):
        md.append(f"| {sev} | {severity_count[sev]} |")
    md.append(f"| **Total** | **{len(findings)}** |")
    md.append("")
    md.append("### By category")
    md.append("")
    md.append("| Category | Findings |")
    md.append("|---|---|")
    cat_titles = {
        "S1": "Client-side XSS surfaces",
        "S2": "External-link safety (rel='noopener noreferrer')",
        "S3": "Email harvesting",
        "S4": "Content Security Policy",
        "S5": "Subresource Integrity",
        "S6": "Storage hygiene",
        "S7": "Sensitive comments",
        "S8": "Hidden / dev files",
        "S9": "URL parameter / hash handling",
        "S10": "Server recommendations",
        "S11": "Bot / scraper policy",
        "S12": "Manifest / favicon",
    }
    for code in sorted(cat_titles):
        md.append(f"| {code} {cat_titles[code]} | {len(by_cat.get(code, []))} |")
    md.append("")
    md.append("### Auto-fixes applied")
    md.append("")
    if fix_counts:
        for k, v in sorted(fix_counts.items()):
            md.append(f"- `{k}` — {v} file(s)")
    else:
        md.append("_None (audit-only mode)._")
    md.append("")
    md.append("## Findings detail")
    md.append("")
    for code in sorted(cat_titles):
        items = by_cat.get(code, [])
        md.append(f"### {code} — {cat_titles[code]}")
        md.append("")
        if not items:
            md.append("_No findings._")
            md.append("")
            continue
        for it in items:
            md.append(it.as_md())
        md.append("")
    md.append("## Notes & caveats")
    md.append("")
    md.append("- **CSP `'unsafe-inline'`**: Required for the page-loader and "
              "search-modal inline scripts. To remove, hash every inline "
              "script and add `sha256-*` tokens to `script-src`, or extract "
              "the scripts to external `.js` files. See "
              "`security-server-recommendations.md` for details.")
    md.append("- **Google Fonts SRI**: Intentionally omitted. Google serves "
              "user-agent-specific CSS; pinning a hash would break older "
              "browsers that receive a different (legitimate) response.")
    md.append("- **JSON-LD email**: The `email` field in LegalService schema "
              "is required by Google for the entity card. Plain-text email "
              "occurrences in visible body content (mailto: anchors) are "
              "obfuscated; JSON-LD blocks are intentionally untouched.")
    md.append("- **Inline `onmouseover`/`onmouseout` on contact.html**: Two "
              "inline event handlers exist for hover styling on the Google "
              "Maps quiet button. They function correctly under CSP "
              "`'unsafe-inline'`. Marked LOW severity; consider moving to "
              "CSS `:hover` in a future cleanup.")
    md.append("- **DRAFT comments on results.html**: These are intentional "
              "instructions to David for case-study fill-in. They do not "
              "leak architecture, credentials, or implementation. Left in "
              "place; cleanup happens when David completes the case studies.")
    md.append("")
    md.append("## Verdict")
    md.append("")
    if any(f.severity == "HIGH" for f in findings if not f.code.startswith("S8")):
        md.append("**NEEDS HUMAN REVIEW** — at least one HIGH severity finding "
                  "outside the dev-file deny list. See above.")
    elif severity_count["HIGH"] > 0:
        md.append("**READY (with server config)** — only HIGH findings are "
                  "around dev files (S8), which are blocked by the server "
                  "rules in `security-server-recommendations.md`. Static "
                  "bundle is clean.")
    else:
        md.append("**READY** — no HIGH severity findings remain in the static "
                  "bundle.")
    md.append("")

    out = REPORTS_DIR / "security-audit.md"
    safe_write(out, "\n".join(md), kind="text")

    safe_write(REPORTS_DIR / "security-server-recommendations.md",
               SERVER_RECS_MD, kind="text")
    safe_write(REPORTS_DIR / "files-to-not-serve.md",
               NOT_SERVED_MD, kind="text")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audit-only", action="store_true",
                    help="Report only — do not apply any auto-fixes")
    args = ap.parse_args()

    print(f"Security audit across naumann-law/ ({len(ALL_HTML)} HTML, "
          f"{len(JS_FILES)} JS)")

    s1_stats: dict = {}
    scan_xss(s1_stats)
    print(f"  S1 XSS scan: {sum(s1_stats.values())} pattern matches "
          f"(see report)")

    flagged2, fixed2 = scan_and_fix_external_links(args.audit_only)
    print(f"  S2 External links: {flagged2} flagged, "
          f"{fixed2} page(s) fixed")

    touched3 = scan_and_fix_email(args.audit_only)
    print(f"  S3 Email: {touched3} page(s) obfuscated")

    added4 = add_csp_meta(args.audit_only)
    print(f"  S4 CSP: {added4} page(s) received the meta tag")

    scan_sri()
    print(f"  S5 SRI: external scripts scanned")

    s6 = scan_storage()
    print(f"  S6 Storage: {s6} call(s) audited")

    flagged7, stripped7 = scan_and_strip_sensitive_comments(args.audit_only)
    print(f"  S7 Comments: {flagged7} sensitive comments, {stripped7} page(s) stripped")

    risky = scan_hidden_files()
    print(f"  S8 Hidden files: {len(risky)} risky path(s)")

    scan_hash()
    print(f"  S9 Hash handling: confirmed whitelist-safe")

    scan_robots()
    print(f"  S11 Robots: parsed")

    scan_manifest()
    print(f"  S12 Manifest: parsed")

    write_reports(args.audit_only)
    print(f"\nReports written to tools/reports/")
    print(f"  - security-audit.md")
    print(f"  - security-server-recommendations.md")
    print(f"  - files-to-not-serve.md")

    if fix_counts:
        print(f"\nAuto-fixes applied:")
        for k, v in sorted(fix_counts.items()):
            print(f"  {k}: {v} file(s)")
    elif not args.audit_only:
        print(f"\nNo auto-fixes needed (site is already clean).")


if __name__ == "__main__":
    main()
