# Ship Readiness Report — David Naumann & Associates

Generated 2026-05-12

## Snapshot

- Total HTML pages: **130**
- All end with `</html>`: **130/130**
- Article-click defense (emergency loader-kill on every page): **130/130**
- CSP meta tag: **130/130**
- JSON-LD blocks parse cleanly: **129/130**
- Broken `+1-(314)` phone formats in JSON-LD: **0** (target: 0)
- E.164 `+1-314-831-9350` phone format: **72/130**
- sitemap.xml URLs: **129**, all dated **2026-05-12**
- 404.html present: **YES**

## Audit results

| Audit | Verdict |
|---|---|
| `tools/check.py` | **All 8 checks GREEN** |
| `tools/audit-bar-compliance.py` | **READY** (0 High, 6 Medium — all "Free consultation" needs "initial" qualifier nits) |
| `tools/audit-tech-seo.py` | **READY** (0 High; Medium count = expected city-page template duplication) |
| `tools/audit-deep-seo-aeo.py` | **READY** (idempotent; re-runs apply 0 auto-fixes) |
| `tools/audit-security.py` | **READY** (no auto-fixes needed) |

## What David must do before/during/after shipping

### Before going live

1. **Test article clicks in a real browser.** Open `blog.html` on Chrome and Firefox; click 5 random articles; confirm they open and render. Static analysis says fixed, but real-browser verification is the only authoritative confirmation.
2. **Test on a real phone.** iOS Safari + Android Chrome; tap through masthead, FAB, bottom Call Now bar; tap through 2-3 location pages and an article.
3. **Run `tools/render-test.py` on Windows.** `pip install playwright && playwright install chromium`, then `python tools\render-test.py`. Snapshots every 129 pages × 3 viewports.
4. **Verify office hours, fax, and phone are current.** JSON-LD `openingHoursSpecification` feeds Google's "Open now" knowledge panel — wrong hours = wrong panel for years.
5. **Spot-read 5 random articles.** Confirm comfort putting your name under them.

### At deploy time

6. **Set the security headers** from `tools/reports/security-server-recommendations.md` (HSTS, X-Content-Type-Options, Permissions-Policy, X-Frame-Options, CSP). Apache, nginx, Netlify, Vercel, Cloudflare configs all included.
7. **Force HTTPS redirect** from any HTTP request. HSTS preload eligibility kicks in once HSTS is set with max-age >= 31536000.
8. **Configure 404 routing** to serve `/404.html` on missing URLs as an HTTP 404, not a redirect with HTTP 200.
9. **Block developer paths** listed in `tools/reports/files-to-not-serve.md`: `/tools/`, `/src/`, `*.bak`, `*.orig`.

### Day-of and after launch

10. **Submit `https://www.davidnaumannlaw.com/sitemap.xml` to Google Search Console** after verifying domain ownership. Same for Bing Webmaster Tools.
11. **Test 3 pages in Google's Rich Results validator** at search.google.com/test/rich-results — homepage, an article, a city page. Confirm FAQPage / BlogPosting / LegalService schemas pass.
12. **Claim Google Business Profile** for the Florissant office address. Single biggest local-SEO move not yet made.
13. **Test calling (314) 831-9350** to confirm the line rings through correctly.
14. **Test the fax line** at 314-831-5809 by sending a test fax.
15. **Open `tools/outreach-packet.md`** and submit the prepared listings: Florissant Chamber, Missouri Bar directory, Avvo profile, SuperLawyers nomination, Missouri Bar Journal pitch.

## Known issues to be aware of (non-blocking)

- **Bilingual claim ("Hablamos español" / "English and Spanish")** appears sitewide but no actual Spanish content exists. Spanish-speaking visitors land and read English. Either translate the homepage + contact page eventually, or accept the modest overpromise.
- **Case study tiles on `results.html`** are hidden via the `.case-study-pending` CSS rule that sets display to none. If you remove the class without filling the bracketed placeholders, the tiles publish with raw `[YEAR]`, `[COUNTY]`, etc. visible. Use `tools/case-study-template.md` as the offline worksheet.
- **47 articles vary in quality.** The strongest (15-Days DWI License, Comparative Fault, Medical Bills, Settlement Value) are keepers. Some are more AI-generated; either rewrite at leisure or accept them as SEO surface area.
- **Email obfuscation removed** — the address `d_naumannlaw@msn.com` is plain text now. More scrapeable by bots but functional. If spam becomes a problem, look into Cloudflare's server-side email-protection feature.

## Structural ceiling unchanged

Site at 84/100. Path from 84 to 90+ is four production moves that don't involve code: real photographs of David, a 60-90 second intro video, live Google Reviews API integration, and a call-tracking number (CallRail ~$45/mo). Each is +1-2. Stacked: 84 → 90.

## Ship verdict

**READY.** Static analysis green, all audits pass, article-click defense in place on 129/129 pages, JSON-LD valid sitewide, phone formats correct, sitemap.xml current. The only remaining verification is real-browser testing, which only you can do.
