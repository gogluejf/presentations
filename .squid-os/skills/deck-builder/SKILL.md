---
name: deck-builder
description: Compiles talk.json into the Reveal.js deck (the disposable render). Use before showing any slide, after any talk change, and for pre-flight checks before a talk. Builds full deck or single slides, validates markers/assets/notes, and verifies the render visually.
allowed-tools: bash read_file
---

## Overview
The deck builder is the compiler of the presentation kit: talk.json in, disposable deck out. The deck is NEVER hand-edited — it is always regenerable, so any fix goes into talk.json or the engine, then rebuild. Three CLI verbs: build (full deck or --slide N for fast iteration), validate (schema + markers + asset refs), preview (build + open). The judgment layer decides when to build what, runs pre-flight checks before a talk (notes on every slide? assets present? prompts set?), triages build failures (fix the source, never work around in CSS), and — critically — verifies the result by screenshotting the rendered slide via @skill:os-vision and actually looking at it. File-correct is not slide-correct; the rendered slide is the only truth.

## Variables
- `<skill-folder>` — directory containing this SKILL.md
- `<working-dir>` — active working directory and project root for the current session (the presentations repo)

## Instructions
### 1. Build


CLI: `python3 <skill-folder>/scripts/build.py --talk talks/<name> <verb>`

- **Iterating on one slide:** `build --slide N` — fast, single-slide output. Use while changing layout/content/markup on a specific slide.
- **Full deck:** `build` — regenerates index.html + css/style.css + copies assets. Use after any change that affects CSS, multiple slides, or before any real look/preview/talk. It never starts a server or opens a browser.
- The deck folder (`talks/<name>/deck/`) is DISPOSABLE OUTPUT. Never hand-edit anything in it. If the render looks wrong, the fix goes in talk.json (content) or the engine (renderers/CSS), then rebuild.
- The server (serve-talk.sh) serves straight from deck/, so a rebuild is live immediately — only the browser tab may lag (hard refresh).

### 2. Verify the render (non-negotiable)

After ANY build that changes what a slide looks like:
1. Screenshot the rendered slide via @skill:os-vision (the deck window in the browser) — or point the user at http://localhost:<port>#/sN if no window is open.
2. LOOK at it. Compare against what was intended (and against the original reference deck when matching one).
3. Only then report done.

**File-correct ≠ slide-correct.** Verifying by grepping the generated HTML/CSS is NOT verification — the rendered pixels are the only truth. CSS cascades, highlight.js, and browser cache all change what actually shows. A stale browser tab is the #1 false alarm: after CSS changes, ask for a hard refresh (Ctrl+Shift+R) before debugging phantom bugs.

### 3. Pre-flight checks (before a talk / before declaring ready)

Run `build.py validate` plus these checks, and report a punch list:

**Assets — three states per asset:**
| File on disk | Prompt set | State |
|--------------|-----------|-------|
| ✅ | ✅ | **OK** — file exists, prompt irrelevant (only used to regenerate) |
| ✅ | ❌ | **OK** — fine; prompt matters only if we ever regenerate |
| ❌ | ✅ | **ISSUE** — prompt exists but no image: run generation (assets skill) |
| ❌ | ❌ | **ISSUE** — nothing at all: needs both a prompt and an image |

Check via the assets skill CLI: `assets.py --talk talks/<name> list --pending` (lists MISSING / NO_PROMPT). An image present without a prompt is NOT an issue.

**Slides:**
- Every slide has speaker notes? (a talk is a speech; no winging)
- Every slide's title is a claim, not a label?
- Demo slides have demos with non-empty prompts (or are explicitly manual beats)?
- Section breaks use bg-B consistently?

**Build health:**
- `validate` passes (schema, markers, asset refs)
- Full build completes without errors
- Spot-check 3-5 rendered slides via screenshot: first, one complex layout, last

### 4. Failure triage

- **Builder fails on a marker** (unknown color like `[x|göld]`): fix the TEXT in talk.json. Never work around it with CSS or by stripping markers — the loud failure is the system doing its job.
- **Render looks wrong but HTML/CSS files look right:** stale browser tab. Hard refresh first, then re-screenshot before changing any code.
- **Layout renders but composition is off** (squeezed, misaligned, wrong colors): the bug is in the engine (`engine/lib/layouts/`) or generated CSS in build.py — fix there, rebuild, re-look. Compare against the original reference deck (`~/Documents/squid-os-mirego/deck/`) when matching Mirego.
- **highlight.js eating marker spans:** code-steps slides (.code-slide) are excluded from hljs by design — if a layout needs marker spans inside <pre>, extend that skip rule.

