---
name: icon-pack
description: Plans, generates, and curates the presentation icon pack — a versioned family of alpha-background icons in the squid visual language, stored in engine/icons/ and consumed by all talks. Sizes the pack from a talk's actual vocabulary, locks the family via spec.md + existing-icon references, generates in batches via the assets skill's image_gen.py, and cures outliers between batches. Use when a talk needs icons that don't exist yet, or to grow the pack.
allowed-tools: bash read_file edit_file inspect_media open
---

## Overview
The icon pack is a design-system artifact, not a slide asset: born once in engine/icons/, reused across every talk. The skill plans the pack from a talk's real vocabulary (scans slides/draft for @tool:/@skill:/@agent: mentions and recurring concepts, proposes the list, user trims), enforces the family contract in spec.md (grid, gradient stops by hex, form language derived from the squid mark, alpha background, naming), generates in batches of 3-5 per ChatGPT conversation using the ASSETS SKILL's image_gen.py (no duplicated plumbing) with 2-3 existing pack icons uploaded as family references, and curates between batches — outliers get regenerated before the next batch starts. Consumption is pull-based: the assets skill checks engine/icons/icons/ first; an existing icon is registered as 'provided' for the talk, only missing icons trigger generation here.

## Variables
- `<skill-folder>` — directory containing this SKILL.md
- `<assets-skill-folder>` — the assets skill folder (sibling: <working-dir>/.squid-os/skills/assets); its scripts/image_gen.py is the generation engine this skill drives
- `<working-dir>` — active working directory and project root for the current session (the presentations repo)

## Instructions
### 1. Plan the pack from the talk's vocabulary

The pack is sized to what the talk ACTUALLY uses, not a generic mega-set:
1. Scan the talk (talk.json slides + draft.md beats) for capability mentions: `@tool:*`, `@skill:*`, `@agent:*` — and recurring concepts that get named repeatedly (terminal, browser, git, camera, plan…)
2. Propose the icon list as a table: concept | where it appears (slides) | exists in pack? (check engine/icons/icons/)
3. User trims/approves. Only MISSING icons get generated; existing ones are reused as-is
4. Record the approved list at the top of spec.md's "Pack inventory" section (the pack's manifest grows over time)

### 2. The family contract (spec.md)

