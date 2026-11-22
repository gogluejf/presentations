# Presentation Kit — Design Document

Status: **in progress** — decided rules are marked ✅, open items in §7.
This doc is the spine of the presentation skill package. Skills cite its sections.

---

## 1. Vision & Principles

A reusable kit for building and delivering talks. One shared **engine**, one
self-contained folder per **talk**. The talk is a *speech that happens to have
visuals* — the story comes first, slides earn their existence from the speech,
demos are proof attached to claims.

Principles:
- **Single source of truth:** the talk JSON. The deck is disposable output,
  always regenerable — never hand-edited.
- **Workspace, not assembly line:** no fixed pipeline order. Any skill runs at
  any time; the deck (or a single slide) rebuilds on demand.
- **Deterministic base, AI fine-tuning:** structure/theme/timing come from
  scripts (same input → same output); expressive one-off touches come from an
  AI pass guided by per-slide notes.
- **Verbatim prompts:** demo prompts are stored exactly as tested. No cleanup,
  no rewording — what was rehearsed is what fires.
- **No escape hatch:** if a slide doesn't fit the 8 layouts, a property is
  missing — add it to the renderer + generic CSS + layout reference doc.
  Data never routes around the JSON, and there is no freeform layout.

---

## 2. Artifacts

Two artifacts, two stages, two minds: writer's mind, then builder's mind.

### 2.1 Draft (writing stage) ✅ concept
The talk as a speech, before any visual exists. Ordered **beats** with notes.
A **working document, not the source of truth** — talk.json is authoritative
once beats are locked. The draft is scratch space for shaping the story.
- Purpose: find the story fast. A bad beat costs two lines to delete; as a
  slide it costs an hour.
- Test: read the draft aloud. Where you stumble, the story is broken.
- Format: draft.md — per beat: keyword title, type tag
  (story/claim/question/personal/transition), optional visual lines
  (one per future image), 2-5 notes bullets.

### 2.2 Talk JSON (build stage) ✅ concept
One object per slide. The machine spine consumed by the deck builder and the
live assistant.

```jsonc
{
  "title": "<talk title>",
  "slides": [
    {
      "id": 1,
      "title": "...",
      "layout": "<one of the 8 layouts>",         // see §3
      "content": { },                              // shape owned by the layout (§3, TBD)
      "ai_notes": "...",                           // freeform instructions to the AI
                                                   // generator for this slide (§3.3)
      "demos": [                                   // 0..n demos per slide
        {
          "name": "Invoke Tetris skill",           // 2–5 word keyword
          "prompts": [                             // verbatim, execution order
            "do a tetris game pinky girly",
            "do a tetris game army cammo"
          ]
        }
      ],                                           // prompts: [] allowed = manual beat
      "notes": [ ],                                // speaker notes (shape TBD §7)
      "assets": [ ]                                // asset refs (shape TBD §7)
    }
  ]
}
```

Decisions locked:
- ✅ Demos: array per slide; each demo = `name` + embedded `prompts`
  (verbatim strings). Prompt text lives ONLY here — separate prompt files
  retire. Single source, no two-place edits.
- ✅ A demo may have empty `prompts` (pure manual beat, e.g. physical action).
- ✅ `ai_notes`: per-slide freeform guidance for the AI generation pass.
  The instruction travels with the slide, versioned, reproducible on rebuild.

Talk folder layout:
```
talks/<name>/
├── draft.md        ← stage 1 working document (story shaping; NOT source of truth)
├── talk.json       ← stage 2 spine (single source of truth)
├── assets/         ← images/artifacts (naming convention §5)
└── deck/           ← generated output; nested git repo → GitHub Pages
```

---

## 3. Layouts & Design System

### 3.1 Layout inventory ✅ LOCKED (9 layouts, validated against the 47-slide Mirego deck)

**Core concept:** `layout` = the mold (rendering recipe: placement, alignment,
reveal behavior, CSS/script). `content` = the concrete (this slide's actual
data). The layout name selects which content schema is valid. One content
schema per layout.

