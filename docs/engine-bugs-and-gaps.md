# Engine bugs & limitations — found while rebuilding Mirego talk.json (2026-11-21)

Status legend: ✅ fixed this pass · ⚠️ known gap, needs a decision · 📋 documented workaround

## Fixed (2026-11-21)

### B7 — layout renderers were missing entirely ✅
`engine/lib/layouts/` was empty, so `build.py` fell back to a title-only stub —
the built deck was 47 white centered titles with no body, no colors, no footer.
**Fix:** wrote the renderer layer:
- `engine/lib/layouts/_common.py` — marker→HTML conversion (`==gold==`,
  `[word|color]`, `` `code` ``), section/footer/notes helpers
- `engine/lib/layouts/render.py` — one `render_<layout>()` per layout (all 9):
  real structure (cols/weights, code-steps as stacked fragment `<pre>` blocks,
  row-groups, section-break rows with gold fragment, full-screen overlay,
  (removed layout; was freeform incl. QR row + logo/headline opening)
- `build.py` now loads `render.py`, dispatches by layout, generates
  `deck/css/style.css` (template base minus the old per-slide #sN tweaks +
  generated layout rules), and Reveal.js init matches the original deck
  (1920×1080, notes plugin, no controls/progress).
Verified: 47 sections all have body + footer; 36 unique image refs all exist;
30 gold / 12 dim spans / 47 code tags / 29 fragments rendered.

### B1 — `slide.py _parse_col` crashed on commas inside values ✅
`spec.split(",")` split every comma, so `items=a, b|c` died with
`ValueError: dictionary update sequence element #N has length 1`.
**Fix:** spec syntax is now `key=value;key=value` (keys separated by `;`, value =
everything after the FIRST `=`). Commas and extra `=` in values are safe.
Old `,`-separated specs no longer parse — all call sites updated (only the
rebuild script used them).

### B2 — same parser ate the first `=` of gold markers ✅
`p.split("=", 1)` on `items==~200== tok/s` produced value `=~200== tok/s`
→ unmatched-marker validation errors on slides 27/30/46.
**Fix:** consequence of B1 — value is now taken verbatim after the first `=`.
Verified: `--col "type=list;items==~200== tok/s"` stores `==~200== tok/s` intact.

### B3 — unknown args silently ignored (the one that scared you) ✅
All layout flags were registered on every subcommand and `_build_content`
simply never read the irrelevant ones. A stray `--chunk` on a `columns` slide
vanished without error → 13 slides got shifted ids during the rebuild and had
to be deleted/re-added.
**Fix:** `_check_args()` in slide.py rejects any content arg that doesn't
belong to the chosen layout (exit 2, lists allowed args). Per-layout allow-list
lives in `_LAYOUT_ARGS`. `add` and `set-layout` both enforce it.

### B4 — no way to create a talk from the CLI ✅
Empty `talk.json` had to be seeded via python (`tj.new_talk`).
**Fix:** new `slide.py init --talk DIR --title "..."` subcommand. Refuses to
overwrite an existing talk.json.

### B5 — asset ref convention drift ✅
Deck HTML uses `images/x.png`; I assigned `assets/images/x.png`; `build.py
validate` expects refs relative to `<talk>/assets/`. Plus 4 `?v=N`
cache-buster filenames don't exist on disk.
**Fix:** `talk_json.assign_asset()` now normalizes: strips anything up to and
including `/assets/` (or a leading `assets/`) and dedupes. Callers can pass
deck-style or talk-style refs and get the canonical form. `?v=N` stripping
stays manual (done once for Mirego) — see L3.

### B6 — columns had no width control ✅
The real deck uses non-uniform column widths (s25: flex 4 : 1.5; s36: fixed
left + fluid right). Schema only allowed equal-width columns.
**Fix:** schema `column` gains optional `weight` (number > 0); `slide.py`
gains repeatable `--weight N` applied positionally to the `--col` list
(count mismatch → error). Renderers must map weight → CSS flex.

## Known gaps (need a decision before next kit-build step)

### L1 — `build.py build` clobbers the hand-authored deck ⚠️ (source recovered)
`cmd_build` writes `talks/<name>/deck/index.html`, which is exactly where the
original Mirego reveal.js deck lives (gitignored). Running `build` once during
testing replaced it with a 47-slide stub. **Recovered:** the original was
restored from `~/Documents/squid-os-mirego/deck/index.html` and saved as
`talks/mirego/deck/index.html.orig` — this is now the ground-truth source for
visual comparison ("is the talk.json close to what the slide looks like?").
**Decision needed:** build output should go elsewhere (e.g.
`talks/<name>/out/`) and `deck/` stays sacred source.
One-line fix in `cmd_build` (`deck_dir = talk_dir / "out"`).

### L2 — layout renderers: first pass done, iterating on geometry 📋
`engine/lib/layouts/render.py` renders all 9 layouts with real structure.
Verified by CODE comparison of built HTML vs `talks/mirego/deck/index.html.orig`
(element counts per slide: imgs/pre/ul/li/cols/frags/gold), not by eyeballing.
Fixed this pass:
- code-steps → single `<pre><code>` panel with per-chunk fragment spans; a
  leading `## header` line renders bold-gold and groups its bullets (s32)
- columns → left-aligned content (matches deck `.l3`), flex weights honored,
  new `code` column type for verbatim panels (s36 YAML), image cols can carry
  spec sub-lists (s30 GPUs)
- row-groups → uniform text size (40px); dim prefixes render at 0.72em, gold
  accents via markers (s34/s35)
- section-breaks → stacked block rows, second row gold fragment (s3/15/19/31)
- opening (s1) → logo sized by width (wide banner), centered headline
- footer ▶ play icon now auto-shown on demo slides — matches orig exactly
Remaining known gaps (structural diffs vs orig): some slides use a different
but valid structure (e.g. s4 agenda as list vs orig's `<p>`; s25 stats as one
list vs orig's two). Fragment COUNTS differ where orig reveals finer-grained
elements; we reveal at chunk/column granularity. Iterate visually against the
orig when pixel-faithfulness matters.

### L3 — `?v=N` cache-buster suffixes 📋
4 image refs in the deck carry `?v=2/3/4` version suffixes; the files on disk
don't. Stripped manually during rebuild. If the deck ever regenerates those
names, `build.py validate` will catch it (missing-file check) — acceptable.

### L4 — fragment granularity collapses to slide-level `reveal` 📋
Schema supports `reveal: all|step` per slide only. The deck has per-element
fragments (s14: 4 fragments incl. a tool-result line; s42: 7 env-block
triggers). Workaround used: split content into more chunks/groups so each
step ≈ one fragment, and describe exact reveal behavior in `ai_notes`
(slides 14, 32, 42, 25, 36). If pixel-faithful reveals matter, the schema
needs per-item reveal flags.

### L5 — `bio`/`title` layouts can't carry bullets 📋
Slide 1 (opening) has logo + title + 3 intro bullets in the deck. `title`
content schema is `{title}` only. Workaround: bullets live in speaker notes
(they're spoken, not shown — verified against deck HTML: s1 body is just
logo + h2). Fine as-is; noted so nobody "fixes" it later.

### L6 — `demos.py test` still spawns things directly 📋
Agreed design (see HANDOFF): split into `check` (safe validation) and `run`
(prints the prompt for the AI to execute — the script must never spawn
terminals/browsers itself). Not done yet; separate task.

### L7 — marker vocabulary vs deck classes 📋
Deck uses `.dim` spans (`@tool:`/`@skill:` prefixes) and `.gold` code. Both
map cleanly to our `[word|dim]` / `==word==` / `` `code` `` markers (VALID_COLORS
includes dim/gold). No gap — recorded because the mapping was implicit until
now. Slides 34/35/36/40 use it.

## Verification run (after fixes)
- `slide.py init/add/set-layout` exercised on a scratch talk (/tmp/testtalk):
  commas-in-values ✓, `==` at value start ✓, weights stored ✓,
  unknown-arg rejection exit 2 ✓, init-refuses-existing ✓
- `build.py validate` on Mirego: `✓ Valid: 47 slides, markers OK, assets OK`
- Marker count: gold `==` on 25/27/30/41/46, `[x|gold]` kickers on 25/3/15/19/31,
  `[x|dim]` prefixes on 34/35/36/40, backtick code on 32/34/35/36

## Full fidelity audit vs original deck (index.html.orig, 2026-11-21)
Automated three-way check of every slide: visible text tokens, color spans
(gold/dim), and images — deck vs talk.json. Result: **0 slides with gaps.**
Gaps found and fixed during this audit pass:
- s23: gold punchline line was missing from content (slide had empty
  content + only ai_notes) → now 3 lines, last one `==gold==`
- s41: content had lost the gold half ("Your harness, ==woven into the OS==")
  → restored via `set-layout`
- s36: trader YAML memory block was truncated (missing `instructions:` +
  "Remember risk limits…" line) → restored verbatim
- s47: QR labels (Squid-OS / Rig-Stack / Connect with me) were only in
  ai_notes → now structured `qrs: [{image, label}×3]`
Weights default: unspecified `--weight` = equal size (schema: weight optional,
renderers treat missing as flex 1). Only s25 (4 : 1.5) and s36 (1 : 1.4)
carry explicit weights; all other columns render equal-width, matching the
deck's default `flex: 1`.
