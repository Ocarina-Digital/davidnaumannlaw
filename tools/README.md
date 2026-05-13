# tools/

Maintenance scripts for naumann-law. All scripts are read-only against the
repo unless explicitly stated.

## qa-sweep.py — static analysis

Pure Python static analysis. Catches:
- Brace / tag imbalance in HTML
- Undefined CSS classes (referenced but never defined)
- Broken internal href / src links
- Banned phrasing (e.g. "two-state practice")
- JSON-LD validity

Run:
```
python tools\qa-sweep.py
```

Fast (~seconds). Pure Python, no deps. Run on every commit.

## render-test.py — headless-browser render test (Playwright)

The complement to `qa-sweep.py`. Where qa-sweep is static, render-test loads
every page in **real headless Chromium** and reports what only a real browser
can see.

### What it catches that static analysis cannot

- **JS runtime errors** — anything that lands in the browser console
- **Network failures** — 404 / 403 / 5xx on any resource the page actually
  fetches, including lazy-loaded assets like the glossary JSON-LD
- **Page-loader stuck** — the loader-blocks-clicks bug, by detecting that
  `#page-loader` never receives the `.done` class within 3 seconds
- **Dead IntersectionObserver** — `.reveal` elements that stay at
  `opacity: 0` after we force-scroll the page
- **z-index traps** — high-z `pointer-events: none` overlays that cover
  `<main>` (the click-trap pattern we hit before)
- **Search modal regressions** — markup missing, or visible-by-default
- **Visual regressions** — full-page PNGs at 3 viewports, diffed against a
  saved baseline

### Prerequisites

```
pip install playwright Pillow
playwright install chromium
```

`Pillow` is optional but enables real pixel-diffing for baseline mode; without
it the script falls back to byte-size diffs which are a much weaker signal.

### Running on Windows

```
python tools\render-test.py                       # full sweep, all 102 pages
python tools\render-test.py --only=glossary       # one page (fast iteration)
python tools\render-test.py --concurrency=4       # fewer parallel tabs
python tools\render-test.py --save-baseline       # save baseline screenshots
python tools\render-test.py --diff-threshold=5000 # change pixels tolerance
```

Full sweep should finish in roughly 6–10 minutes on a typical laptop at
`--concurrency=6`. The glossary page is the slowest (~860 KB of HTML); if you
need speed, exclude it or test it standalone.

### Output

```
tools/render-report/
  SUMMARY.md                          <- read this first
  <filename>.json                     <- per-page raw record
  screenshots/<filename>__desktop.png
  screenshots/<filename>__tablet.png
  screenshots/<filename>__mobile.png
  baseline/...                        <- only if you ran --save-baseline
```

### How to read SUMMARY.md

The summary lists, in order:

1. **Headline counts** — total pages, pages with 0 issues, pages with console
   errors, pages with network failures, pages with DOM-check failures.
2. **Top 10 by console error count** — sample of the first three errors per
   page so you can see the pattern without opening JSON.
3. **Network failures (full)** — every 4xx/5xx/failed-load URL keyed by page.
4. **DOM check failures** — page-by-page list (missing `<main>`, loader still
   up, reveal stuck, etc.).
5. **Page-loader stuck > 3s** — sorted by duration. This is the canary for
   the click-blocking bug.
6. **Baseline diffs** — only present if `baseline/` exists.

### Baseline diffing — workflow

First run after a known-good state:
```
python tools\render-test.py --save-baseline
```

After your next round of changes:
```
python tools\render-test.py
```
SUMMARY.md will now show a "Baseline diffs" section listing every page +
viewport whose screenshot changed by more than `--diff-threshold` pixels
(default 2000). Inspect the PNGs side-by-side under `screenshots/` vs.
`baseline/` to confirm whether the change is intentional.

To accept the new state as the next baseline, just re-run with
`--save-baseline`.

### Common failure modes