### 5. Export to PDF (before/after a talk)

CLI: `python3 <skill-folder>/scripts/export-pdf.py --talk talks/<name> [--out <path.pdf>]`

- Runs after the deck is built and verified. Produces a landscape PDF, one fully-rendered slide per page (1920×1080, all fragments shown — as if every keyboard advance had happened).
- Fully offline: inlines CSS + images, strips the notes plugin and the remote-state sync script.
- ~1.5–3 s per slide → a 15-slide deck is done in ~30 s.
- Output default: `talks/<name>/deck/<name>.pdf`. The PDF is disposable — regenerate it whenever the deck is rebuilt.
- If the user wants per-fragment pages (one page per reveal step), say so and stop — that's not supported yet; the current export merges fragments per slide.

## Rules
- ⚠️ NEVER touch `talks/<name>/deck/index.html` (or anything in deck/) with write/edit tools — it is 100% AUTOGENERATED by build.py. The ONLY way to change it is: fix talk.json or the engine, then run build.py. If you catch yourself about to edit it, STOP and go to the source.
- The deck is disposable — never hand-edit talks/<name>/deck/; fix talk.json or the engine, then rebuild
- `build` and `validate` are file-only commands: they must not start servers or open browsers. Browser launch belongs exclusively to @skill:live-run `serve`, once at talk start; during iteration, reuse the existing presentation window and refresh it if needed.
- Single-slide build for iteration, full build before any real look or talk
- After any visual change: screenshot via @skill:os-vision and LOOK before reporting done — file-correct ≠ slide-correct
- Stale-tab check (hard refresh) comes BEFORE debugging phantom render bugs
- Asset states: file+prompt = OK · file only = OK · prompt only = ISSUE (generate) · neither = ISSUE (prompt + generate)
- Pre-flight before a talk: validate passes, all slides have notes, no asset ISSUES, demos have prompts, 3-5 slides spot-checked visually
- Marker failures are fixed in the source text, never worked around
- Engine/render bugs go to engine/lib/layouts/ or build.py generated CSS — never into the deck output
- export-pdf.py needs the deck built first; it never touches talk.json or the engine, only reads deck/index.html and writes the PDF

## Output Format
```
## 🏗️ Build Report

**Talk:** <name> · **Mode:** full | slide N
**Result:** ✅ built → talks/<name>/deck/index.html (<N> slides) | ❌ <error>

### Pre-flight (when run)
| Check | State |
|-------|-------|
| Schema + markers (validate) | ✅ / ❌ <details> |
| Assets: <n> ok · <n> prompt-only · <n> missing+prompt | ✅ / ⚠️ list |
| Slides with notes | <n>/<total> |
| Demos with prompts | ✅ / ⚠️ list |

### Visual check
- s<N>: ✅ looks right | ⚠️ <what's off>

### Next
1. <fix or 'talk is ready'>
```

## Resources
### Scripts

| File | Description |
|---|---|
| `build.py` | Compiles talk.json into the Reveal.js deck (index.html + css/style.css + assets). Verbs: build, validate, preview. |
| `export-pdf.py` | Exports a built deck to a PDF — one fully-rendered slide per page. Use after a talk is built and ready. |

### References

| File | Description |
|---|---|
| `export-pdf.md` | CLI reference for export-pdf.py: usage, requirements, timing, troubleshooting. |

## Examples
**User:** "rebuild and check slide 14"

**Agent:**
1. `build.py --talk talks/mirego build --slide 14` → then full build (CSS may be involved)
2. Screenshots the deck window at #/s14 via @skill:os-vision
3. Looks: title top-left ✅, orange Me / dim >AI ✅, gold labels ✅, spacing tight ✅
4. Reports: Built ✅ · s14 verified visually · nothing else touched

**User:** "is the talk ready?"

**Agent:**
1. Runs validate + assets list --pending
2. Finds: s7 has no notes · s12-img1 prompt set but file missing
3. Reports punch list: 2 issues — add notes to s7, generate s12-img1 (assets skill). Everything else green. Not ready yet.

**User:** "export the terra-agentica deck to pdf"

**Agent:**
1. `export-pdf.py --talk talks/terra-agentica` → 15 slides, ~30 s
2. Reports: `talks/terra-agentica/deck/terra-agentica.pdf` (15 pages, 4.1 MB) — fragments merged per slide.
