---
name: draft
description: Shapes the presentation narrative before slides exist. Creates draft.md from 10min/30min templates, coaches the user through audience/goal/core-message, enforces the 5-beat story arc (Hook→Problem→Solution→Proof→Takeaway), challenges weak beats, suggests demo placements and visual assets, and locks beats to talk.json.
allowed-tools: bash read_file write_file edit_file
---

## Overview
The draft is a **working document** for shaping the presentation story BEFORE slides exist — not a source of truth. The talk JSON (talk.json) is the single source of truth; the draft is scratch space that earns its keep while the story is still moving. It contains meta (audience, goal, core message, demo strategy), a 5-beat story arc guide, and **beats** — each with a type tag, optional visual list, and notes bullets. The AI actively coaches: it challenges beats that don't advance the narrative, flags missing proof, suggests where demos belong, and ensures the story flows. When beats are locked, they become slides in talk.json (notes → speaker notes, visual lines → asset registry entries). Once locked, changes happen in talk.json — the draft beat becomes history, not a live twin.

## Variables
- `<skill-folder>` — directory containing this SKILL.md
- `<working-dir>` — active working directory and project root for the current session

## Beat Structure

Each beat in draft.md follows this shape:

```markdown
## Beat N: <keyword/title phrase>
type: story|claim|question|personal|transition
arc: hook|problem|solution|proof|takeaway
visual:            ← optional; one line per image candidate (max 3)
* <what to show and why>
demo:              ← optional; ONE rough line (max 2): what live proof this beat needs
* <rough idea — e.g. "live timing, cloud vs local">
notes:             ← 2-5 bullets, plain speech → becomes speaker notes
* <thought>
info:              ← optional; context, references, production notes (no max)
* <any context — e.g. "reuse Mirego slide 35", "I will provide raw image">
```

**Demo lines are INTENT, not definition.** The draft says *that* a beat needs live proof and roughly *what*. The demos skill owns everything concrete: demo names (2-5 words), verbatim prompts, execution order, testing. Never write prompt text in the draft — it would fork the single source of truth. Most beats have no demo line; `claim` beats that need live proof get at most 1 (occasionally 2).

**Type tags** (drive downstream skills):

| Tag | Meaning | Downstream effect |
|-----|---------|-------------------|
| `story` | narrative beat | talk only, maybe no slide |
| `claim` | needs proof | demo candidate + visual evidence |
| `question` | rhetorical beat | statement slide (title-rows) — felt, not read |
| `personal` | bio/anecdote | image + short text |
| `transition` | section break | title-rows layout, bg-B (statements → title-rows; structured detail → row-groups) |

Keep the tag set small. If a beat doesn't fit these five, it's `story` or `claim` with different notes — don't proliferate tags for things that don't change what slide/assets skills do.

**Visual lines:** each line = one future image. One line per asset, max 3 per beat. The line IS the seed prompt — the assets skill turns it into a registry entry. Absent → no images, maybe no slide at all.

**Demo lines:** optional, max 1-2 per beat. A rough phrase of what live proof the beat needs ("live timing, cloud vs local"). No prompt text ever — prompts are born and owned by the demos skill (verbatim rule). At lock time the AI hands demo lines to @skill:demos, which shapes them into proper demos (name + verbatim prompts) with the user.

**Notes:** 2-5 bullets max. Each bullet is a THOUGHT, not a sentence they'll read aloud. "Why local AI" is good. "Local AI is great because it's private, fast, and cheap" is a note, not a bullet.

## Instructions
### 1. Initialize

- Ask: what's the talk about? (one sentence)
- Ask: how long? (10min or 30min — default 30min)
- Create `talks/<name>/` if it doesn't exist
- Run: `python3 <skill-folder>/scripts/draft.py --talk talks/<name> init --template <duration>`
- Open draft.md and fill in Meta TOGETHER with the user

### 2. Shape the Story (the important part)

**Meta — non-negotiable before any beats:**
- **Duration:** Total talk length in minutes (e.g. 10, 20, 30). Always in minutes.
- **Audience:** Who exactly? What do they already know/believe? What do they resist?
- **Goal:** After this talk, what should they FEEL, THINK, or DO? (pick one primary)
- **Core message:** If they remember ONE thing, what is it? (one sentence)
- **Demo strategy:** Which claims need live proof? What breaks if we skip a demo?

(External-facing marketing copy is NOT drafted here — @skill:marketing owns it and writes `talk.json meta.marketing`.)

**Story Arc — the 5 beats are a GUIDE, not a strict structure:**
Merge, split, reorder, delete beats as the story demands. The arc is what you CHECK against ("does this talk have a hook? does the problem escalate? is there proof?"), not a mold to pour into.

