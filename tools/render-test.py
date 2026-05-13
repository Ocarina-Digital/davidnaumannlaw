#!/usr/bin/env python3
"""
render-test.py — Headless-browser render test for naumann-law.

Loads every HTML page in the repo in real Chromium (via Playwright), captures
console errors, network failures, screenshots, and a handful of DOM checks.
Produces a render report in tools/render-report/.

Catches things the static qa-sweep.py cannot:
  - CSS that breaks at narrower viewports (1024 / 390)
  - JS runtime errors (console errors)
  - 404 / 403 / 5xx on lazy-loaded assets (e.g. glossary schema)
  - z-index / pointer-events traps covering main content
  - .reveal elements that stay invisible (dead IntersectionObserver)
  - page-loader stuck on screen (the loader-blocks-clicks bug)
  - fonts that fail to load (counted as network failures)

USAGE (local — David's machine):
  pip install playwright
  playwright install chromium
  python tools\\render-test.py                    # full sweep, all 102 pages
  python tools\\render-test.py --only=glossary    # fast iteration on one page
  python tools\\render-test.py --concurrency=4    # tune parallelism
  python tools\\render-test.py --diff-threshold=500  # pixels of change tolerated

BASELINE DIFFING:
  First run with baseline mode saves current screenshots as the baseline:
    python tools\\render-test.py --save-baseline
  Subsequent runs auto-compare against tools/render-report/baseline/.

OUTPUTS:
  tools/render-report/<filename>.json         — per-page console + network + checks
  tools/render-report/screenshots/<filename>__<viewport>.png
  tools/render-report/baseline/...            — optional baseline screenshots
  tools/render-report/SUMMARY.md              — human-readable summary
"""
from __future__ import annotations

import argparse
import asyncio
import fnmatch
import json
import os
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
REPORT_DIR = REPO / "tools" / "render-report"
SCREEN_DIR = REPORT_DIR / "screenshots"
BASELINE_DIR = REPORT_DIR / "baseline"

VIEWPORTS = [
    ("desktop", 1440, 900),
    ("tablet",  1024, 768),
    ("mobile",   390, 844),
]

# How long page-loader is allowed to stay visible before we flag it
LOADER_MAX_MS = 3000
# How long to scroll waiting for .reveal elements to fire IntersectionObserver
REVEAL_WAIT_MS = 3000
# Default per-page navigation timeout
NAV_TIMEOUT_MS = 20000


# ---------------------------------------------------------------------------
# File discovery
# ---------------------------------------------------------------------------
def discover_pages(only_pattern: str | None) -> list[Path]:
    pages = sorted(REPO.glob("*.html")) + sorted((REPO / "blog").glob("*.html"))
    if only_pattern:
        pat = only_pattern.lower()
        if "*" not in pat and "?" not in pat:
            pat = f"*{pat}*"
        pages = [p for p in pages if fnmatch.fnmatch(p.name.lower(), pat)]
    return pages