| Symptom | Cause | Fix |
| --- | --- | --- |
| `Executable doesn't exist at ...chrome-headless-shell` | Chromium not downloaded | `playwright install chromium` |
| `Download failed: 403 Connection blocked by network allowlist` | Sandboxed / corporate network blocking Playwright CDN | Run on a machine with open egress (David's laptop) |
| Hangs forever on glossary.html | 860 KB page + 1881 terms takes 20–30s to settle | `--concurrency=1 --only=glossary` and be patient |
| All pages flag "search modal hidden=false" | A recent commit removed the `hidden` attr | Restore the `hidden` attribute on `#search-modal` |
| Half the pages flag "loader still up" | The `.done` class isn't being added — main.js broken | Check `assets/js/main.js` for a JS error blocking initialization |

### What this script does NOT catch

- Semantic / copy issues (use `qa-sweep.py` + accuracy audits)
- Real third-party CDN behaviour — pages load over `file://`, not via a
  server. CORS / cookie / referer behaviour differs.
- Bugs that only fire after real user interaction (form submit, keyboard
  shortcuts beyond the search modal)
- Print-stylesheet issues — we don't emulate `@media print`
- Accessibility violations — pair with axe-core for a11y coverage

### Sandbox limitation (documented)

`render-test.py` was developed in a Cowork sandbox where Chromium could not
be downloaded (the sandbox network allowlist blocks
`cdn.playwright.dev`). The script's `pip install playwright` step works
fine, but `playwright install chromium` returns HTTP 403. The script is
designed to run on David's Windows machine where downloading Chromium is
not blocked. Running with no Chromium produces a clean error message:

```
ERROR: failed to launch chromium: BrowserType.launch: Executable doesn't exist...
Hint: run `playwright install chromium` then retry.
```

## Other scripts

- `regenerate-sitemap.py` — auto-builds `sitemap.xml` from the repo
- `render-glossary.py` — generates the static glossary HTML from JSON
- `verify-glossary.py` — validates glossary entries (citations, structure)
- `rsmo-deep-audit.py` — RSMo statute-citation audit
- `qa-fix.py` — auto-fix for some of the issues qa-sweep finds

## Fragility-reducer tools (the ship-it trio)

- `build-css.py` — atomic concatenator: reads `src/css/*.css`, writes
  `assets/css/styles.css` via `mkstemp + os.replace`. Validates brace balance
  and refuses to write a corrupt file.
- `safe_write.py` (importable) / `safe-write.py` (CLI) — atomic writer with
  kind-specific pre/post validation. Replaces direct `Edit` calls on
  large/fragile files.
- `check.py` — unified validator. 8 checks, one exit code, suitable for
  pre-commit. Supersedes (but does not delete) `qa-sweep.py`.
- `styles-pre-split.css.bak` — backup of the pre-modularization monolith.
  Don't delete; it's the recovery target if `build-css.py` ever produces
  a broken file.

## Codebase Conventions

These conventions exist because the codebase has been hit repeatedly by the
same fragility patterns: tail-truncated CSS writes, classes referenced before
they were defined, no validation gate between "write file" and "file on disk".
Follow these rules and the failure modes go away.

### Editing CSS

- **Edit CSS by editing files in `src/css/` and running `python3 tools/build-css.py`.**
  Do NOT edit `assets/css/styles.css` directly — it will be overwritten on the
  next build. The header at the top of `styles.css` is a tripwire reminding
  you of this.
- The `src/css/` modules sort naturally by their numeric prefix:
  `00-vars.css` → `10-base.css` → `20-layout.css` → `30-nav.css` →
  `40-components.css` → ... → `90-utilities.css`. The build script preserves
  this order, so cascade is deterministic.
- Adding a new CSS class? **Define it in the appropriate `src/css/*.css`
  module BEFORE adding markup that uses it.** Then run `check.py` to confirm
  no `undefined-class` warnings.

### Before any commit/share

```
python3 tools/build-css.py    # if you changed any src/css/*.css
python3 tools/check.py        # MUST be all green
```

If `check.py` shows anything red, fix it before publishing. The 8 checks are
the contract: HTML closing tags, CSS brace balance, JSON-LD validity, defined
CSS classes, local href resolution, required chrome elements (nav/footer/
loader/search), and presence of `llms.txt` / `sitemap.xml` / `robots.txt`.

### Writing files programmatically

- **When writing files programmatically, use `tools/safe-write.py` (or its
  `safe_write()` function). Never use the Edit tool on CSS files larger than
  50KB — the linter has been observed truncating tails on files this size.**
- From Python: `from safe_write import safe_write; safe_write(path, content, kind="css")`
- From shell: `python tools/safe-write.py <path> --kind css < newcontent.txt`
- `safe_write` validates BEFORE writing, writes atomically
  (`mkstemp + os.replace`), then re-reads from disk and validates AGAIN.
  If any step fails it raises and leaves no partial file.
- Supported `kind=` values: `css`, `html`, `js`, `text` (auto-detected from
  extension if omitted).

### Recovery

If `assets/css/styles.css` ever ends up corrupted:
1. `cp tools/styles-pre-split.css.bak assets/css/styles.css` for an immediate
   rollback to a known-good state (this restores the pre-modularization
   monolith — your modular edits in `src/css/*.css` are still there).
2. Then `python3 tools/build-css.py` to regenerate from the modules once you
   know what was wrong.
