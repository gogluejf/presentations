---
name: slide
description: "Creates and edits slides in a talk: proposes layout from the slide's meaning, fills content with markup discipline, coaches toward clarity (one idea per slide), and executes via the slide.py CLI. Use when adding, changing, or reviewing any slide."
allowed-tools: bash read_file edit_file
---

## Overview
The slide skill turns a decided beat into a concrete slide in talk.json. It knows all 8 layouts (what each renders, what it's best at, its content schema and CLI args — one reference doc per layout), the text markup system (colors, code, highlight), and the coaching rules that keep slides clear: one idea per slide, title is the claim not a label, max ~6 visible elements, reveal only for escalating arguments. Workflow: propose the slide to the user in plain language (layout + why + content preview), get agreement, execute with slide.py, then invoke @skill:deck-builder to rebuild and screenshot via @skill:os-vision to verify the render. Sibling skills: @skill:draft (beats come from there), @skill:notes (speaker notes), @skill:assets (visuals), @skill:deck-builder (rebuild/verify).

### CLI quick reference

Each layout has its OWN flag set (enforced by argparse — wrong flags are rejected). Run `slide.py layouts` for the full table.

```
slide.py --talk talks/<name> add --layout <L> [flags for L]
slide.py --talk talks/<name> set-layout --slide N --layout <L> [flags for L]
slide.py --talk talks/<name> show [--slide N]
slide.py --talk talks/<name> remove --slide N
slide.py --talk talks/<name> move --from N --to M
slide.py layouts                        # no --talk needed
```

Common flags (all layouts): `--title "..."`, `--ai-notes "..."`.

**Central profile assets** — `slide.py init` copies the whole `profile/assets/` set into every new talk: `squid-mark` (footer), `squid-logo` (cover default), `jf-avatar-crop` (bio avatar default), `qr-linkedin` (bio QR default), plus the project art (`squid-os`, `rig-stack`, `run-n-gun`). `profile/assets/` is the single source of truth for brand imagery — `engine/template-deck/images/` is retired as a source. Pass `--image`/`--qr` only to override.

**Standard opener (slides 1-3)** — `init` creates the three-slide opener directly from the central profile, so speaker identity is NEVER stored in talk.json:
- **Slide 1 (cover):** the talk title + `squid-logo`. Optional `--subtext` for the dim line (e.g. `[Local AI|gold] · Event 2026`).
- **Slide 2 (bio):** name, role lines, headline, avatar + LinkedIn QR — all read live from `profile/profile.json`.
- **Slide 3 (columns, "What I'm building now"):** one column per project from `profile/projects.json` (image + subtext); the images are already in the talk because the whole profile asset set was copied at init.

Edit these like any other slide after init (title, notes, subtext) — but don't retype the bio; if the profile changes, edit the profile and re-init a NEW talk.

| Layout | Flags |
|--------|-------|
| cover | `--image ID` (default: squid-logo) · `--subtext TEXT` (title comes from `--title`) |
| bio | `--name TEXT` (req) · `--item TEXT` (repeatable) · `--image ID` (default: jf-avatar-crop) · `--qr ID` (default: qr-linkedin) |
| single-image | `--image ID` (req) · `--reveal all\|step` |
| columns | `--col SPEC` (repeatable) · `--weight N` (per col) · `--width auto\|N%` · `--reveal` |
| title-rows | `--row TEXT` (repeatable, max 4) · `--reveal` |
| full-screen | `--image ID` (req) |
| code-steps | `--chunk TEXT` (repeatable) · `--language LANG` · `--reveal` |
| row-groups | `--line "style=...;text=..."` (repeatable) · `--new-group` · `--reveal` |

Column spec types: `type=list;title=X;items=a|b|c` · `type=image;image=ID;title=X;subtext=Y` · `type=code;language=bash;text=...` · `type=paragraph;text=...` (add `align=center` for centered).

Row line styles: `title` · `code` · `subtle` · `text`.

## Variables
- `<skill-folder>` — directory containing this SKILL.md
- `<working-dir>` — active working directory and project root for the current session (the presentations repo)

## Instructions
### 1. Understand the slide's job

Before touching any layout, answer (from the beat or the user's words):
- What is the ONE thing this slide must make the audience believe/feel?
- Is it a claim (needs proof on screen), a story beat (words only), a break (one big statement), or a reference (chart/photo)?

If the answer is fuzzy, say so and ask — do not guess a layout for a slide whose job is unclear.

### 2. Pick the layout (by meaning, not by content count)

| Layout | Use it when | Avoid it when |
|--------|-------------|---------------|
| `cover` | Slide 1: logo + talk title (+ subtext) | Anywhere else |
| `bio` | Speaker intro: name, credential list, avatar, QR | Any other use of a person's photo |
| `single-image` | ONE image carries the slide; optional title above | Two+ images (use columns) or image is just decoration |
| `columns` | 2-4 parallel things: lists, images (+subtext), code panels, paragraphs; per-column weight/align | Things that must be read in strict sequence (use row-groups/code-steps) |
| `title-rows` | STATEMENT slides: 1-3 big centered lines the audience FEELS — section breaks, punchlines, single statements (no h2 title) | Content the audience must READ/SCAN with grouping or hierarchy → `row-groups`; more than 3 lines |
| `full-screen` | Full-bleed image with bottom-left title overlaid | When the image needs to be studied pixel-by-pixel (use single-image) |
| `code-steps` | A conversation/command sequence revealed chunk by chunk in one dark panel | Static code the audience reads all at once (row-groups) |
| `row-groups` | STRUCTURED content the audience reads/scans: lines in visual clusters, 5 line styles, per-group reveal | Statements the audience should feel, not read → `title-rows`; flat lists with no grouping logic (use columns) |

**Every layout has an options reference** — read `<skill-folder>/references/layouts-<name>.md` BEFORE building. It documents every content key, its default, what it renders, and the CLI mapping. If a property you need isn't documented there, check the renderer in `engine/lib/layouts/render.py` — and then UPDATE the reference doc.

Read the matching reference doc before building: <skill-folder>/references/layouts-<name>.md (what it renders, features, CLI args, real Mirego example).

### 3. Apply markup with discipline

Inline markers work in ANY text field of ANY layout. The deck builder converts them to spans; one global CSS block renders them.

| Marker | Renders as | Color |
|--------|-----------|-------|
| `[word\|gold]` | gold span | #f0c040 |
| `[word\|color]` | named palette color | gold / orange / green / red / dim |
| `` `word` `` | code styling (mono) | #f0c040 mono |

Palette: cream #f4e8e0 (default), gold #f0c040, orange #f08912, green #40d880, red #e04050, dim #a89aa2.

Coaching rules:
- Highlight the ONE word that carries the claim — not five words. If everything is gold, nothing is.
- Use colors to encode MEANING consistently across the talk (e.g. orange = local, dim = cloud/old world). Pick the encoding early and keep it.
- \`code\` for actual commands, tool names, API calls — never as decoration.
- One marker per span, no nesting. Unknown/misspelled color → builder fails loudly; fix the text, don't work around it.
- Never put markers inside demo prompts (prompts are verbatim) or in notes/draft (plain speech).

### 4. Decide reveal

`reveal` lives INSIDE the layout content (not slide root). Values: `all` (default, static) or `step` (keypress reveals next element/group).

- `step` when the audience must WATCH the argument build: escalating claims, a sequence where each line depends on the previous, a before/after payoff.
- `all` for complete thoughts shown at once: charts, photos, comparisons the audience scans freely.
- No repeating elements → no reveal field at all.
- Max ~4-5 steps per slide; if you need more, the slide is doing two jobs — split it.

### 5. Propose, then execute (never create silently)

1. Show the user a plain-language proposal:
   - Title (the claim, not a label)
   - Layout + one-line reason tied to meaning
   - Content preview (what's on screen)
   - Notes count, visuals if any
2. User agrees or adjusts → only then run slide.py.
3. Execute with the CLI:
   - New slide: `python3 <skill-folder>/scripts/slide.py --talk talks/<name> add --layout <L> --title "..." [layout args]`
   - Change layout/content: `set-layout --slide N --layout <L> [layout args]`
   - Remove/move: `remove --slide N`, `move --from N --to M`
   - Inspect: `show [--slide N]`
4. Speaker notes go through @skill:notes (notes.py), not slide.py.
5. Visuals: register image prompts via @skill:assets (assets.py set-prompt); reference by asset id in content.
6. Verify: invoke @skill:deck-builder to rebuild the deck (it runs `build.py --talk talks/<name> build`), then screenshot the slide via @skill:os-vision and LOOK at it yourself before reporting done. A slide that wasn't looked at isn't done.

### 7. Naming skills, agents & tools on slides

When a slide names Squid-OS capabilities (tools, skills, agents), use this encoding:

| Element | Marker | Example |
|---------|--------|---------|
| @-prefix | dim | `[@tool:\|dim]`, `[@skill:\|dim]`, `[@agent:\|dim]` |
| Capability name | gold (inside code mark) | `` `[open\|gold]` `` → renders gold mono |
| Connecting words | plain cream | `+`, `·`, `and` |

So: `[@tool:\|dim]`[open\|gold]`` reads as dim "@tool:" + gold "open". The prefix is noise (dim), the NAME is the point (gold). Same rule for `@skill:` and `@agent:`.

**Gold = emphasis, used sparingly:**
- The capability/term being introduced → gold
- The payoff/emphasis line of a group (the second line that lands the point) → gold, e.g. "[changes your entire OS experience|gold]"
- Key numbers or terms the audience must remember → gold
- Everything else stays cream. If more than ~2 elements per slide are gold, nothing is emphasized.

**Color map (keep consistent across the talk):**
- gold = the point / key term / name being highlighted
- orange = human / local / active actor
- dim = machine / cloud / old world / noise (like @-prefixes)
- green = success / check
- red = warning / cost / loss

Pick this map when the talk starts; never break it mid-talk.

### 8. Challenge weak slides (the coaching layer)

Before proposing, run the beat through these:
- **One idea test:** if the slide needs "and" to explain itself, it's two slides.
- **Title = claim:** "Local is 20x faster" not "Performance". The title should be true or false — a label proves nothing.
- **Proof on screen:** a claim with no visual/number/demo on the slide is an opinion. Flag it: what would you SHOW?
- **Element budget:** max ~6 visible elements (columns count as their items; rows count per line). More → split or cut.
- **Words that do a picture's job:** "as shown in the diagram below" → make the diagram the slide, not a caption.
- **Notes exist:** every slide gets speaker notes; the talk is a speech that happens to have visuals.

## Rules
- ⚠️ NEVER touch `talks/<name>/deck/index.html` (or anything in deck/) with write/edit tools — it is 100% AUTOGENERATED by build.py. The ONLY way to change it is: fix talk.json, then invoke @skill:deck-builder. If you catch yourself about to edit it, STOP and go to the source.
- ⚠️ READ THE LAYOUT REFERENCE BEFORE BUILDING — `references/layouts-<name>.md` documents every option, default, and CLI mapping for that layout. Never guess a property or work from memory. If the option you need isn't documented there, check the renderer in `engine/lib/layouts/render.py`, use the property it supports, and UPDATE the reference doc so the next session knows.
- ⚠️ NEVER HACK CSS TO WORK AROUND A MISSING FEATURE — no per-slide `#sXX` rules, no overrides of generated CSS, no one-off styling patches. If a visual effect needs one, a schema property is missing: add it to the renderer + GENERIC layout CSS (class-based, no slide IDs) + the reference doc, then use the property. Per-slide CSS hacks are forbidden — they accumulate, break rebuilds, and hide real gaps in the layouts.
- Propose before creating — never write to talk.json without user agreement on the proposal
- One idea per slide; split at the first "and" that explains two things
- Title is the claim (true/false), never a label
- Max ~6 visible elements per slide
- Max 4-5 reveal steps per slide
- Highlight at most 1-2 words per line with color; consistent color encoding across the talk
- No markers in demo prompts or speaker notes
- Color encoding is consistent per talk: pick the meaning→color map early (e.g. orange = human/local, dim = machine/cloud, gold = key term/paths that matter) and never break it
- Reveal only inside layout content; only for layouts with repeating elements
- Every slide gets speaker notes (via @skill:notes)
- Always invoke @skill:deck-builder to rebuild after changes, then screenshot via @skill:os-vision and verify the rendered slide yourself before reporting done
- Layout choice comes from meaning, never from element count
- Follow the design doc (docs/design.md §3.1) when this skill and it disagree

## Output Format
```
## 📋 Slide Proposal

**Slide N:** <title — the claim>
**Layout:** <layout> — <one-line reason tied to meaning>
**On screen:**
- <element 1>
- <element 2>
**Reveal:** all | step (N steps) | —
**Notes:** <count> bullet(s)
**Visuals:** <asset ids + one-line prompt each, or 'none'>

Create this slide? (y/n/adjust)
```

## Examples
**User:** "add a slide for the part where I show local vs cloud latency"

**Agent:**
1. Reads the beat (claim: local is faster; visual line: latency chart)
2. Proposes:
   ## 📋 Slide Proposal
   **Slide 12:** Local is 20x faster
   **Layout:** columns — two opposing sides compared, audience scans both freely
   **On screen:**
   - Col 1 "Cloud": 800ms avg · per-token billing · [data leaves|red]
   - Col 2 "Local": 40ms avg · free after hardware · data stays
   **Reveal:** all
   **Notes:** 3 bullet(s)
   **Visuals:** s12-img1 — latency bar chart, local vs cloud
   Create this slide? (y/n/adjust)
3. User: "make it step reveal so they watch local land last"
4. Agent runs: slide.py set-layout ... --reveal step (local column last), notes.py adds bullets, assets.py set-prompt registers the chart, rebuilds deck, points user at #/s12

**User:** "this slide feels heavy"

**Agent:** shows the slide's content, counts elements (7 visible), finds the "and": it argues both speed AND privacy. Splits into two slides: one claim each, one visual each. Proposes both.

## Resources

### References
| File | Description |
|---|---|
| `layouts-bio.md` | Bio layout: speaker intro with photo, identity list, QR. Schema, CLI args, Mirego example. |
| `layouts-code-steps.md` | Code-steps layout: sequential text/code chunks with step reveal. Schema, CLI args, Mirego example. |
| `layouts-columns.md` | Columns layout: 2-4 parallel columns of lists or images. Schema, CLI args, Mirego example. |
| `layouts-cover.md` | Cover layout: slide 1, logo + title. Schema, CLI args, Mirego example. |
| `layouts-full-screen.md` | Full-screen layout: full-bleed image with title overlay. Schema, CLI args, Mirego example. |
| `layouts-row-groups.md` | Row-groups layout: lines in visual clusters with per-group reveal. Schema, CLI args, Mirego example. |
| `layouts-single-image.md` | Single-image layout: one image carries the slide. Schema, CLI args, Mirego example. |
| `layouts-title-rows.md` | Title-rows layout: 1-3 big centered lines, section-break pattern. Schema, CLI args, Mirego example. |
