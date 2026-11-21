# HANDOFF — Mirego talk.json backport (REDO REQUIRED)

## Status: talk.json EXISTS but is UNTRUSTED. Redo it.

A `talks/mirego/talk.json` was generated (48 slides, 29 demos, 124 notes),
but it was built by a **one-off in-memory Python script that bypassed the
skill CLIs**. Two serious problems:

### Problem 1 — Layouts were GUESSED, not read from the deck
The backport used a hand-typed `LAYOUT_MAP = {1:'title', 2:'bio', ...}` dict
based on eyeball analysis. It did **NOT** parse `deck/index.html`, which has
the ground-truth layout class on every `<section>`:
```html
<section class="l1 bg-c" id="s1">   ← l1, l2, l3, l4, section-break
```
So the layout assignments in the current talk.json are **assumptions, not
facts**. Some are wrong. Treat all of them as untrusted.

Class → our-layout mapping (from the real deck):
- `l1` → usually single-image, BUT also used for text-only slides (ambiguous)
- `l2` → row-groups or code-steps (centered text) — disambiguate by content
- `l3` → columns
- `l4` → full-screen
- `section-break` → title-rows

### Problem 2 — Content is PLACEHOLDER-level, and highlights were DROPPED
- `row-groups` / `code-steps` / `columns` content was filled with the slide
  TITLE as a single line/chunk — NOT the real multi-line content.
- **Highlight markers (`==gold==`, `[word|color]`) are ABSENT.** The original
  emphasis lives only as `<span class="gold">X</span>` inside
  `deck/index.html`. The backport never parsed that back into marker syntax.
  Verified: 0 gold markers, 0 color markers in current talk.json.

### What IS good in the current talk.json
- Demos (29) + verbatim prompts — carried correctly from demo.md + prompts/
- Notes (124 lines) — carried correctly from notes.md
- Assets refs — carried from slides.md image column
- bg variants (A/B/C) — reasonable
- Schema validation passes

---

## THE TASK: redo talk.json PROPERLY

### Rule #1 — Drive it through the skill CLIs, not in-memory
This is the whole point: using the scripts EXERCISES every code path and
catches bugs. Do NOT write another in-memory builder. Use:
```
skills/slide/scripts/slide.py    --talk talks/mirego add/set-layout ...
skills/demos/scripts/demos.py    --talk talks/mirego add-demo/add-prompt ...
skills/notes/scripts/notes.py    --talk talks/mirego add ...
skills/assets/scripts/assets.py  --talk talks/mirego assign ...
```
(Or call the `engine/lib/talk_json.py` functions IF you must batch, but the
preferred proof is the CLI path. At minimum, run `slide.py show` +
`build.py validate` at the end to confirm.)

### Rule #2 — Read layouts + content FROM deck/index.html (ground truth)
Parse each `<section id="sN" class="...">`:
1. Map the class → layout (table above). For ambiguous l1/l2, inspect the
   section's inner HTML (imgs? <pre>? centered text?) to decide.
2. Extract the REAL content: actual bullet text, column items, code chunks,
   row-group lines — not the title.
3. Recover highlights: every `<span class="gold">X</span>` → `==X==` in the
   corresponding text field. Other colored spans → `[X|color]`.
4. Fragments: elements with class "fragment" → set reveal:"step" (or per-element).

### Rule #3 — Custom slides get an AI concept note
For `custom`-layout slides (e.g. s18 multi-diagram), put a CONCEPTUAL
description in `ai_notes` (NOT technical HTML detail): layout intent, column
dimensions, what reveals when, etc. The AI renderer interprets it later.

### Rule #4 — Keep the originals
Do NOT delete slides.md / notes.md / demo.md / prompts/. They stay as the
human-readable source. talk.json is a new artifact alongside them.

---

## After the redo, verify
- `python3 skills/deck-builder/scripts/build.py --talk talks/mirego validate`
- Spot-check 5 slides' JSON against the real deck HTML (layout + content + highlights)
- Confirm highlight markers now present (grep for `==` in talk.json)

## Then (next kit-build steps, §9 of docs/design.md)
5. Layout renderers (engine/lib/layouts/*.py) — start single_image.py
6. Template deck rebuild
7. SKILL.md files
Also pending: fix demos.py `test` → split into `check` (safe validation) +
`run` (PRINTS prompt for the AI to execute — script must NOT spawn terminals/
browsers itself; execution is the AI's job). See chat for the agreed design.

## Key files
- Design doc: docs/design.md (§3 layouts, §4 skills, §9 build order)
- Schema: engine/schema/talk.schema.json (id min=0, slides minItems=0)
- Lib: engine/lib/talk_json.py
- Source data: talks/mirego/{slides,notes,demo}.md + prompts/ + deck/index.html
