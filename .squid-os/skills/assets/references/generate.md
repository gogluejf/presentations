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

Before generating, run `assets.py --talk talks/<name> list-data` and inspect
what's available (`<talk>/draft/data/`). The AI judges relevance per asset —
a latency CSV doesn't belong in an icon prompt.

- **ai-image**: upload relevant data files into the conversation ALONGSIDE the
  2 style refs; weave relevant .txt content into the prompt as explicit context
  ("Context provided by the speaker: ...")
- **svg / screenshot**: read the data FIRST — chart values come from CSVs
  (never retyped from memory), layout inspiration from reference images,
  constraints from .txt files
- **qr**: target URL comes from provided text/files

Rules: one file = one thing, named for its content. draft/data/ is private
working context — deck-builder copies only assets/, so it never ships. Data
flows one way: draft/data/ → generation → assets/images/.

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

1. **Harness running:** @skill:browser-use must be bootstrapped — its daemon
   owns the Chrome instance and exposes `~/.config/browser-harness/runtime/*.sock`.
   If the socket is missing, run the browser-use bootstrap first.
2. **Dependency:** `pip install websocket-client` (one-time).
3. **ChatGPT login:** navigate to https://chatgpt.com/ in the visible Chrome
   window. If redirected to `/auth/login_with`, the user is NOT logged in —
   tell them to log in via the visible window, wait, re-check. Do NOT proceed
   until logged in.

### 1. Session management (style consistency lives here)

**All assets for one talk are generated in the SAME ChatGPT conversation.**
GPT seeing prior images of the deck is what keeps style consistent beyond the
reference attachments.

- First asset of a talk: `new-chat` → save the resulting URL
  (`https://chatgpt.com/c/<uuid>`) as the talk's `<chat-url>`
  (store it in the talk folder, e.g. `talks/<name>/.asset-chat-url`).
- Every subsequent asset: pass `--chat-url <CHAT_URL>` to `send` (and
  `new-chat` if the session died) so GPT continues the same conversation.

### 2. The generation sequence (per asset)

```bash
# 1. fresh chat (first asset only) or re-attach the talk's conversation
python3 <skill-folder>/scripts/image_gen.py new-chat --chat-url "<CHAT_URL>"

# 2. attach style references (clears stale chips first)
#    ALWAYS upload the art guide; then add the type-specific guide:
#      ai-image (art/illustration) → guide-style-art.png (already covered)
#      ai-image (icon)            → guide-style-art.png + guide-style-logo.png
#      ai-image (chart)           → guide-style-art.png + guide-style-chart.png
#      svg / screenshot reference → guide-style-diagram.png
#      avatar / character         → guide-style-art.png + guide-style-squid-os-avatar.png
python3 <skill-folder>/scripts/image_gen.py upload --file <skill-folder>/references/images/guide-style-art.png
python3 <skill-folder>/scripts/image_gen.py upload --file <skill-folder>/references/images/<TYPE-SPECIFIC-GUIDE>.png

# 3. send the prompt (built from a prompt style — see references/prompts/)
python3 <skill-folder>/scripts/image_gen.py send --prompt "<PROMPT>" --chat-url "<CHAT_URL>"
#    verify it sent: input box empty OR a new user message bubble appeared.
#    If not sent: press Enter while focused, then re-check.

# 4. wait for generation to finish
python3 <skill-folder>/scripts/image_gen.py wait --timeout 120 --expected-srcs <N>
#    N = unique large images expected in the conversation so far
#    (track it: starts at 0, +1 per successful generation in this session).
#    Manual fallback: poll every 5s up to 2 min — count imgs >80px wide,
#    check no 'generating'/stop-button present.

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
- `art.md` — presentation art / illustration
- `icon.md` — icon-style in our visual language (squid-family look)
- `chart.md` — single conceptual chart (data stated explicitly; verify rendered numbers)

Every prompt states: (1) image FOR A PRESENTATION SLIDE, (2) style consistency
with the attached references, (3) design-system palette by name/hex,
(4) background = theme color OR alpha — never left to chance.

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