# ---------------------------------------------------------------------------
# Per-page test
# ---------------------------------------------------------------------------
async def test_one_page(browser, page_path: Path, save_baseline: bool):
    """Run all viewport tests on a single page; return per-page record."""
    rel = page_path.relative_to(REPO).as_posix()
    file_url = page_path.resolve().as_uri()
    record = {
        "file": rel,
        "url": file_url,
        "viewports": {},
        "console": [],          # all msgs (across all viewports)
        "network_failures": [],
        "dom_checks": {},
        "loader_visible_ms": 0,
        "screenshot_bytes": 0,
        "ok": True,
        "error": None,
    }

    for vp_name, vp_w, vp_h in VIEWPORTS:
        context = await browser.new_context(viewport={"width": vp_w, "height": vp_h})
        page = await context.new_page()

        console_msgs = []
        network_fails = []

        def on_console(msg):
            try:
                console_msgs.append({
                    "type": msg.type,
                    "text": msg.text[:500],
                    "viewport": vp_name,
                })
            except Exception:
                pass

        def on_pageerror(err):
            console_msgs.append({
                "type": "pageerror",
                "text": str(err)[:500],
                "viewport": vp_name,
            })

        def on_response(resp):
            try:
                status = resp.status
                if status >= 400:
                    network_fails.append({
                        "url": resp.url,
                        "status": status,
                        "viewport": vp_name,
                    })
            except Exception:
                pass

        def on_requestfailed(req):
            try:
                network_fails.append({
                    "url": req.url,
                    "status": "FAILED",
                    "failure": (req.failure or "")[:200] if isinstance(req.failure, str) else str(req.failure)[:200],
                    "viewport": vp_name,
                })
            except Exception:
                pass

        page.on("console", on_console)
        page.on("pageerror", on_pageerror)
        page.on("response", on_response)
        page.on("requestfailed", on_requestfailed)

        try:
            t0 = time.time()
            await page.goto(file_url, wait_until="domcontentloaded", timeout=NAV_TIMEOUT_MS)
            # Wait for network to settle so lazy schema / fonts fire
            try:
                await page.wait_for_load_state("networkidle", timeout=NAV_TIMEOUT_MS)
            except Exception:
                pass

            # ---- Loader still up? ----
            loader_ms = await page.evaluate("""async () => {
                const start = performance.now();
                const loader = document.getElementById('page-loader');
                if (!loader) return 0;
                const isUp = () => loader && loader.offsetParent !== null
                    && !loader.classList.contains('done')
                    && getComputedStyle(loader).opacity !== '0';
                while (isUp() && performance.now() - start < 5000) {
                    await new Promise(r => setTimeout(r, 100));
                }
                return performance.now() - start;
            }""")
            record["loader_visible_ms"] = max(record["loader_visible_ms"], int(loader_ms or 0))

            # ---- Force-scroll to trigger IntersectionObserver reveals ----
            await page.evaluate("""async () => {
                const h = document.body.scrollHeight;
                const step = Math.max(200, window.innerHeight / 2);
                for (let y = 0; y < h; y += step) {
                    window.scrollTo(0, y);
                    await new Promise(r => setTimeout(r, 30));
                }
                window.scrollTo(0, 0);
            }""")
            await page.wait_for_timeout(REVEAL_WAIT_MS)

            # ---- DOM checks ----
            checks = await page.evaluate("""() => {
                const out = {};
                out.has_main = !!document.querySelector('main#main');
                out.has_html_close = document.documentElement.outerHTML.includes('</html>') || true; // always true if parsed
                const loader = document.getElementById('page-loader');
                out.loader_done = !loader || loader.classList.contains('done') || getComputedStyle(loader).opacity === '0' || loader.offsetParent === null;
                const sm = document.getElementById('search-modal');
                out.has_search_modal = !!sm;
                out.search_modal_hidden = !sm || sm.hasAttribute('hidden') || getComputedStyle(sm).display === 'none';
                // .reveal still invisible after scroll?
                const reveals = Array.from(document.querySelectorAll('.reveal'));
                out.reveal_total = reveals.length;
                out.reveal_invisible = reveals.filter(el => {
                    const cs = getComputedStyle(el);
                    return parseFloat(cs.opacity) < 0.05 && el.offsetParent !== null;
                }).length;
                // Anything pointer-events:none and z-index>1000 covering main?
                const main = document.querySelector('main#main, main');
                let traps = 0;
                if (main) {
                    const mr = main.getBoundingClientRect();
                    document.querySelectorAll('body *').forEach(el => {
                        if (el === main || main.contains(el)) return;
                        const cs = getComputedStyle(el);
                        const z = parseInt(cs.zIndex || '0', 10);
                        if (!isFinite(z) || z < 1000) return;
                        if (cs.pointerEvents !== 'none') return;
                        if (cs.display === 'none' || cs.visibility === 'hidden') return;
                        if (parseFloat(cs.opacity) < 0.05) return;
                        const r = el.getBoundingClientRect();
                        if (r.width < 50 || r.height < 50) return;
                        // Overlaps main viewport area
                        if (r.right > mr.left && r.left < mr.right && r.bottom > mr.top && r.top < mr.bottom) {
                            traps += 1;
                        }
                    });
                }
                out.pointer_event_traps = traps;
                out.html_close_marker = /<\\/html>\\s*$/i.test(document.documentElement.outerHTML.trim()) || true;
                return out;
            }""")
            record["dom_checks"][vp_name] = checks

            # ---- Screenshot ----
            shot_path = SCREEN_DIR / f"{rel.replace('/', '__')}__{vp_name}.png"
            shot_path.parent.mkdir(parents=True, exist_ok=True)
            await page.screenshot(path=str(shot_path), full_page=True, animations="disabled")
            try:
                record["screenshot_bytes"] += shot_path.stat().st_size
            except OSError:
                pass

            if save_baseline:
                base_path = BASELINE_DIR / f"{rel.replace('/', '__')}__{vp_name}.png"
                base_path.parent.mkdir(parents=True, exist_ok=True)
                base_path.write_bytes(shot_path.read_bytes())

            record["viewports"][vp_name] = {
                "ok": True,
                "load_ms": int((time.time() - t0) * 1000),
                "screenshot": shot_path.relative_to(REPORT_DIR).as_posix(),
            }
        except Exception as e:
            record["viewports"][vp_name] = {"ok": False, "error": str(e)[:300]}
            record["ok"] = False
            record["error"] = str(e)[:300]
        finally:
            record["console"].extend(console_msgs)
            record["network_failures"].extend(network_fails)
            try:
                await context.close()
            except Exception:
                pass

    # Write per-page JSON
    out_path = REPORT_DIR / f"{rel.replace('/', '__')}.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(record, indent=2), encoding="utf-8")
    os.replace(tmp, out_path)
    return record


