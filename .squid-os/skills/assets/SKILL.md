---
name: assets
description: "Produces and manages presentation assets: QR codes via qr-code skill, design-system SVG diagrams, HTML-widget screenshots, and AI-generated art/icons/charts via the image_gen pipeline. Registers every asset in talk.json with a type, enforces naming, and runs the post-gen gradient-seamless check (user decides). Use when a slide needs an image that doesn't exist yet."
allowed-tools: bash read_file edit_file open inspect_media
---

## Overview
The assets skill turns visual intent into real files. Four production backends routed by asset type: qr (@skill:qr-code), svg (hand-built from design-system tokens — crisp, editable), screenshot (HTML widget captured for rich data-viz), ai-image (ChatGPT-in-browser via image_gen.py, copied from sprite-gen, driven by prompt styles in references/prompts/ that enforce deck style-consistency against 2 reference images). Every asset lives in the talk.json registry with id, file, type, prompt, bg — named <first-slide-id>-<name>, reusable across slides. After any generated/imported raster lands, the image is opened with @tool:open and the USER decides whether to apply the gradient-seamless treatment (references/gradient-seamless.md) — skipped for alpha images, never applied arbitrarily.

## Variables
- `<skill-folder>` — directory containing this SKILL.md
- `<working-dir>` — active working directory and project root for the current session (the presentations repo)

## Instructions
### 1. Register first, produce second

Every asset starts as a registry entry in talk.json BEFORE any file exists:
```
python3 <skill-folder>/scripts/assets.py --talk talks/<name> register --id <first-slide-id>-<name> --type <qr|svg|screenshot|ai-image|provided> [--file PATH] [--bg alpha|theme]
```
- **ID convention:** `<first-slide-id>-<name>` — named after the FIRST slide (in order) that uses it. The asset may be reused by later slides; the name stays anchored to its birth slide. Seamless variants: `-bg` suffix.
- **bg:** ai-image outputs are ALWAYS requested as transparent PNG (the slide provides the background). `bg` records the MEASURED result after download (pixel check): `alpha` = verified transparent · `baked` = GPT ignored alpha and painted a background → fix via re-ask or `edit --method bg-match`
- ai-image assets get their prompt via `set-prompt` (prompt styles in references/prompts/)
- Then produce the file per its type (§2), then verify + post-gen check (§3)
- List state anytime: `assets.py list [--pending]` (MISSING / NO_PROMPT)

### 1b. Provided context (draft/data/)

Source material you provide to steer generation lives in `<talk>/draft/data/` —
a PRIVATE working folder, NEVER shipped to the deck (deck-builder copies only
`assets/`). One file = one thing. **Context files are linked to the asset they
steer via `--for <asset-id>`** — the script names them deterministically
(`<asset-id>-<kind>.<ext>`) and records the link in talk.json under the asset's
`refs`. The registry is the source of truth for "which file belongs to which
asset"; never rename these files by hand.

Kinds: `reference` (visual reference image) · `data` (CSVs, anything data-like)
· `notes` (text context). Default: `reference` for files, `notes` for text.

```
assets.py --talk talks/<name> provide-file --src /path/to/ref.png --for s3-runngun
assets.py --talk talks/<name> provide-text --for s3-rigstack --text "..."
assets.py --talk talks/<name> list-data        # grouped by owning asset
```

Files provided WITHOUT `--for` are general context (unlinked); use `--for`
whenever a file steers a specific asset.

### 2. Produce by type

**qr** — invoke @skill:qr-code with brand colors + center logo, save output to the registered file path.

