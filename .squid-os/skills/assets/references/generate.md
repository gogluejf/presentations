# Generating Presentation Assets

How assets are produced, by type. The asset registry (talk.json `assets`) is the
single source of truth; this doc is the production manual.

## Backend routing

| Type | Backend | Use for |
|------|---------|---------|
| `qr` | invoke **@skill:qr-code** | QR codes (brand colors, center logo, labels) |
| `svg` | hand-built SVG, design-system tokens | diagrams, schematics, architecture — anything crisp & editable |
| `screenshot` | build HTML widget → capture via browser | rich interactive data-viz too complex for clean SVG |
| `ai-image` | `scripts/image_gen.py` (ChatGPT-in-browser via browser-harness daemon) | art, illustrations, icons, single punchy charts |
| `provided` | user supplies the file | photos, avatars, external art |

Choose by what the slide needs, not by habit:
- Needs to stay sharp at any zoom AND be tweakable later → **svg**
- A chart with real numbers the audience will scrutinize → **svg** or **screenshot**
- One punchy conceptual chart / visual metaphor → **ai-image** (gen AI is efficient here)
- Atmospheric art, icon in our visual language → **ai-image**
- Scannable code/URL → **qr**

## Provided context (draft/data/)

Context files are LINKED to their asset via `provide-file/provide-text --for <asset-id>` —
the script names them `<asset-id>-<kind>.<ext>` and records the link in talk.json
under the asset's `refs`. Before generating an asset, read ITS refs (from
`assets.py list` or talk.json) — those files are its context. Unlinked
draft/data/ files are general context only. Never rename these files by hand.

- **ai-image**: upload the asset's reference files into the conversation ALONGSIDE the
  2 style refs; weave its notes .txt content into the prompt as explicit context
  ("Context provided by the speaker: ...")
- **svg / screenshot**: read the asset's data files FIRST — chart values come from CSVs
  (never retyped from memory), layout inspiration from reference images,
  constraints from .txt files
- **qr**: target URL comes from provided text/files

Rules: one file = one thing, linked with --for when it steers a specific asset.
draft/data/ is private working context — deck-builder copies only assets/, so it
never ships. Data flows one way: draft/data/ → generation → assets/images/.

## Naming convention

`<first-slide-id>-<name>.<ext>` — named after the FIRST slide (in slide order)
that uses the asset. An asset may be reused by later slides; the name stays
anchored where it was born. Seamless-gradient variants get a `-bg` suffix
(e.g. `s12-latency-chart.png` + `s12-latency-chart-bg.png`).

## Design system anchors (for svg + ai-image)

From `engine/build/design-system.md`:
- Palette: cream `#f4e8e0` · gold `#f0c040` · orange `#f08912` · green `#40d880` · red `#e04050` · dim `#a89aa2`
- Backgrounds: A/B/C gradient variants (B typical for section breaks)
- Fonts: sans (Segoe UI/Inter) for text, ui-monospace for code/labels
- The squid mark (references/images/ref-squid-mark.png) is the brand element —
  use as an accent when appropriate, or full-bleed on cover-style moments

---

# AI image generation (image_gen.py) — full procedure

Copied from the html-game sprite-gen skill. Talks to the **browser-harness
daemon's IPC socket** (a persistent CDP connection to real Chrome) so we never
re-trigger Chrome's "Allow remote debugging" popup.

```
python3 <skill-folder>/scripts/image_gen.py <subcommand> [args]
```

Subcommands: `new-chat`, `upload`, `send`, `wait`, `download`, `screenshot`, `state`.

### 0. Prerequisites (check ONCE per session, before first generation)

1. **Bootstrap:** run the browser-use bootstrap — it launches a DEDICATED visible
   Chrome with CDP on port 9222 and saves its WebSocket URL to
   `~/.config/squid-os/browser-use.json`:
   ```bash
   bash ~/.config/squid-os/skills/browser-use/scripts/bootstrap.sh
   ```
   A new visible Chrome window appears — that is EXPECTED (it's the harness's
   own browser, separate from your daily one). Do NOT launch other Chromes
   manually; they are not what the pipeline drives.