| # | Layout | Reveal | Mirego reference slides |
|---|--------|--------|--------------------------|
| 1 | `bio` | — | s2 |
| 2 | `single-image` | ✅ (image can appear on keypress) | s5–13, 16–17, 21, 22, 24, 28, 29, 33, 37, 38, 44, 45 |
| 3 | `columns` | ✅ | s20, 25, 27, 30, 39, 47 |
| 4 | `title-rows` | ✅ | s3, 15, 19, 31 (section-break pattern = 1–2 rows + bg-B; also the single-statement slide) |
| 5 | `full-screen` | — | s10 |
| 6 | `code-steps` | ✅ | s14, 42 |
| 7 | `row-groups` | ✅ (per group) | s34, 35, 41 |

**Statement vs structure:** `title-rows` is for lines the audience *feels*
(section breaks, punchlines, single statements — big, centered, minimal).
`row-groups` is for content the audience *reads/scans* (grouped detail lines,
specs, environment dumps — clustered, styled, hierarchical). If a slide needs
both a statement and structured detail, that's two slides.

**Per-layout content schemas:**

```jsonc
// 1. BIO — name + list + image + QR (usually slide 2; fed by deck meta)
{ "layout": "bio",
  "content": { "name": "JF René",
               "items": ["Tech Advisor", "Former CTO", "Builder"],
               "image": "jf-avatar.png",
               "qr": "qr-linkedin.png" } }

// 2. SINGLE IMAGE — exactly one image
{ "layout": "single-image",
  "content": { "image": "vram-distribution.png",
               "reveal": "all | step" } }        // step = image appears on keypress

// 3. COLUMNS — 1..N columns; each column carries EITHER an image OR a list;
//    both variants support optional title; images also optional subtext
{ "layout": "columns",
  "content": {
    "columns": [
      { "title": "Local",            // optional
        "content": { "type": "list", "items": ["Models", "Concurrency"] } },
      { "title": "Cloud",
        "content": { "type": "list", "items": ["Black box", "Slow"] } },
      { "content": { "type": "image", "image": "rtx-5090.png",
                     "title": "RTX 5090",          // optional over-title
                     "subtext": "32GB VRAM · Dense + fast" } }  // optional
    ],
    "reveal": "all | step" } }

// 4. TITLE ROWS — 1..N big centered title lines (section-break pattern)
{ "layout": "title-rows",
  "content": { "rows": ["I left my CTO role", "…to explore AI full-time"],
               "reveal": "all | step" } }         // step typical for breaks

// 5. FULL-SCREEN — full-bleed image, takes the slide title as overlay
{ "layout": "full-screen",
  "content": { "image": "rtx-5090.png" } }        // slide.title rendered over it

// 6. CODE STEPS — N dynamic text/code chunks
{ "layout": "code-steps",
  "content": { "chunks": ["chunk one", "chunk two", "chunk three"],
               "reveal": "all | step" } }

// 7. ROW-GROUPS — lines grouped into visual groups; tight spacing inside a
//    group, bigger gap between groups; whole stack centered on page; no boxes
{ "layout": "row-groups",
  "content": {
    "groups": [
      { "lines": [ { "style": "code",   "text": "bash · read · write · edit" },
                   { "style": "subtle", "text": "all it needs to code" } ] },
      { "lines": [ { "style": "code",   "text": "==open==" },
                   { "style": "subtle", "text": "changes your entire OS experience" } ] }
    ],
    "reveal": "all | step" } }                    // step = per GROUP
    // line style: "title" | "text" | "subtle" | "code"

```

**Rules derived from dictation:**
- ✅ **Dynamic count = array with minItems** — never a counter field, never a boolean.
- ✅ **Optional parts = optional fields** — absence means absent; no `has_x` flags.
- ✅ **`reveal` lives INSIDE the layout's content**, not at slide root — it's a
  property of how that layout's elements behave. Values: `"all"` (default,
  static) | `"step"` (keypress reveals next element/group). Present only on
  layouts with repeating elements (single-image, columns, title-rows,
  code-steps, row-groups).
- ✅ **Highlight markup is inline in any text field** (see §5.4) — no separate
  highlight list/field anywhere.
- ✅ **Outliers get a new PROPERTY, not a new layout** — if a slide needs
  something the 8 layouts can't express, extend the closest layout's renderer
  + generic CSS + its reference doc. No freeform layout exists.

