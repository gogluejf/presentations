---
name: publish-site
description: "Publishes the Squid-OS on the Road static site to GitHub Pages: verifies talk PDFs exist (generating missing ones via the deck-builder exporter), renders the site, commits, syncs the build into the standalone publish repo, pushes, and verifies the Pages deploy."
allowed-tools: bash read_file edit_file
---

## Overview
One-shot publish workflow for the presentations site: checks every talk has its deck PDF (exports missing ones), runs the renderer, commits source changes, copies site/out into the ~/src/squid-os-on-the-road publish repo, pushes to gogluejf/squid-os-on-the-road over SSH, then polls the Actions deploy and the live URLs until green. Encodes the hard-won constraints: one push per ~10 min (GitHub Pages throttle), SSH for git (token only for API), and real link-resolution verification.

## Variables
- `<skill-folder>` — directory containing this SKILL.md
- `<working-dir>` — the presentations project root (contains site/, talks/, events/)

## Instructions
## Layout (fixed facts)

- Source repo: `<working-dir>` (git, branch master). Holds site/render.py, talks/, events/, profile/.
- Build output: `<working-dir>/site/out/` — disposable, gitignored in the source repo. Regenerate with `python3 site/render.py`.
- Publish repo: `~/src/squid-os-on-the-road` — standalone git repo containing ONLY the rendered site (home page at root). Remote: `git@github.com:gogluejf/squid-os-on-the-road.git`, branch main.
- Live URL: https://gogluejf.github.io/squid-os-on-the-road/
- Deploy: GitHub Actions workflow (.github/workflows/deploy-pages.yml in the publish repo) runs on every push to main. No manual deploy step exists.

## Step 1 — Verify talk PDFs

For every talk dir `talks/*/deck/`, check that `<name>.pdf` exists (where <name> is the talk dir name). The site's event pages link these PDFs; a missing one = broken Download button.

If any are missing, generate them with the deck-builder exporter:

    python3 <working-dir>/.squid-os/skills/deck-builder/scripts/export-pdf.py --talk talks/<name>

Requires chromium + ImageMagick convert. Report which PDFs were generated vs already present. Do NOT push if a PDF fails to generate — surface the error and stop.

## Step 2 — Render

    cd <working-dir> && python3 site/render.py

The renderer copies each talk's full deck (html/css/images) AND its PDF into site/out/talks/<id>/deck/. Verify the run printed 'wrote' lines with no errors.

## Step 3 — Commit source (only if user asked to commit)

    cd <working-dir> && git status --short
    git add -A && git commit -m "<concise message>"

Never commit without explicit user instruction in the current message. If nothing is dirty, skip.

## Step 4 — Sync + push the publish repo

    cd ~/src/squid-os-on-the-road
    cp -r <working-dir>/site/out/. .
    git add -A
    git -c user.name="gogluejf" -c user.email="gogluejf@users.noreply.github.com" commit -m "sync site: <what changed>"
    git push git@github.com:gogluejf/squid-os-on-the-road.git main

Notes:
- Plain `cp -r` overwrites in place. Do NOT rm the tracked files first (deletes show up as churn and risk losing state if the command is interrupted).
- Push over SSH only. NEVER use https:// URLs for git commands — they trigger interactive credential prompts that hang the session. The pass-vault github token is ONLY for API calls (curl -H "Authorization: token $TOKEN").

## Step 5 — Verify the deploy (no long sleeps)

GitHub Pages THROTTLES deploys per repo (~10 min window). A push inside the window fails at the deploy-pages step even though files uploaded fine. This is the #1 cause of 'site not updated'.

Check status with quick, non-blocking calls (never sleep > 15s in one command):

    curl -s "https://api.github.com/repos/gogluejf/squid-os-on-the-road/actions/runs?per_page=2" | python3 -c "import json,sys; [print(r['head_sha'][:7],'|',r['status'],'|',r.get('conclusion')) for r in json.load(sys.stdin)['workflow_runs']]"

- If latest run = success → verify live content: curl the page and grep for a string that changed in this publish.
- If latest run = failure AND its head_sha matches the pushed commit → throttle. Options: (a) wait until ~10 min after the previous successful run, then rerun via API: TOKEN from pass-vault (github/token), POST /repos/gogluejf/squid-os-on-the-road/actions/runs/<run_id>/rerun ; or (b) tell the user to click Re-run in the Actions tab.
- Report honestly which state you're in. Do not claim 'live' until a grep against the live URL confirms the new content.

## Rules
- One push per ~10 minutes. If the user needs two publishes close together, do the first, confirm its deploy succeeded, then do the second.
- Git over SSH only; token (pass-vault github/token) for API calls only, scoped to a single command (TOKEN="$(...)" curl ...).
- Verify by RESOLVING links against real files on disk (page dir + relative href → exists?), never by grepping the href string alone.
- Never rm tracked files in ~/src/squid-os-on-the-road; cp -r overwrites are enough.
- No blocking sleeps longer than 15 seconds in a single command — check status with instant calls instead.
- Commit only on explicit user instruction; push only when the user says publish/push/upload.

## Output Format
```
## 📦 Publish Report

**PDFs:** <all present | generated: list>
**Render:** ok | <error>
**Source commit:** <sha + message, or 'skipped (nothing dirty / not requested)'>
**Publish push:** <sha pushed to main>
**Deploy:** success | failure (throttle — rerun needed after <time>) | queued
**Live check:** <grep result proving new content is served, with URL>
```

## Examples
**User:** "commit and push" after editing a talk page.
**Skill:** PDFs all present → render → commit source (explicit ask) → cp site/out into ~/src/squid-os-on-the-road → commit + push over SSH → poll Actions (instant calls) → deploy success → grep live URL for the changed string → report.

**User:** "the site isn't updated".
**Skill:** checks actions/runs — latest run failed at deploy-pages with head_sha = last push, previous success was 4 min ago → throttle. Waits past the window (tells user), reruns via API token, verifies live content, reports.
