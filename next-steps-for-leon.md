# Next Steps for Leon

How to push the David Naumann & Associates site to GitHub. Each block below is meant to be run as-is. Assumes Windows + Git Bash.

---

## Step 1 — Install prerequisites (skip what you already have)

- Install Git for Windows from `https://git-scm.com/download/win` (this also installs Git Bash)
- Create a GitHub account at `https://github.com/signup` if you don't have one
- Once logged in, go to `https://github.com/settings/tokens?type=beta` and create a **Fine-grained personal access token** with **Read and Write access to "Contents"** on your account. Save the token string somewhere safe — you'll paste it as your "password" when pushing. (GitHub no longer accepts your account password for `git push`.)

---

## Step 2 — Open Git Bash in the project folder

Open File Explorer, navigate to `C:\Users\jakel\Downloads\naumann-law\`, right-click inside the folder (on empty space), and pick **"Open Git Bash here"**. A black terminal window opens with a prompt like `jakel@... MINGW64 ~/Downloads/naumann-law $`.

---

## Step 3 — Verify the pre-push state (already cleaned)

The dev-artifact cleanup and `.gitignore` setup were already done — the `.bak` backup file is removed, the Python bytecode cache is removed, and the `.gitignore` is in place. To confirm before pushing, run these in Git Bash:

```
ls .gitignore
ls tools/styles-pre-split.css.bak 2>/dev/null && echo "WARNING: bak file should not exist" || echo "OK: bak file is gone"
ls -d tools/__pycache__ 2>/dev/null && echo "WARNING: pycache should not exist" || echo "OK: pycache is gone"
```

You should see `.gitignore` listed, plus two "OK" confirmations. If anything shows up that shouldn't, the original cleanup commands are listed below as reference — you can re-run them safely.

**Reference (only if Step 3 verification surfaces an issue):**

```
rm -f tools/styles-pre-split.css.bak
rm -rf tools/__pycache__
```

The current `.gitignore` covers `__pycache__/`, `*.bak`, `*.orig`, `*.swp`, `*.tmp`, `.DS_Store`, `Thumbs.db`, `tools/render-report/screenshots/`, `tools/render-report/baseline/`, `.vscode/`, `.idea/`. If for any reason it's missing, the canonical content is:

```
cat > .gitignore <<'EOF'
__pycache__/
*.pyc
*.pyo
*.bak
*.orig
*.swp
*.tmp
.DS_Store
Thumbs.db
tools/render-report/screenshots/
tools/render-report/baseline/
.vscode/
.idea/
EOF
```

---

## Step 4 — Tell Git who you are (first-time setup only)

Replace the name and email with your own:

```
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

If you've used Git before on this machine, this is already done and you can skip it.

---

## Step 5 — Initialize the repository

```
git init
git branch -M main
```

You'll see `Initialized empty Git repository in C:/Users/jakel/Downloads/naumann-law/.git/` — that's correct.

---

## Step 6 — Stage every file

```
git add .
```

Nothing prints — that's correct. Git just queued every file for commit.

---

## Step 7 — Make the first commit

```
git commit -m "Initial commit — David Naumann & Associates site"
```

You'll see a long list of files being added with a "create mode" prefix. That's the commit being written.

---

## Step 8 — Create the GitHub repository in your browser

Open `https://github.com/new` in a browser. Fill in:

- **Repository name:** `naumann-law` (or whatever you prefer)
- **Description:** (optional)
- **Public** or **Private:** your choice — Private is recommended unless you specifically want the source code visible
- **Do NOT check** "Add a README file," "Add .gitignore," or "Choose a license" — your local repo already has its own files; checking these would create conflicts

Click **Create repository**.

---

## Step 9 — Connect your local repo to GitHub

GitHub will show a page titled "Quick setup" with two URL options (HTTPS and SSH). Copy the **HTTPS URL** — it looks like `https://github.com/YOUR_USERNAME/naumann-law.git`.

Back in Git Bash, paste this with your actual URL substituted:

```
git remote add origin https://github.com/YOUR_USERNAME/naumann-law.git
```

---

## Step 10 — Push everything

```
git push -u origin main
```

The first time you push, Git will prompt for credentials:

- **Username:** your GitHub username
- **Password:** paste the **Fine-grained personal access token** you generated in Step 1 (not your GitHub account password — that won't work)

The push will take 10–30 seconds. You'll see progress bars and then:

```
Branch 'main' set up to track remote branch 'main' from 'origin'.
```

That confirms it succeeded.

---

## Step 11 — Verify

Refresh your GitHub repo page in the browser. You should see all 130 HTML files, the `assets/`, `blog/`, `src/`, and `tools/` folders, the `.gitignore`, and your commit message at the top.

That's it. You're shipped to GitHub.

---

## Common things that go wrong and how to fix them

**If `git push` complains about "no upstream branch":** run `git push -u origin main` (the `-u` sets the upstream).

**If you get `Authentication failed`:** the credential prompt accepted your GitHub username but the token was wrong. Generate a new fine-grained token, make sure you give it "Contents: Read and Write" on the specific repo, and paste it carefully (no extra spaces).

**If you accidentally committed `tools/__pycache__/` or `tools/styles-pre-split.css.bak`** before adding `.gitignore`, run:

```
git rm --cached tools/styles-pre-split.css.bak
git rm -r --cached tools/__pycache__
git commit -m "Remove dev artifacts"
git push
```

That removes them from version control without deleting them from your local folder (and the .gitignore prevents them from coming back).

---

## Step 12 — Pre-ship verification (do this before going live)

The site is technically ready to ship — every static check is green, schema valid, mobile chrome present, Bar compliance clean. The one thing static analysis can't verify is real browser behavior. Run these two tests in your own browser before flipping DNS.

### A. Local file:// click test

1. Open `file:///C:/Users/jakel/Downloads/naumann-law/blog.html` in Chrome
2. Hard-refresh with **Ctrl+Shift+R** (bypasses any cached old version — important)
3. Click any five random article cards from the grid
4. Each one should: show a brief blue loader flash, then the article opens within ~1.2 seconds, then the loader does not reappear
5. If any article fails to render or shows a stuck blue loader, **stop and flag it** — there's a real bug to fix before launch

### B. Phone call test

Call **(314) 831-9350** from your cell phone. Confirm:
- The line rings through to David (not voicemail-only)
- The fax line at 314-831-5809 is still active

The entire site funnels every visitor to that one number. If the line is dead or wrong, the conversion path is broken regardless of how good the rest is.

---

## Step 13 — At deploy time (Netlify, Vercel, Cloudflare Pages, etc.)

Once DNS is pointing at the host:

1. **Force HTTPS redirect** from any HTTP request
2. **Apply the security headers** from `tools/reports/security-server-recommendations.md`. The file has copy-paste config blocks for Apache, nginx, Netlify (`_headers` file), Vercel (`vercel.json`), and Cloudflare Pages. Set HSTS, X-Content-Type-Options, X-Frame-Options, Permissions-Policy, and the production CSP.
3. **Block dev paths** from being served per `tools/reports/files-to-not-serve.md`: deny `/tools/`, `/src/`, `*.bak`, `*.py`, `*.orig`. These files are in the GitHub repo for maintenance but should never be publicly accessible.
4. **Verify HTTPS certificate is valid** at the live domain.
5. **Configure 404 routing** to serve `/404.html` on missing-URL responses (most modern hosts do this automatically).

---

## Step 14 — Within 24 hours of going live

1. **Submit the sitemap to Google Search Console:** verify domain ownership (DNS TXT record), then submit `https://www.davidnaumannlaw.com/sitemap.xml`.
2. **Submit to Bing Webmaster Tools** the same way.
3. **Claim the Google Business Profile** for the Florissant office address (580 N. U.S. Highway 67, Ste. 4, Florissant, MO 63031). This is the single biggest local-SEO move that hasn't been made.
4. **Validate three pages in Google's Rich Results test** at `https://search.google.com/test/rich-results`:
   - the homepage
   - one blog article
   - one city page
   
   Each should pass FAQPage / BlogPosting / LegalService schema validation. If anything fails, the JSON-LD in that file has a problem.

---

## Step 15 — Post-launch upgrades that move the site past "good"

None of these block shipping, but they're the gap between where the site is now (top-quartile small-firm) and top-decile:

1. **Real photography of David** (one shoot, ~$500–$800 from a local photographer). Headshot, at-desk, outside the office, outside the Clayton courthouse. Single biggest UX move you can make after launch.
2. **A 60–90 second intro video** — phone camera, lapel mic, single take in the office. "Hi, I'm David Naumann. I've been practicing in Florissant for 49 years. Call (314) 831-9350. First call is free." Upload to YouTube unlisted, embed on the homepage hero.
3. **Live Google Reviews integration** replacing the hardcoded excerpts on results.html — Featurable.com offers a free widget; the paid tier (~$10/mo) styles cleaner.
4. **Call-tracking number** via CallRail (~$45/mo). Forwards to (314) 831-9350. Tells you which page drove each call so you can see which content is actually converting.
5. **Analytics — currently NONE installed.** Without this, you're flying blind on what the site is doing. Plausible or Fathom (~$9/mo, privacy-respecting) or Google Analytics 4 (free) both work. Pick one before traffic starts arriving.
6. **Outreach packet submissions** — open `tools/outreach-packet.md` and submit the prepared listings: Florissant Chamber, Missouri Bar directory, Avvo, SuperLawyers nomination, Missouri Bar Journal pitch.

---

## Reference docs in the repo

- `tools/reports/SHIP-READINESS.md` — full ship-readiness snapshot
- `tools/reports/security-server-recommendations.md` — copy-paste security header configs for every major host
- `tools/reports/files-to-not-serve.md` — deny-list for production
- `tools/reports/PRE-LAUNCH-CLEANUP-AUDIT.md` — Phase 1 cleanup audit findings
- `tools/reports/bar-compliance-audit.md` — Missouri RPC 4-7 compliance check
- `tools/reports/tech-seo-audit.md` — Technical SEO audit
- `tools/reports/deep-seo-aeo-audit.md` — E-E-A-T and AEO audit
- `tools/reports/security-audit.md` — Security audit findings
- `tools/outreach-packet.md` — Ready-to-submit Chamber/Bar/Avvo/SuperLawyers materials
- `tools/check.py` — Run anytime to verify the site is in a known-good state