**Theme:** constant across talks (squid logo, colors/fonts/gradients from
`engine/build/design-system.md`). Persistent elements every slide:
bottom-right mark + slide number (+ demo arrow when the slide has demos).
Background variants A/B/C (B typical for section breaks).

### 3.2 Template deck ⏳ BUILD PENDING
`engine/template-deck/` becomes a *working, self-documenting* deck (not a
frozen copy of a finished talk):
- Slide 1: logo + "Title goes here"
- Slides 2+: one visible rendered example per layout (all 9 from §3.1), labeled.
Starting a new talk = copy template, delete examples, keep chrome.

### 3.3 Two-phase slide build ✅
```
phase 1 — deterministic: layout script generates standard reveal.js structure
           from JSON content (theme, fragments, footer, px-not-vw rules)
phase 2 — AI pass: reads generated HTML + the slide's ai_notes field, applies
           the expressive/weird bits, writes final slide HTML
```
Slide with no ai_notes → phase 2 skipped. Rebuild re-runs both phases.

---

## 4. Skills

Seven skills. Each is self-contained: own SKILL.md + own script. All scripts
import the shared lib (`engine/lib/`) for JSON access and schema validation.
Pattern matches existing skills (sprite-gen, os-vision, chat-analytics).

**Workspace model:** any skill runs at any time; each owns one concern and
touches only its part of the artifacts. Suggested order for a NEW talk
(suggestion, not constraint): draft → notes → slides → demos → assets → deck.

### 4.0 Shared Library ✅

```
engine/lib/
├── talk_json.py          ← open/validate/save talk.json against schema
│                           ALL skill scripts import this. No skill writes
│                           JSON raw. Validate-after-write is enforced here.
├── layouts/              ← one renderer per layout (deck-builder imports)
│   ├── title.py
│   ├── bio.py
│   ├── single_image.py
│   ├── columns.py
│   ├── title_rows.py
│   ├── full_screen.py
│   ├── code_steps.py
│   └── row_groups.py
└── assets/               ← asset operations (assets skill imports)
    ├── generate.py
    ├── modify.py         ← seamless-bg (elliptical alpha), resize
    └── assign.py
```

`talk_json.py` responsibilities:
- Load talk.json, validate against `engine/schema/talk.schema.json`
- Save with re-validation (rejects broken writes)
- Slide CRUD helpers (get by id, insert, remove, reorder)
- Demo/notes/assets field accessors
- Marker validation (unknown `[x|color]` → loud error)

### 4.1 Draft skill ✅

```
skills/draft/
├── SKILL.md              ← when to invoke, procedure, rules, advisor prompts
└── scripts/
    └── draft.py          ← CLI: init | show (locking is AI-driven, see SKILL.md §3)
```

Creates/grows the draft: beats + notes. Where a talk is born. Output: the
draft artifact (draft.md).

**Two modes:**

1. **Editor mode** — you dictate beats, it records them. Fast, no commentary.
   `add-beat`, `move`, `remove`, `show`.

2. **Advisor mode** (`advise` subcommand + SKILL.md judgment layer) — the
   thinking partner for story shaping. At the right moments, asks the questions
   that find the story:
   - "What's the ONE sentence they should remember leaving?"
   - "What did they believe before? What should they believe after?"
   - "Which beat is the turning point? Does it land?"
   - "Read beat N aloud — where did you stumble?"
   - "You have X beats for Y min — which two merge?"
   - "Opening too slow? Beat 1 should hook, not explain."
   - "No clear climax — where's the wow?"
   - "This beat doesn't serve the one-sentence goal. Cut it or justify."

**Structure checks (automated in `advise`):**
- Beat count vs. time slot (pace warning)
- Opening hook check (beat 1 length/impact)
- Climax detection (is there a peak?)
- Ending strength (last beat ≈ one-sentence goal?)
- Belief-change arc (does the sequence actually move the audience?)

**Forward annotations:** each beat gets a type tag that shapes downstream skills:
- `story` — talk only, probably no slide
- `claim` — needs proof → candidate for demos skill
- `transition` — section break (title-rows layout)

These tags are read by the slide skill (which beats become slides) and the
demos skill (which claims need proof). The draft shapes everything downstream.