1. **Hook** (1-2 beats): Why should they listen RIGHT NOW? Not "today I'll talk about X" — that's death. Start with tension, surprise, or a question they didn't know they had.
2. **Problem** (2-4 beats): Make them feel the pain. What's broken? What are they losing? Use THEIR words, not yours. Escalate — don't state the problem once, build it.
3. **Solution** (3-6 beats): What did you build/do? Architecture, decisions, trade-offs. Show the thinking, not just the result.
4. **Proof** (2-5 beats): Demos, numbers, before/after. SHOW don't tell. Each demo must prove a specific claim from the Problem section.
5. **Takeaway** (1-2 beats): What should they DO differently tomorrow? One clear call to action. Not a summary — a directive.

**Challenge every beat:**
- "What does this beat PROVE? If you cut it, what breaks?"
- "This is your opinion, not evidence. Where's the proof?"
- "Beat N jumps to solution before the problem lands. Reorder?"
- "Two beats say the same thing. Merge or differentiate?"
- "This claim needs a demo. Which one?"
- "This claim needs visual proof — what would you SHOW? Add a visual line."

**Visual discipline:**
- Every `claim` beat should get a visual line (chart, screenshot, diagram, photo)
- `story` beats usually don't need visuals
- Visual lines are CONCRETE: "latency bar chart, local vs cloud" not "some graph"
- Max 3 visual lines per beat — more means the beat is doing too much, split it

### 2b. Propose Beats (the friendly format)

When the user asks to propose a beat, present it in this exact friendly format — clean, scannable, ends with "Sound good?":

```
**Beat N: <title>**
type: <type>
arc: <arc>

visual:
* <concrete image description>

demo:
* <rough intent>

notes:
* <thought bullet>
* <thought bullet>
* <thought bullet>

info:
* <context — e.g. "reuse Mirego slide 35", "reference image provided later">

The point: <one sentence — what this slide DOES for the audience>

Sound good?
```

Rules for the proposal:
- Show ALL fields that apply (skip visual/demo if none)
- "The point" is mandatory — it's the one-line justification the user checks before saying yes
- End with "Sound good?" — never create anything until they confirm
- If the title feels weak, offer 2-3 alternatives BEFORE the full proposal
- Keep notes as THOUGHTS (3-5 words ideally), not sentences
- Visual lines must be concrete ("latency bar chart, local vs cloud") not vague ("some graph")

**Example:**

User: "propose 7"

Agent:
```
**Beat 7: The secret cost of your harness**
type: claim
arc: problem

visual:
* System prompt size — 50k tokens just to say hello
* TTFT comparison — cloud vs local first token

demo:
* "Take a picture with the webcam, open it and tell me what you see"
* "Generate a QR code for squid os git repo"

notes:
* Just saying hello in Claude Code costs ~50k tokens
* The speed of cloud AI (TTFT)

The point: every interaction carries a hidden tax. The demos prove your harness doesn't have that tax.

Sound good?
```

### 3. Lock to talk.json (AI-driven, no script)

Locking is a **conversation**, not a deterministic script. The AI does the conversion work directly:

1. User says "lock beat N" (or "lock all")
2. AI reads the beat and **proposes in plain language**:
   - "Beat 4 → Slide 4. Layout: `columns` (two parallel ideas). Title: 'Why local wins'. Notes: 3 bullets. Visual: 1 image — latency chart. Sound good?"
