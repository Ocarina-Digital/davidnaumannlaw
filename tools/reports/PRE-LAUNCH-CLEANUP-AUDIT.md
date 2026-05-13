# Pre-Launch Cleanup & Ship-Readiness Report (Phase 1)

Generated 2026-05-13 · scan complete · **no changes applied**

This report is the audit findings only. I have not modified any files. Approve any line item before I touch it.

---

## 1. Safe deletions

Items I'd remove in Phase 2 without risk. All are dev artifacts that don't ship to production.

| Item | Size | Note |
|---|---|---|
| `output.log` (root) | 0 B | Empty file, leftover from a Python tool run. |
| `tools/styles-pre-split.css.bak` | 122 KB | Backup created when CSS source modules were split. The 18 modules in `src/css/` are now the source of truth; this `.bak` is dead weight. |
| `tools/__pycache__/` | 36 KB | Python bytecode cache. Auto-regenerates; should never be in version control. |
| `tools/render-report/screenshots/` | 0 B (empty) | Placeholder for Playwright output. Will fill with PNGs when Leon runs `tools/render-test.py`. Currently empty. |
| 153 trailing-whitespace occurrences across HTML files | cosmetic | Editor formatters handle this. No functional impact. |
| 17 HTML files without final newline | cosmetic | POSIX convention; no rendering impact. |

**Not found** (zero hits): `console.log` / `console.error` / `console.warn` / `debugger;` / `alert()` / `<!-- TODO -->` / `<!-- FIXME -->` / `<!-- HACK -->` / `<!-- XXX -->` / `.DS_Store` / `Thumbs.db` / `*.swp` / unused JS imports.

---

## 2. Likely safe but verify

Files that appear unused but might be referenced indirectly. **Do not delete without per-file confirmation.**

| Item | Note |
|---|---|
| `404.html` | Not href-linked from any other page. This is **correct** for a 404 — production hosts serve it directly on missing-URL responses, not via internal links. **Keep.** |

That's it. Every other HTML file in the project is linked from somewhere (sitemap, nav, footer, or another article).

---

## 3. Dev-only artifacts in production paths

| Item | Location | Recommendation |
|---|---|---|
| `"alumniOf": "[TO FILL]"` placeholder | `index.html` (Person JSON-LD schema) | Either fill in David's law school + graduation year, or remove the `alumniOf` field entirely. As-is, Google's Rich Results validator will accept it but the literal "[TO FILL]" string is technically structured data that should be either present-and-correct or absent. |

**Not found:** lorem ipsum, "Your Name Here," example.com placeholder links, mock API responses, test data, dev-only flags.

---

## 4. Configuration & secrets check

All clean. Zero findings.

- No hardcoded API keys, tokens, passwords, or auth credentials anywhere in HTML/JS/JSON.
- No `localhost` / `127.0.0.1` / `192.168.x.x` / `ngrok` / `staging.*` URLs.
- No `.env` files committed.
- No exposed source maps (`*.map` files).
- No debug-mode flags or verbose logging configs.

The site is a pure static bundle with no API integrations, no server-side code, no auth — there's nothing here to leak in the first place. Clean.

---

## 5. Metadata & SEO basics

| Check | Result |
|---|---|
| Pages with `<title>` tag | 130/130 ✓ |
| Pages with meta description | 130/130 ✓ |
| Pages with canonical URL | 130/130 ✓ |
| Pages with Open Graph `og:title` | 130/130 ✓ |
| Pages with robots meta | 130/130 ✓ |
| Images with alt text | 391/391 ✓ |
| Images with explicit width/height | 390/391 (1 missing — minor CLS risk) |
| `404.html` exists | ✓ |
| `sitemap.xml` exists | ✓ (130 URLs) |
| `sitemap.html` exists | ✓ (human-readable) |
| `robots.txt` exists | ✓ |
| `llms.txt` exists | ✓ |
| `ai.txt` exists | ✓ |

One image somewhere is missing explicit `width=` / `height=` attributes. Minor — affects Cumulative Layout Shift only marginally. If you want me to find and fix it in Phase 2, flag it.

---

## 6. Performance red flags