### 4.2 Notes skill ✅

```
skills/notes/
├── SKILL.md
└── scripts/
    └── notes.py          ← CLI: add | edit | remove | show
```

Straightforward: create notes from the draft, edit, add. The speech layer —
the talk must sound right spoken aloud. Plain text, no markup.

### 4.3 Slide skill ✅

```
skills/slide/
├── SKILL.md
└── scripts/
    └── slide.py          ← CLI: add | remove | move | set-layout | set-content | show
```

Per slide: pick the **layout**, then fill the **content structure exclusive to
that layout**. Knows the text markup vocabulary (§5.4) — applies `==gold==`,
`[word|color]`, `` `code` `` markers when instructed. Validates content shape
against the selected layout's schema.

### 4.4 Demos skill ✅

```
skills/demos/
├── SKILL.md
└── scripts/
    └── demos.py          ← CLI: add-demo | add-prompt | test <slide> <demo> [prompt] | show
```

Add demos to slides, add prompts to them, **test them** (fire a prompt, watch
it run). Conventions: 2–5 word demo names; verbatim prompts in execution
order; prompts that go together share a demo; executable-style prompt wording
(§5.2); empty prompts for manual beats. **Never modifies prompt text after
creation** (verbatim rule).

### 4.5 Assets skill ✅

```
skills/assets/
├── SKILL.md
└── scripts/
    └── assets.py         ← CLI: generate | modify | assign | resize | list
```

Three verbs:
- **Generate** an asset (diagram, QR code, screenshot, montage…)
  Reference pipeline: sprite-gen pattern (construct prompt → send → poll →
  download → inspect → save with naming convention)
- **Modify** an asset (seamless-bg elliptical alpha gradient, recolor, crop,
  resize) — reference recipe: `~/memory/techniques.md` "Gradient Seamless
  Graph Integration"
- **Assign** an asset to a slide (record ref in the JSON `assets` field)

Enforces the asset naming convention (§5.1).

### 4.6 Deck builder skill ✅

```
skills/deck-builder/
├── SKILL.md
└── scripts/
    └── build.py          ← CLI: build [--slide N] | validate | preview
```

The compiler. Reads talk JSON → generates Reveal.js deck from template,
applies design system, embeds speaker notes, wires fragments, converts text
markers → spans (§5.4), copies assets into `deck/`. Two-phase build (§3.3).
Key property: **rebuild whole deck OR a single slide, at any moment.**
Output always disposable. Pre-flight check: all slides have notes? all demo
paths exist? images present?

### 4.7 Live-run skill ✅

```
skills/live-run/
├── SKILL.md
└── scripts/
    └── live.py           ← CLI: serve | stop | status | current-slide
```

- `serve` / `stop` / `status` — wraps the existing serve-talk.sh / stop-talk.sh / talk-status.sh
- `current-slide` — locate deck window (os-vision find) → screenshot → read
  slide number (bottom-right) → look up talk.json → return slide object
  (title, demos, notes). Vision-based; CDP upgrade later if needed.

During the talk: "help me" / "what am I demoing?" → `current-slide` → punchy
readback (§6). "Trigger the demo" → fire current demo's prompt 1. "Next" →
next prompt, then next demo.

---

## 5. Conventions

### 5.1 Asset naming ⏳ details TBD
Observed pattern from Mirego: `<name>.png` + `<name>-bg.png` (background-blend
variant). Full convention to be dictated.

### 5.2 Demo prompt style ✅
Prompts are **instructions to the AI, written to be executed**:
- AI prompt → verbatim text as rehearsed
- CLI command → `open a new terminal window and run this command in it: <cmd>`
  (follow-ups: `in the same terminal window, run: <cmd>`)
- Browser action → `open a browser and go to <url>`
- File/code → exact path + location (`open ~/src/.../os.go in VS Code at line 29`)
No bare shell fragments, no invented targets, no "maximized/front window"
decorations unless explicitly wanted.

### 5.3 Demo keywords ✅
2–5 words, comprehensive enough to scan the whole talk's rhythm at a glance
(e.g. "Analyze session token distribution", "Generate cat picture gallery").