2. **Wake the harness daemon with BU_CDP_WS** (CRITICAL — this is the step that
   is easy to miss). `image_gen.py` talks to the browser-harness daemon's socket
   (`~/.config/browser-harness/runtime/*.sock`), but the daemon only starts and
   attaches when `BU_CDP_WS` points it at bootstrap's Chrome. Without it, the
   daemon fails to attach and tries to LAUNCH ANOTHER browser (browser pile-up).
   Run this once:
   ```bash
   BU_CDP_WS="$(python3 -c 'import json; print(json.load(open("$HOME/.config/squid-os/browser-use.json"))["cdp_ws"])')" \
     browser-harness <<'PY'
   print(page_info())
   PY
   ```
   Success = it prints the current page info (e.g. a new-tab page) with NO
   "chrome-not-running" / "launching it" messages. After this, the daemon stays
   alive and `image_gen.py` works directly.
3. **Dependency:** `pip install websocket-client` (one-time).
4. **ChatGPT login:** `image_gen.py new-chat` navigates to chatgpt.com. Screenshot
   and inspect: if redirected to `/auth/login_with`, the user is NOT logged in —
   tell them to log in via the VISIBLE harness Chrome window, wait, re-check.
   Do NOT proceed until logged in.

### Failure table (do NOT improvise — follow the row)

| Symptom | Cause | Fix |
|---|---|---|
| `browser-harness daemon socket not found` | daemon never started | run step 2 (BU_CDP_WS wake) |
| `chrome-not-running: no supported Chromium-family browser is running` + new windows appearing | daemon can't attach, auto-launching browsers | STOP. Run step 2 with BU_CDP_WS. Never launch Chrome by hand. |
| Bootstrap says "Chrome failed to start with CDP" | CDP port busy or snap issue | check `curl http://127.0.0.1:9222/json/version`; re-run bootstrap |
| Snap Chromium detected | snap package cannot expose CDP properly | `browser-harness doctor --fix-snap` (native .deb Chrome); ask the user before installing anything system-wide |
| Redirected to `/auth/login_with` | not logged in | user logs in via the visible window; wait; re-check |

### 1. Session management (style consistency lives here)

**One conversation per SLIDE.** Style consistency comes from GPT seeing the
slide's sibling images in the same thread — that only works if they're made
back-to-back there.

- First asset of a slide: `new-chat` → save the resulting URL
  (`https://chatgpt.com/c/<uuid>`) as the slide's `<chat-url>`
  (e.g. `talks/<name>/draft/data/<slide-id>-chat-url.txt`).
- All other assets OF THE SAME SLIDE: pass `--chat-url <CHAT_URL>` so GPT
  continues the same conversation and sees its siblings.
- A NEW slide = a NEW conversation (`new-chat` again), even within the same
  talk. Cross-slide consistency comes from the attached style reference +
  shared palette rules in the prompt — NOT from one mega-conversation.
- Never claim in a prompt that images were "made earlier in this conversation"
  unless they actually were — a false anchor confuses the model.

### 2. The generation sequence (per asset)