3. User agrees / adjusts ("make it title-rows", "drop the visual")
4. AI executes using the other skills' CLIs directly:
   - `slide.py add --layout ... --title ...` (+ layout content args)
   - `notes.py add --slide N --note ...` per bullet
   - `assets.py set-prompt --id sN-img1 --prompt ...` per visual line
   - `demos.py add-demo --slide N --name ...` for demo lines — then shape the verbatim prompts TOGETHER with the user (the draft's demo line is only the rough intent; prompt text is born here, never in the draft)
5. AI confirms what was created + what to refine next
6. **Meta → talk.json:** once meta is complete, the AI copies it into `talk.json` under `meta`: `audience`, `goal`, `core_message`, `demo_strategy`. Speaker identity (bio) is NOT copied — slides 1-3 are already built by init straight from `profile/profile.json` + `profile/projects.json`; there is no bio data in talk.json to drift. Marketing copy is NOT copied either — @skill:marketing owns `meta.marketing` and writes it via its own CLI. The draft stays the scratch space; talk.json carries the talk-level meta forward.

**Rules for the proposal:**
- Propose ONE layout with a one-line reason tied to the beat's *meaning* (not bullet count): "claim with two opposing sides → columns", "section break → title-rows", "single proof image → single-image"
- Show the user exactly what will be created before creating anything
- Never auto-create without user agreement
- If the beat is weak (no clear purpose), challenge it BEFORE proposing a slide

There is no `lock` subcommand — this section IS the procedure. The AI has all the tools it needs.

### 4. Iterate

- Before locking: edit draft.md freely as the story evolves
- After locking: talk.json is the source of truth — edit slides via slide.py/notes.py/assets.py, NOT by re-editing the draft
- Locked beats in draft.md become history (reference for why a slide exists), not a live twin
- Keep draft.md around for context, but never treat it as authoritative once slides exist

## Rules
- Meta (audience, goal, core message, demo strategy) MUST be filled before locking any beats
- Every beat must answer: "What does this prove? What breaks if I cut it?"
- 5-beat arc is a GUIDE (Hook → Problem → Solution → Proof → Takeaway) — check against it, don't force-fit it; beats can be merged/split/reordered/deleted as the story demands
- Hook must NOT be "today I'll talk about X" — start with tension/surprise/question
- Problem must escalate, not state once
- Every claim in Solution/Proof needs evidence (demo, number, before/after) AND a visual line
- Takeaway is a DIRECTIVE (do this), not a summary (I covered these things)
- 2-5 notes bullets per beat max — bullets are thoughts, not sentences
- Max 3 visual lines per beat — more means split the beat
- Type tags: story / claim / question / personal / transition — no others
- Demo lines: max 1-2 per beat, rough intent ONLY — prompt text never appears in the draft (demos skill owns verbatim prompts)
- Challenge weak beats actively — don't let filler beats through
- Suggest demo placements where claims need proof
- Draft.md is a working document, NOT the source of truth — talk.json is. Before lock: draft is live scratch space. After lock: talk.json wins; draft beats become history
- Locking creates placeholder slides — user sets real layouts via slide.py

## Output Format
```
## 🎯 Draft Created

**Talk:** <title>
**Duration:** <10min|30min> → <N> beats
**File:** talks/<name>/draft.md

### Meta (fill together BEFORE any beats)
- **Audience:** <who, what they know, what they resist>
- **Goal:** <feel/think/do — pick ONE primary>
- **Core message:** <one sentence>
- **Demo strategy:** <which claims need live proof>
- **Marketing message:** <2-3 sentences, audience POV — for the event page / social post / banner>

### Story Arc
| Beat | Slides | Purpose |
|------|--------|---------|
| Hook | 1-2 | Why listen NOW? (tension/surprise/question) |
| Problem | 3-N | Make them feel the pain. Escalate. |
| Solution | N-M | What you built. Show the thinking. |
| Proof | M-K | Demos + numbers. Show don't tell. |
| Takeaway | K-end | One directive. Do THIS tomorrow. |

### ⚠️ Before locking
- [ ] Meta filled
- [ ] Every beat answers "what does this prove?"
- [ ] No filler beats
- [ ] Every claim has a visual line
- [ ] Demos placed where claims need proof
- [ ] Takeaway is a directive, not a summary

### Next
1. Fill meta together
2. Brainstorm each beat: keyword + type + notes + visual
3. Challenge weak sections
4. Lock when ready: `draft.py lock --slide N` or `lock-all`
```

## Examples
**User:** "I'm giving a 20-min talk about local AI at Mirego"

**Agent:**
1. Creates `talks/mirego/`
2. Runs `draft.py --talk talks/mirego init --template 30min`
3. Asks: "Who's in the room? Engineers? Execs? What do they already believe about AI?"
4. User: "Senior devs, they think cloud AI is faster and better"
5. Agent: "So your goal is to make them FEEL that local AI is actually faster for their workflow? Core message: 'Your code stays yours, and it's faster than you think.' Demo strategy: live coding session on RTX 5090 vs cloud API — show latency side by side."
6. Fills meta together
7. Shapes Hook: "Not 'today I'll talk about local AI.' Instead: 'Last week I timed my LSP autocomplete. Cloud: 800ms. Local: 40ms. You've been waiting 20x longer than you need to.'" → `type: question`, no visual
8. Challenges Problem beat 4: "This says 'cloud is expensive.' That's not pain. What did they LOSE? Bill shock? Data leak scare? Make it specific." → adds visual: "screenshot of cloud bill, red circle on the number"
9. Suggests demo placement: "Beat 12 claims 'local is 20x faster.' You NEED the live timing demo here, not in Proof. Move it."
10. When ready: `draft.py lock-all` → 22 slides in talk.json + visual assets registered

## Resources

### Scripts
| File | Description |
|---|---|
| `draft.py` | Draft CLI: init, set-meta, add-beat, set-beat, add-note, add-visual, add-demo, validate. All idempotent. Locking is AI-driven — see §3, no script. |

### Assets
- [template_10min.md](assets/template_10min.md) — 8-beat template
- [template_30min.md](assets/template_30min.md) — 22-beat template