### 5.4 Text markup (highlight + colors + code) ✅
Inline markers inside ANY text field of ANY layout. No separate highlight
list/field — styling travels with the words. The deck builder is the only
skill that converts markers → HTML spans; one global CSS block renders them.

| Marker | Renders as | Color |
|--------|-----------|-------|
| `[word\|gold]` | gold span (unified syntax, same as other colors) | `#f0c040` |
| `[word\|color]` | named palette color | gold / orange / green / red / dim |
| `` `word` `` | code styling (mono font + code color) | `#f0c040` mono |

Rules:
- One marker per span, no nesting. Keep it simple.
- **Unified syntax:** all colors use `[word|color]`. No aliases.
- Unknown/misspelled marker (`[x|göld]`) → builder fails loudly at build time.
- **Demos skill never touches prompt text** — markers inside a prompt would
  corrupt it. Prompts are verbatim, always.
- Notes/draft are plain speech — no markup.

Palette (from design system): cream `#f4e8e0` (default), gold `#f0c040`,
orange `#f08912`, green `#40d880`, red `#e04050`, dim `#a89aa2`.

---

## 6. Live Protocol ✅

At presentation start:
1. `./engine/scripts/serve-talk.sh <talk> [port]` — daemonized server
   (PID file `/tmp/serve-deck-<talk>.pid`, log `/tmp/serve-deck-<talk>.log`).
   THE ONLY way to start/stop — never run `server.py` directly, never
   foreground (an AI tool call would hang until the server dies).
2. `chromium --app=http://localhost:<port>` — clean app window, no chrome.
3. Load the **os-vision** skill — screenshot the presentation window to read
   the current slide number/title.

During the talk ("help me" / "what am I demoing?"):
1. Screenshot the deck window → read slide number (bottom-right).
2. Read the slide object from talk JSON → demos + notes.
3. Reply format: punchy — "You're on **Slide N — Title**. Demo:" + bullet
   steps (short phrases) + one-liner joke in italics. Never fabricate; if no
   demo exists, say so.

"Trigger the demo" → fire the current demo's prompt 1. "Next" → next prompt,
then next demo. Prompts execute per §5.2 (AI prompt, terminal, browser…).

---

---

## 8. Repo Structure ✅

```
presentations/
├── README.md                    ← 1-pager: what/where/serve (human map)
├── docs/
│   └── design.md                ← this document (the spine)
├── engine/
│   ├── scripts/
│   │   ├── server.py            ← deck HTTP server (internal, not run directly)
│   │   ├── serve-talk.sh        ← start (daemonized, PID file, log)
│   │   ├── stop-talk.sh         ← stop
│   │   └── talk-status.sh       ← status + HTTP probe
│   ├── lib/                     ← shared library (all skill scripts import)
│   │   ├── talk_json.py         ← open/validate/save talk.json (~80 lines)
│   │   ├── layouts/             ← one renderer per layout (~50–100 lines each)
│   │   │   ├── title.py
│   │   │   ├── bio.py
│   │   │   ├── single_image.py
│   │   │   ├── columns.py
│   │   │   ├── title_rows.py
│   │   │   ├── full_screen.py
│   │   │   ├── code_steps.py
│   │   │   └── row_groups.py
│   │   └── assets/              ← asset operations
│   │       ├── generate.py
│   │       ├── modify.py        ← seamless-bg, resize
│   │       └── assign.py
│   ├── schema/
│   │   └── talk.schema.json     ← JSON Schema (strict where locked, loose where TBD)
│   ├── build/                   ← design system + layout knowledge (MDs)
│   │   ├── design-system.md
│   │   ├── deck-layout-knowledge.md
│   │   └── deck-strategy.md     ← (to be split: generic stays, Mirego-specific moves out)
│   └── template-deck/           ← self-documenting working deck (⏳ rebuild pending)
│       ├── index.html
│       ├── css/style.css
│       └── images/
├── skills/                      ← 7 skills, each self-contained
│   ├── draft/
│   │   ├── SKILL.md
│   │   └── scripts/draft.py
│   ├── notes/
│   │   ├── SKILL.md
│   │   └── scripts/notes.py
│   ├── slide/
│   │   ├── SKILL.md
│   │   └── scripts/slide.py
│   ├── demos/
│   │   ├── SKILL.md
│   │   └── scripts/demos.py
│   ├── assets/
│   │   ├── SKILL.md
│   │   └── scripts/assets.py
│   ├── deck-builder/
│   │   ├── SKILL.md
│   │   └── scripts/build.py
│   └── live-run/
│       ├── SKILL.md
│       └── scripts/live.py
└── talks/
    ├── mirego/                  ← converted reference talk
    │   ├── draft.md
    │   ├── talk.json
    │   ├── assets/
    │   └── deck/                ← nested git repo → GitHub Pages
    ├── mcgill/                  ← new talk skeleton
    └── terra-agentica/          ← new talk skeleton
```