```bash
# 1. fresh chat (first asset only) or re-attach the talk's conversation
python3 <skill-folder>/scripts/image_gen.py new-chat --chat-url "<CHAT_URL>"

# 2. attach style references (clears stale chips first)
#    ALWAYS upload the style example (STYLE REFERENCE ONLY — never copy its
#    content or text); then add the type-specific guide:
#      ai-image (illustration) → ref-style-illustration.png (already covered)
#      ai-image (icon)            → ref-style-illustration.png + ref-logo.png
#      ai-image (chart)           → ref-style-illustration.png + ref-chart.png
#      svg / screenshot reference → ref-diagram.png
#      avatar / character         → ref-style-illustration.png + ref-squid-mark.png
#      drawing (3D cartoon)       → ref-style-drawing.png
python3 <skill-folder>/scripts/image_gen.py upload --file <skill-folder>/references/images/ref-style-illustration.png
# every FURTHER reference in the same composer needs --keep (default clears chips first):
python3 <skill-folder>/scripts/image_gen.py upload --file <skill-folder>/references/images/<TYPE-SPECIFIC-GUIDE>.png --keep
python3 <skill-folder>/scripts/image_gen.py upload --file <ASSET-REFERENCE-1> --keep
python3 <skill-folder>/scripts/image_gen.py upload --file <ASSET-REFERENCE-N> --keep
# final chip count must equal the number of references you intended — check the CHIPS: line

# 3. send the prompt (built from a prompt style — see references/prompts/ (illustration/icon/chart/drawing; substitute {{PALETTE}} via scripts/palette.py))
python3 <skill-folder>/scripts/image_gen.py send --prompt "<PROMPT>" --chat-url "<CHAT_URL>"
#    verify it sent: input box empty OR a new user message bubble appeared.
#    If not sent: press Enter while focused, then re-check.

# 4. wait for generation to finish (auto-retries every ~5s until the image lands
#    or --max-total 270s is hit; a short-window timeout is NOT a failure)
python3 <skill-folder>/scripts/image_gen.py wait --timeout 90 --max-total 270 --expected-srcs <N>
#    N = unique large images expected in the conversation so far
#    (track it: starts at 0, +1 per successful generation in this session).
#    Completion = a new unique image present AND the composer input empty.
#    (The stop-button 'generating' flag is unreliable in current ChatGPT DOM —
#    do not gate on it.) If it gives up at max-total, just re-run wait.

# 5. download the newest image
python3 <skill-folder>/scripts/image_gen.py download --output <talk>/<registered file path>

# 6. verify
python3 <skill-folder>/scripts/image_gen.py screenshot --output /tmp/gen-check.png
```

After download: inspect_media the result (subject right? palette right? any
hallucinated text? chart numbers matching the prompt?). Fail → fix prompt,
repeat from step 3 in the SAME conversation.

### 3. Failure modes

| Symptom | Fix |
|---------|-----|
| `browser-harness daemon socket not found` | Run @skill:browser-use bootstrap |
| Login redirect loop | User logs in via visible Chrome window; re-check |
| Prompt didn't send | Press Enter while composer focused; verify bubble appeared |
| `wait` times out | Generation may still be running — re-run wait once; then screenshot to see actual state |
| Download grabs wrong image | Check `--expected-srcs` tracking; screenshot the page and identify which image is the new one |
| Style drift across assets | Same conversation + both refs attached every time; if drift persists, add explicit "match the previous images in this conversation" to the prompt |

Only fall back to manual browser-harness heredocs (raw CDP JS) if the script
itself fails — and say so when you do.

## Prompt styles (references/prompts/)

ALWAYS start from a template, never freehand:
- `illustration.md` — presentation art / illustration
- `icon.md` — icon-style in our visual language (squid-family look)
- `chart.md` — single conceptual chart (data stated explicitly; verify rendered numbers)

Every prompt states: (1) image FOR A PRESENTATION SLIDE, (2) **aspect ratio
matched to the target layout** (full-screen/single-image → 16:9; 3+ columns →
1:1 or 3:4 — see art.md aspect table), (3) style consistency with the attached
references, (4) design-system palette by name/hex, (5) background = theme color
OR alpha — never left to chance.

## Post-generation: gradient seamless (user decides)

After ANY produced/imported raster lands:
1. Inspect it with inspect_media — intent matched? regenerate/fix NOW if not
2. Open it with @tool:open so the USER sees it
3. **Gradient-seamless decision (user's call, never arbitrary):**
   - Already alpha/transparent → skip, tell the user why
   - Otherwise ASK: apply the gradient-seamless treatment?
     Recipe: `references/gradient-seamless.md` (elliptical alpha mask +
     content-protection). Output → `<name>-bg.png`, registered as its own asset
4. Confirm final state: file ✅ · registry complete ✅ · slide references id ✅