`<skill-folder>/spec.md` is THE contract — defined once before batch 1, corrected by the user, then sacred:
- Canvas/grid: 512×512, subject centered, ~10% margin, nothing touching edges
- Gradient: gold #f0c040 → orange #f08912, top-left light source, soft highlight blob upper-left (the squid mark's exact shading logic)
- Form language: smooth rounded forms, no sharp corners, gentle dark-plum (#2a1f28) details/eyes, subtle inner shadow on undersides
- Background: ALWAYS alpha (transparent)
- Naming: <concept>.png, kebab-case, lowercase
- Pack inventory: the running manifest of every icon in the pack

Every generation prompt weaves the relevant spec.md sections verbatim. If the user changes the visual direction, spec.md changes FIRST, then icons regenerate — never the other way around.

### 3. Generate in batches (family lock-in)

Drive the ASSETS SKILL's engine — never duplicate its plumbing:
```
IMG=<assets-skill-folder>/scripts/image_gen.py
python3 $IMG new-chat                      # fresh conversation per BATCH
python3 $IMG upload --file <existing pack icon 1>    # 2-3 FAMILY REFS (the pack is its own reference)
python3 $IMG upload --file <existing pack icon 2>
python3 $IMG send --prompt "<prompts/pack.md template: subject + spec.md contract + 'match the attached family exactly'>"
python3 $IMG wait --timeout 120 --expected-srcs 1
python3 $IMG download --output engine/icons/icons/<concept>.png
# repeat per icon IN THE SAME conversation (batch = 3-5 icons max)
```
Rules:
- **Batch size 3-5** — style drifts past that; start a new conversation per batch
- **First batch sets the family** — curate it hardest; it becomes the reference for everything after
- Later batches upload 2-3 EXISTING PACK ICONS as refs (plus the squid mark if form language needs anchoring)
- One icon per send — one subject, one image, no multi-icon grids
- Prereqs same as assets skill: browser-use harness running, ChatGPT logged in (see assets references/generate.md §0)

### 4. Curation between batches (non-negotiable)

After EACH batch, before the next starts:
1. Lay all new icons side by side (montage or grid via inspect_media)
2. Check against spec.md: same visual weight? same gradient angle/stops? same margin? same form language? any hallucinated text or extra elements?
3. Outliers → regenerate NOW (same conversation while style is fresh), re-check
4. Only curated icons join the pack — engine/icons/icons/ is the trusted library
5. Update spec.md's Pack inventory with the new entries

### 5. Consumption (pull-based, via the assets skill)

When a slide needs an icon, the ASSETS SKILL checks engine/icons/icons/ FIRST:
- Exists → register it for the talk as type `provided` (file path points into engine/icons/icons/ or gets copied to the talk's assets/images/) — done, no generation
- Missing → invoke THIS skill to plan+generate+curate it, then the assets skill registers it
Slides reference icons by asset id like any other image — no slide-side changes.

## Rules
- The pack is a design-system artifact (engine/icons/) — born once, reused by all talks; never generated into a talk folder directly
- Pack size comes from the talk's actual vocabulary (@tool:/@skill:/@agent: mentions + recurring concepts) — user approves the list before any generation
- spec.md is sacred after batch 1: visual direction changes go into spec.md FIRST, then regenerate — never ad-hoc prompt drift
- Batches of 3-5 per conversation; one icon per send; no multi-icon grids
- Every batch uploads 2-3 existing pack icons as family references (first batch: squid mark anchor)
- Curation happens BETWEEN batches — outliers regenerated before the next batch; only curated icons join engine/icons/icons/
- Alpha background always; palette locked to spec.md (gold/orange gradient, plum details) — no off-palette hues
- Generation drives <assets-skill-folder>/scripts/image_gen.py — never copy or fork that script
- Existing pack icons are consumed via the assets skill as type 'provided' — pull-based, no duplication
- Pack inventory in spec.md is updated after every curated batch

## Output Format
```
## 🎨 Icon Pack Report

**Talk:** <name | 'pack growth'> · **Batch:** <n> (<k> icons)
**Pack total:** <N> icons in engine/icons/icons/

### Planned (from talk vocabulary)
| Concept | Seen in | Status |
|---------|---------|--------|
| bash | s34, s40 | ✅ in pack / 🆕 generated / ⏭️ skipped |

### Batch result
- Generated: <list>
- Curated out (regenerated): <list + why>
- Spec drift detected: none | <what changed>

### Inventory update
- Added to spec.md: <new entries>

### Next
1. <next batch / 'pack complete for this talk'>
```

## Examples
**User:** "Mirego needs its tool icons"

**Agent:**
1. Scans talk.json: finds @tool:bash/read/write/edit/open, @skill:os-vision, chat-analytics, qr-code… → proposes 9 icons, checks engine/icons/icons/ (empty — first pack)
2. User approves 7 (drops two one-off mentions)
3. Batch 1 (4 icons: bash, read, write, edit): new-chat → upload squid mark → send per icon with pack.md + spec.md → download each
4. Curation: 'write' came back with a sharp corner + wrong gradient angle → regenerated in same conversation
5. Batch 2 (3 icons: open, browser, terminal): uploads bash+read as family refs → generate → curate ✅
6. Updates spec.md inventory: 7 icons. Reports.

**User:** "McGill needs a git icon"

**Agent:**
1. Not in pack → plan: single-icon batch
2. new-chat → upload 2 existing pack icons (family refs) → send git prompt with spec contract
3. Curate against family ✅ → joins engine/icons/icons/
4. Assets skill registers it for McGill as 'provided'. Done.

## Resources

### References
| File | Description |
|---|---|
| `prompts/pack.md` | Icon pack prompt template: family-match language, full style contract inline, one-subject rule, curation reminders. |
| `spec.md` | THE icon family contract: canvas/grid, gradient stops, form language, palette lock, naming, pack inventory manifest. |