**Line budget (keeps it from bloating):**
- `talk_json.py`: ~80 lines
- 9 layout renderers × ~80 avg: ~720 lines
- 3 asset files × ~60 avg: ~180 lines
- 7 skill scripts × ~80 avg: ~560 lines
- **Total engine+skills: ~1500 lines** across ~20 small files.
  No single file exceeds ~100 lines. Each readable in one sitting.

---

## 9. Kit Build Order ✅

The order in which we build the kit itself (not the per-talk workflow):

1. **Schema** (`engine/schema/talk.schema.json`) — ✅ DONE
2. **Shared lib** (`engine/lib/talk_json.py`) — ✅ DONE
3. **Skill scripts** (all 7 CLIs) — ✅ DONE
4. **Mirego backport** (full 47-slide talk.json via scripts) — ✅ DONE (2026-11-21,
   rebuilt twice; second pass fixed layouts/colors/weights. See
   `docs/engine-bugs-and-gaps.md` for the bugs this exposed and their fixes.)
5. **Layout renderers** (`engine/lib/layouts/*.py`) — 🚧 FIRST PASS DONE
   (2026-11-21: all 9 layouts render real structure; iterate visually against
   `talks/mirego/deck/index.html.orig` for pixel closeness — see
   `docs/engine-bugs-and-gaps.md` B7/L2).
6. **Template deck rebuild** (self-documenting working deck from §3.2)
7. **SKILL.md files** (the judgment layer for each skill) — write once the
   scripts are proven stable.
8. **deck-strategy.md split** + Mirego-specific content moves to talks/mirego/
9. **McGill starts** — uses the kit while the kit finishes (just-in-time).

Rule: each step is proven before the next starts. No step is "done" until
its output passes validation / renders correctly / runs without error.

---

## 7. Open Questions ⏳

1. ~~**Draft format:** draft.md (glanceable) vs draft.json?~~ — ✅ RESOLVED: draft.md, working document (not source of truth). Per-beat: keyword + type tag + visual lines + notes bullets. Boundary: draft = story shaping pre-lock; talk.json = authoritative post-lock.
2. **`notes` field shape:** list of lines vs single string? (Mirego notes.md
   is bulleted → leaning list.)
3. **`bg` variant:** explicit per-slide field (`"bg": "B"`), or derived
   (section-break/title-rows → B automatically)?
4. **Bio/final slides:** pulled from deck `meta` automatically on slides
   1–2/last, or written inline like everything else?
5. **Asset naming convention** full spec (§5.1) — hint from dictation:
   `slide.asset` pattern + `-bg` suffix for seamless variants.
6. **Live-run skill:** own skill (§4.7) or folded into deck builder?
   `current-slide` = locate window → get slide number (screenshot/vision,
   CDP as later upgrade) → JSON lookup → return slide object.
7. **Mirego conversion:** convert the finished Mirego talk into talk.json as
   the schema's reference test case — when?
8. **Template deck build** (§3.2) — approved, not built.
9. **deck-strategy.md split:** Mirego-specific batch table moves to
   talks/mirego/; generic build rules stay in engine/build/.
10. **Schema file** (`engine/schema/talk.schema.json`) — ✅ DONE. Written and
    tested. Next: Mirego conversion as reference test case.
11. **Asset reference models:** uploaded reference images per talk
    (`assets/references/`) used as style anchors when generating new assets.
    Extension to `assets/lib/generate.py`. Build when needed (McGill/Terra).