**svg** — hand-write SVG using design-system tokens (palette: cream #f4e8e0, gold #f0c040, orange #f08912, green #40d880, red #e04050, dim #a89aa2; bg variants A/B/C; sans for text, mono for labels). Crisp at any zoom, editable as code later. Use for diagrams/schematics/architecture and data-accurate charts.

**screenshot** — full recipe in `references/screenshot.md`: self-contained HTML widget (inline CSS, design-system tokens, fixed 1920×1080 canvas, real data hardcoded, no slide chrome) saved to assets/widgets/, captured headless at exact canvas size (or via @skill:os-vision when live state matters). For deterministic data-viz too rich for clean SVG.

**ai-image** — full procedure in `references/generate.md` (prerequisites, session reuse, per-step verification, failure table). The short form:
1. Prereqs once per session (full details + failure table in references/generate.md §0): bootstrap (`bash ~/.config/squid-os/skills/browser-use/scripts/bootstrap.sh` — a dedicated visible Chrome appears, that's expected) → **wake the daemon with `BU_CDP_WS`** read from `~/.config/squid-os/browser-use.json` (without this the daemon auto-launches extra browsers — never launch Chrome by hand) → verify ChatGPT logged in via the visible window
2. **One conversation per SLIDE** — first asset of the slide: `new-chat`, save the URL as the slide's `<chat-url>`; all other assets of THAT slide pass `--chat-url` so GPT sees its siblings and matches them. New slide = new conversation; cross-slide consistency comes from the style reference attachment + palette rules, not from one mega-conversation. Never write "made earlier in this conversation" into a prompt unless those images are actually in that thread.
3. Per asset: `upload` ref-style-illustration.png ALWAYS (style reference ONLY — see rule below) + the type-specific guide + any asset-specific references — **every upload after the first needs `--keep`** (default clears previous chips) (icon→ref-logo, chart→ref-chart, diagram→ref-diagram, avatar→ref-squid-mark) → `send --prompt "<from prompt style>" --chat-url ...` (verify the message bubble appeared) → `wait --timeout 90 --max-total 270 --expected-srcs N` (N = unique large images so far in this conversation; auto-retries every ~5s until the image lands or 270s elapses — a timeout is NOT a failure, just re-run wait) → `download --output <registered file>` → `screenshot` + inspect_media to verify
4. Prompt styles (ALWAYS start from one, never freehand): `references/prompts/illustration.md` · `icon.md` · `chart.md` · `drawing.md` — substitute `{{PALETTE}}` with live design-system values (`scripts/palette.py`) before sending (chart: data stated explicitly, verify rendered numbers after download)
5. Every prompt states: presentation-slide context, ref-consistency, design-system palette, explicit background (theme color OR alpha)


### 3. Verify + post-gen gradient check (every raster)

After ANY produced/imported raster image lands:
1. Inspect it with inspect_media — does it match the intent? wrong subject, hallucinated text, off-palette colors → regenerate/fix NOW, don't ship
2. Open it with @tool:open so the USER sees it
3. **Gradient-seamless decision (user's call, never arbitrary):**
   - Image already alpha/transparent → skip, tell the user why
   - Otherwise ASK: "apply the gradient-seamless treatment so it blends into any slide background?"
   - If yes: follow references/gradient-seamless.md (elliptical alpha mask + content-protection), save as <name>-bg.png, register that variant too
4. Confirm final state: file on disk ✅, registry entry complete ✅, slide references the id ✅

### 4. Modify existing assets

Post-process an asset's image via the `edit` subcommand:

```bash
assets.py --talk talks/<name> edit --id <ID> --method bg-match [--bg-variant A|B|C] [--lo N] [--hi N] [--feather N]
assets.py --talk talks/<name> edit --id <ID> --method gradient   # prints the manual recipe
```

- **bg-match** — recolors a baked-in background to the EXACT slide gradient (seamless, no size change). Auto-reads the slide's bg variant from the built CSS (or `--bg-variant`). Full technique + tuning in `references/bg-match.md`. **Skip for alpha/transparent assets.**
- **gradient** — the elliptical seamless-fade recipe (`references/gradient-seamless.md`); printed as a manual recipe since it needs per-image inspection.

Other tweaks (resize/crop, recolor) — PIL one-liners; keep aspect unless the layout demands otherwise.

## Rules
- Register in talk.json BEFORE producing the file — the registry is the single source of truth
- ID = <first-slide-id>-<name>; reusable across slides, name anchored to birth slide; -bg suffix for seamless variants
- Pick backend by what the slide needs: crisp+editable → svg · data-accurate chart → svg/screenshot · conceptual chart/art/icon → ai-image · scannable code → qr
- AI prompts always start from a prompt style (illustration/icon/chart) — never freehand; always state presentation context, ref-consistency, palette, and explicit background
- Attach ref-style-illustration.png ALWAYS + the type-specific guide (icon→logo, chart→chart, diagram→diagram, avatar→squid-os-avatar) before any ai-image generation
- The style example is a STYLE REFERENCE ONLY: match its rendering style, lighting, palette and mood — NEVER copy its subject, composition, or any text/wordmarks it contains. Every prompt must say this explicitly (the prompt styles already do).
- Verify rendered chart numbers against the prompt after download — regenerate on drift
- After every raster: pixel-check the alpha channel (registry `bg` = measured reality, never intent), inspect_media + @tool:open for the user; if baked, ask about bg-match/gradient-seamless — never apply arbitrarily
- Design-system palette only: cream/gold/orange/green/red/dim — no off-palette hues
- Provided context lives in <talk>/draft/data/ (private, never shipped) — text as .txt, files copied as-is, named for content; the AI inspects it (list-data) and feeds relevant pieces into generation per backend
- Data flows one way: draft/data/ → generation → assets/images/; the deck never references draft/ at render time

## Output Format
```
## 🖼️ Asset Report

**Talk:** <name> · **Asset:** <id> [<type>]
**File:** <path> ✅/❌
**Prompt:** <one-line preview or 'n/a'>

### Production
- Backend: <qr | svg | screenshot | ai-image | provided>
- Result: <what was produced / what went wrong>

### Post-gen check
- Inspected: ✅ matches intent | ⚠️ <issue>
- Background: alpha (gradient skipped) | theme → asked user: yes/no
- -bg variant: registered | n/a

### Registry
| id | type | file | status |
|----|------|------|--------|
| ... | ... | ... | ok / MISSING / NO_PROMPT |

### Next
1. <action or 'asset ready'>
```

## Examples
**User:** "slide 12 needs a latency chart"

**Agent:**
1. Data-accurate comparison → svg (not gen-AI: numbers must be exact)
2. register --id s12-latency-chart --type svg --bg theme
3. Writes SVG: dark plum bg, cloud bar orange 800ms, local bar gold 40ms, labels cream
4. Opens it (@tool:open) — user approves. No gradient needed (theme bg baked in). Done.

**User:** "I want an icon for the OS-superpower slide"

**Agent:**
1. register --id s30-os-icon --type ai-image --bg alpha
2. set-prompt from prompts/icon.md template (squid-family look, transparent bg)
3. image_gen.py: new-chat → upload both refs → send → wait → download
4. inspect_media: ✅ squid-family styling, clean edges
5. @tool:open shows it — already alpha → tells user gradient skipped
6. Registers done; slide references s30-os-icon