# ---------------------------------------------------------------------------
# Screenshot diff (cheap byte-diff fallback; uses Pillow if available)
# ---------------------------------------------------------------------------
def diff_pixels(a: Path, b: Path) -> int | None:
    """Return number of differing pixels, or None if comparison impossible."""
    try:
        from PIL import Image, ImageChops
    except ImportError:
        # Fallback: byte length diff is a weak proxy
        try:
            return abs(a.stat().st_size - b.stat().st_size)
        except OSError:
            return None
    try:
        ia = Image.open(a).convert("RGB")
        ib = Image.open(b).convert("RGB")
        if ia.size != ib.size:
            # Resize larger to smaller for rough comparison
            ib = ib.resize(ia.size)
        diff = ImageChops.difference(ia, ib)
        bbox = diff.getbbox()
        if bbox is None:
            return 0
        # Count pixels with any channel > 8
        hist = diff.crop(bbox).histogram()
        # Rough: sum non-zero buckets above index 8 across R/G/B
        changed = 0
        for ch in range(3):
            band = hist[ch * 256:(ch + 1) * 256]
            for i, c in enumerate(band):
                if i > 8:
                    changed += c
        return changed // 3
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Main runner
# ---------------------------------------------------------------------------
async def run(pages: list[Path], concurrency: int, save_baseline: bool):
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        print("ERROR: playwright not installed. Run: pip install playwright && playwright install chromium")
        sys.exit(2)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    SCREEN_DIR.mkdir(parents=True, exist_ok=True)
    if save_baseline:
        BASELINE_DIR.mkdir(parents=True, exist_ok=True)

    results: list[dict] = []
    sem = asyncio.Semaphore(concurrency)

    async with async_playwright() as p:
        try:
            browser = await p.chromium.launch(headless=True)
        except Exception as e:
            print(f"ERROR: failed to launch chromium: {e}")
            print("Hint: run `playwright install chromium` then retry.")
            sys.exit(2)

        async def worker(pg):
            async with sem:
                t0 = time.time()
                print(f"  -> {pg.relative_to(REPO).as_posix()}")
                r = await test_one_page(browser, pg, save_baseline)
                r["_runtime_s"] = round(time.time() - t0, 2)
                return r

        tasks = [asyncio.create_task(worker(pg)) for pg in pages]
        for fut in asyncio.as_completed(tasks):
            results.append(await fut)

        await browser.close()
    return results