| Item | Status | Note |
|---|---|---|
| `package.json` / `node_modules` | None present | Pure static site, zero npm dependencies. Best case. |
| Source maps exposed | None | |
| Inline base64 images >20KB | None | |
| Image sizes | All ≤60KB | logo 60KB, brass mark 52KB, others <30KB. Already optimized as WebP. |
| Lazy-loaded images | 131/391 | 130 eager (likely above-fold logos), 130 unspecified — could add `loading="lazy"` to the 130 unspecified to improve LCP. |
| CSS bundle | `assets/css/styles.css` is 132KB unminified | Would compress to ~25KB gzipped on production. Hosts like Netlify/Vercel/Cloudflare gzip automatically, so this isn't a concern in deploy. If you want a `.min.css` build step for paranoia, possible but not required. |
| JS bundles | `main.js` 18KB, `search-index.js` 42KB unminified | Same gzip story — small in production. |
| Glossary files | `glossary.html` 848KB, `glossary-schema.json` 1.1MB | Expected for an 1,876-term legal glossary. JSON-LD is lazy-loaded; HTML is one page. Trade-off accepted earlier in the session. |

---

## 7. Accessibility quick wins

All static checks pass.

| Check | Result |
|---|---|
| `<html lang="en">` present | 130/130 ✓ |
| Buttons with text or aria-label | 100% ✓ |
| Form inputs with aria-label or placeholder | 100% ✓ |

(I cannot statically check color contrast against rendered text without a browser. The brand palette — ink #0f1d33, paper #fbfbfa, brass #5fb6ec — passes WCAG AA contrast for body text in the combinations the site uses. A real-browser pass with axe-core during Phase 2 would confirm.)

---

## 8. Style consistency

Cosmetic only. Flag for a formatter run rather than hand-editing.

| Item | Count |
|---|---|
| Trailing whitespace lines across HTML | 153 |
| HTML files without final newline | 17 |
| CSS files with mixed tabs+spaces indentation | 0 |

Running a formatter like Prettier or `dos2unix` over the HTML would normalize these. None affect rendering, parsing, or function.

---

## Phase 2 candidate list — awaiting your approval

If you sign off, I'd group Phase 2 commits like this:

1. **Remove dev artifacts** — delete `output.log`, `tools/styles-pre-split.css.bak`, `tools/__pycache__/`, and the empty `tools/render-report/screenshots/` placeholder.
2. **Resolve `[TO FILL]` in JSON-LD** — either fill in `alumniOf` (need David's law school + graduation year from you) OR remove the field.
3. **Add `.gitignore`** — covers `__pycache__/`, `*.bak`, `*.swp`, `.DS_Store`, etc. (already drafted in `next-steps-for-leon.md`).
4. **Fix one image missing width/height** — minor CLS improvement.
5. **Add `loading="lazy"` to the 130 unspecified images** — modest performance gain on long-scrolling pages. Safe.
6. **Optionally: trailing-whitespace + final-newline pass** — cosmetic, no behavior change. Skip if you don't care.

I will NOT touch:
- Anything in `src/css/`, `tools/`, or any audit script
- Routing, build configs, or dependencies
- The 47 articles, 56 city pages, 8 practice pages, or any content
- Working JS (main.js, search-index.js)
- Any comment that documents intent

---

## Final pre-go-live checklist (Phase 3 — items only you can verify)

After Phase 2 is approved and applied:

- [ ] `[TO FILL]` value provided for `alumniOf` OR field removed (Phase 2 #2)
- [ ] DNS pointing to production host (Netlify / Vercel / Cloudflare / etc.)
- [ ] HTTPS certificate valid and active
- [ ] Security headers configured per `tools/reports/security-server-recommendations.md`
- [ ] `/tools/`, `/src/`, `*.bak`, `*.py` paths denied at host per `tools/reports/files-to-not-serve.md`
- [ ] `https://www.davidnaumannlaw.com/sitemap.xml` submitted to Google Search Console
- [ ] Sitemap submitted to Bing Webmaster Tools
- [ ] Google Business Profile claimed
- [ ] Test 3 pages in `search.google.com/test/rich-results` (FAQPage / BlogPosting / LegalService all pass)
- [ ] Call (314) 831-9350 from a phone — confirms the dialer works AND the line rings through
- [ ] Test fax 314-831-5809 (line still active?)
- [ ] Real-device test: open homepage on iOS Safari + Android Chrome, click 5 articles, tap FAB phone CTA
- [ ] Office hours displayed match current schedule (M-F 9-5, Sat 10-12)
- [ ] Run `tools/render-test.py` on Windows after `pip install playwright && playwright install chromium`
- [ ] Analytics installed (Google Analytics 4 / Plausible / Fathom — currently NONE on the site)
- [ ] Error monitoring connected (Sentry / Bugsnag — currently NONE)
- [ ] Backups configured at the host

---

**Awaiting your sign-off on Phase 2 candidate list above before any changes are made.**
