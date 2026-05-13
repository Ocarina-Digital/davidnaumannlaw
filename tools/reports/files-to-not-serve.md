# Files / directories that must NOT be served in production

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