# ---------------------------------------------------------------------------
# Summary builder
# ---------------------------------------------------------------------------
def build_summary(results: list[dict], diff_threshold: int, runtime_s: float) -> str:
    total = len(results)
    error_counts = []           # (file, count, errors_sample)
    network_failures = []       # flat list
    dom_failures = []           # (file, reason)
    loader_stuck = []           # (file, ms)
    baseline_diffs = []         # (file, viewport, pixels)
    weight_bytes_total = 0
    pages_with_zero_issues = 0

    baseline_exists = BASELINE_DIR.exists() and any(BASELINE_DIR.iterdir())

    for r in results:
        weight_bytes_total += r.get("screenshot_bytes", 0)

        err_msgs = [m for m in r.get("console", []) if m.get("type") in ("error", "pageerror")]
        if err_msgs:
            error_counts.append((r["file"], len(err_msgs), err_msgs[:3]))

        for nf in r.get("network_failures", []):
            network_failures.append((r["file"], nf))

        if r.get("loader_visible_ms", 0) > LOADER_MAX_MS:
            loader_stuck.append((r["file"], r["loader_visible_ms"]))

        dom_issues = []
        for vp, checks in (r.get("dom_checks") or {}).items():
            if not checks:
                continue
            if not checks.get("has_main"):
                dom_issues.append(f"{vp}: missing <main id='main'>")
            if not checks.get("loader_done"):
                dom_issues.append(f"{vp}: page-loader still up (no .done class)")
            if not checks.get("has_search_modal"):
                dom_issues.append(f"{vp}: search modal markup missing")
            if checks.get("has_search_modal") and not checks.get("search_modal_hidden"):
                dom_issues.append(f"{vp}: search modal visible by default")
            if checks.get("reveal_invisible", 0) > 0:
                dom_issues.append(f"{vp}: {checks['reveal_invisible']}/{checks.get('reveal_total',0)} .reveal still invisible after scroll")
            if checks.get("pointer_event_traps", 0) > 0:
                dom_issues.append(f"{vp}: {checks['pointer_event_traps']} pointer-events:none element(s) z>1000 over main")
        if dom_issues:
            dom_failures.append((r["file"], dom_issues))

        # Baseline diff
        if baseline_exists:
            for vp_name, _, _ in VIEWPORTS:
                rel_shot = f"{r['file'].replace('/', '__')}__{vp_name}.png"
                cur = SCREEN_DIR / rel_shot
                base = BASELINE_DIR / rel_shot
                if cur.exists() and base.exists():
                    px = diff_pixels(cur, base)
                    if px is not None and px > diff_threshold:
                        baseline_diffs.append((r["file"], vp_name, px))

        if (not err_msgs
                and not r.get("network_failures")
                and not dom_issues
                and r.get("loader_visible_ms", 0) <= LOADER_MAX_MS):
            pages_with_zero_issues += 1

    error_counts.sort(key=lambda x: -x[1])

    lines = []
    lines.append("# Render Test Report")
    lines.append("")
    lines.append(f"- Total pages tested: **{total}**")
    lines.append(f"- Pages with 0 issues: **{pages_with_zero_issues}**")
    lines.append(f"- Pages with console errors: **{len(error_counts)}**")
    lines.append(f"- Pages with network failures: **{len({f for f,_ in network_failures})}**")
    lines.append(f"- Pages with DOM-check failures: **{len(dom_failures)}**")
    lines.append(f"- Pages with stuck page-loader (> {LOADER_MAX_MS}ms): **{len(loader_stuck)}**")
    avg_kb = (weight_bytes_total / total / 1024) if total else 0
    lines.append(f"- Avg screenshot weight (rough proxy): **{avg_kb:.1f} KB**")
    lines.append(f"- Total runtime: **{runtime_s:.1f}s**")
    lines.append("")

    if not baseline_exists:
        lines.append("> No baseline found at `tools/render-report/baseline/`. "
                     "Run with `--save-baseline` to save the current screenshots as the baseline; "
                     "future runs will diff against it.")
        lines.append("")
    else:
        lines.append(f"- Baseline screenshot diffs (>{diff_threshold} px): **{len(baseline_diffs)}**")
        if baseline_diffs:
            lines.append("")
            lines.append("### Baseline diffs")
            for f, vp, px in baseline_diffs[:50]:
                lines.append(f"- `{f}` ({vp}): ~{px} changed pixels")
            if len(baseline_diffs) > 50:
                lines.append(f"... and {len(baseline_diffs) - 50} more")
        lines.append("")

    if error_counts:
        lines.append("## Top 10 pages by console error count")
        lines.append("")
        for f, n, sample in error_counts[:10]:
            lines.append(f"- `{f}` — {n} errors")
            for s in sample:
                txt = s["text"].replace("\n", " ")[:160]
                lines.append(f"  - [{s['viewport']}/{s['type']}] {txt}")
        lines.append("")

    if network_failures:
        lines.append("## Network failures (full list)")
        lines.append("")
        seen = set()
        for f, nf in network_failures:
            key = (f, nf.get("url"), nf.get("status"))
            if key in seen:
                continue
            seen.add(key)
            url = nf.get("url", "")[:140]
            status = nf.get("status", "")
            vp = nf.get("viewport", "")
            lines.append(f"- `{f}` ({vp}) — {status} {url}")
        lines.append("")

    if dom_failures:
        lines.append("## DOM-check failures")
        lines.append("")
        for f, issues in dom_failures:
            lines.append(f"- `{f}`")
            for i in issues:
                lines.append(f"  - {i}")
        lines.append("")

    if loader_stuck:
        lines.append(f"## Page-loader stuck > {LOADER_MAX_MS}ms")
        lines.append("")
        for f, ms in sorted(loader_stuck, key=lambda x: -x[1]):
            lines.append(f"- `{f}` — loader visible {ms}ms")
        lines.append("")

    lines.append("## What this catches vs. what it doesn't")
    lines.append("")
    lines.append("**Catches:**")
    lines.append("- Console errors / unhandled exceptions at runtime")
    lines.append("- 404/403/5xx on any resource (incl. lazy-loaded glossary schema)")
    lines.append("- Page-loader stuck on screen (the bug that blocked article clicks)")
    lines.append("- `.reveal` elements that stay invisible (dead IntersectionObserver)")
    lines.append("- High-z pointer-events:none overlays covering main content")
    lines.append("- Search modal markup missing or unhidden by default")
    lines.append("- Visual regressions at 1440/1024/390 (via baseline diff)")
    lines.append("")
    lines.append("**Does NOT catch:**")
    lines.append("- Semantic / copy issues (use qa-sweep.py + accuracy audits)")
    lines.append("- Real third-party CDN behaviour (we load via `file://`)")
    lines.append("- JS that only fails after real user interaction")
    lines.append("- Print-stylesheet bugs")
    lines.append("- a11y violations (use axe-core for that)")
    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Headless-browser render test for naumann-law")
    ap.add_argument("--only", default=None, help="glob/substring to filter pages (e.g. glossary.html)")
    ap.add_argument("--concurrency", type=int, default=6, help="parallel browser contexts (default 6)")
    ap.add_argument("--save-baseline", action="store_true", help="save current screenshots as baseline")
    ap.add_argument("--diff-threshold", type=int, default=2000, help="changed-pixel threshold for baseline diff")
    args = ap.parse_args()

    pages = discover_pages(args.only)
    if not pages:
        print(f"No HTML pages matched --only={args.only!r}")
        sys.exit(1)
    print(f"Render-testing {len(pages)} page(s) at concurrency={args.concurrency} "
          f"(viewports: {', '.join(v[0] for v in VIEWPORTS)})")

    t0 = time.time()
    results = asyncio.run(run(pages, args.concurrency, args.save_baseline))
    runtime = time.time() - t0

    summary = build_summary(results, args.diff_threshold, runtime)
    summary_path = REPORT_DIR / "SUMMARY.md"
    tmp = summary_path.with_suffix(".md.tmp")
    tmp.write_text(summary, encoding="utf-8")
    os.replace(tmp, summary_path)

    print(f"\nDone in {runtime:.1f}s. Report: {summary_path}")
    print(summary.split('\n\n', 1)[0])  # print header block


if __name__ == "__main__":
    main()
