---
name: demos
description: "Defines and manages live demos attached to slides: section-oriented demo names, verbatim prompts written as instructions the speaker types or dictates mid-talk, terminal/browser/file trigger shapes, and testing. Use when adding proof to claim slides, shaping draft demo lines into real demos, or rehearsing."
allowed-tools: bash read_file edit_file
---

## Overview
A demo is a SECTION of the talk we will prove live — not a feature list. Demos attach to slides in talk.json (the single source of truth; the old per-slide prompt files are retired). Each demo = a clear 2-5 word name + 1-3 verbatim prompts (most demos are exactly 1). Prompts are INSTRUCTIONS the speaker will actually type or dictate during the presentation: short, speakable, executable as-is — 'open a new terminal window and run this command in it: <cmd>' for terminal work, 'open a browser and go to <url>' for web, exact paths for files. The user provides the prompts; the AI shapes them into the conventions and NEVER edits them after creation (verbatim rule — what was rehearsed is what fires). Most beats have at most 1 demo, occasionally 2. Draft demo lines (rough intent) are shaped here, together with the user, into named demos with prompts. Names must be scannable across the whole talk — the assistant lists them for the speaker during the talk, so they must make sense cold.

## Variables
- `<skill-folder>` — directory containing this SKILL.md
- `<working-dir>` — active working directory and project root for the current session (the presentations repo)

## Instructions
### 1. What a demo is

A demo is **the section of the talk we prove live** — proof attached to a claim, not a feature showcase. It lives in talk.json on the slide it proves:
```jsonc
{ "demos": [ { "name": "Rig status",
                "prompts": ["open a new terminal window and run this command in it: cd ~/src/rig-stack && ./cli/rig status"] } ] }
```
Rules of shape:
- **Most beats: 0 or 1 demo. Max 2.** A beat needing 3+ demos is doing too much — split the beat.
- **Prompts per demo: 1 typical, max 3.** Multiple prompts = one narrative (setup → action → follow-up), executed in order.
- **Empty prompts allowed** = manual beat (physical action, audience interaction) — the demo exists as a marked moment with no AI trigger.
- **Single source of truth:** prompts live ONLY in talk.json. The old per-slide prompt files (talks/<name>/prompts/*.md) are RETIRED — never create or edit them; if they exist, their content belongs migrated into talk.json.

### 2. Demo names — section-oriented, scannable cold

During the talk the assistant lists demo names for the speaker ("what am I demoing?"). The speaker may be mid-flow, stressed, landing on this slide cold. Names must work in that moment:
- **2-5 words**, naming the SECTION/CLAIM being proven, not the mechanic: "Rig status", "Code Tetris", "Analyze session token distribution" — NOT "run cli command" or "demo 3"
- A name should make sense to the AUDIENCE too if read aloud — it often doubles as the thing you say before triggering ("let's check rig status live")
- Scan test: list ALL the talk's demo names in order — does the sequence read like the talk's proof rhythm? If two names blur together, rename
- Verb-first when action-y ("Open LM Arena website"), noun-phrase when state-y ("QR code in squid")

### 3. Prompts — instructions the speaker types or dictates MID-TALK

A prompt is not a spec, not a wish — it is the EXACT sentence the speaker will type (or dictate hands-free) while presenting. Design for that moment: fingers on keyboard, audience watching, no time to think.

**Properties:**
- **Simple & non-exclusive:** one action per prompt. If it needs "and also", it's two prompts
- **Short enough to type fast or say in one breath** (~15-25 words). Long setup belongs in the slide/notes, not the prompt
- **Executable verbatim** — the assistant receives exactly this text and acts. No ambiguity the speaker can't fix mid-talk
- **The USER provides the content** — the AI shapes it into these conventions, never invents the action

**Trigger shapes (by target):**
| Target | Prompt shape | Real example (Mirego) |
|--------|-------------|----------------------|
| Terminal command | `open a new terminal window and run this command in it: <cmd>` | `open a new terminal window and run this command in it: cd ~/src/rig-stack && ./cli/rig status` |
| Terminal follow-up | `in the same terminal window, run this command: <cmd>` | `in the same terminal window, run this command: ./cli/rig status --ninfer` |
| Browser | `open a browser and go to <url>` | `open a browser and go to https://lmarena.ai` |
| File/code | exact path + location | `open the file ~/src/squid-os/internal/tools/os.go in VS Code at line 29` |
| AI task | plain executable instruction | `do a tetris game pinky girly` |
| Manual beat | (empty prompts array) | physical action, audience interaction |

Rules: no bare shell fragments ("rig status" alone), no invented targets, no "maximized/front window" decorations unless the user explicitly wants them. Exact paths always (~/src/...), never "my project".

### 4. The verbatim rule (the law of this skill)

Once a prompt is created and confirmed by the user, it is FROZEN:
- Rehearsed = fires. What was practiced on stage is exactly what goes into talk.json
- NO cleanup, no rewording, no "improvements" after creation — not for grammar, not for consistency
- The ONLY edits allowed: before first confirmation (shaping phase), or an explicit user instruction to change a specific prompt (then re-rehearse it)
- Text markers ([word|color], backticks) must NEVER appear in prompts — they would corrupt the verbatim text
- This is why prompts live in talk.json untouched: the slide/notes skills may restyle slides all day; demo prompts are sacred

### 5. Workflow

CLI: `python3 <skill-folder>/scripts/demos.py --talk talks/<name> <verb>`
- `show [--slide N]` — list demos (always start here)
- `add-demo --slide N --name "..."` — create the demo shell
- `add-prompt --slide N --demo <name> --text "..."` — append a prompt (execution order = list order)
- `test <slide> <demo> [prompt #]` — fire a prompt and watch it run (rehearsal)

**Adding a demo (from a draft demo line or a claim beat):**
1. Read the beat/slide — what CLAIM does this demo prove? If unclear, ask first
2. Propose the NAME (section-oriented, §2) + how many prompts (default 1)
3. Ask the user for the action(s) — they provide, you shape into trigger shapes (§3)
4. Show the shaped prompt(s) back; user confirms → write via CLI. NOW they are frozen
5. Add the matching cue to the slide's notes: `▶ demo: <name>` at the trigger point (notes skill owns the note line)

**Rehearsal pass (before the talk):**
- Run every demo once via `test` — cold, in talk order, like the real thing
- Time each: a demo that takes 3 minutes derails a 30-second beat — flag slow ones (pre-warm, simplify, or cut)
- Check failure modes: what breaks if the assistant misreads the prompt? add the disambiguating word NOW, not on stage
- Verify the slide BEFORE has its setup line and the slide AFTER has its payoff (notes skill)

## Rules
- Demos prove CLAIMS — a demo without a claim to prove gets cut
- Max 1 demo per beat (occasionally 2); max 3 prompts per demo, 1 typical
- Prompt text lives ONLY in talk.json — never in prompt files, notes, or draft
- Verbatim rule: after user confirmation, prompts are frozen — no rewording, ever, except explicit user instruction + re-rehearsal
- No markers/backticks inside prompts
- Terminal prompts use the exact trigger shapes: 'open a new terminal window and run this command in it: <cmd>' / 'in the same terminal window, run this command: <cmd>'
- Exact paths and URLs always; no bare shell fragments, no invented targets
- Names: 2-5 words, section/claim-oriented, scannable cold, sensible if read aloud
- Every AI-triggered demo has a ▶ cue in the slide's notes at its trigger point
- Rehearse every demo once, in talk order, before the talk; flag anything over ~2x its beat's time budget

## Output Format
```
## 🎬 Demo Report

**Talk:** <name> · **Scope:** slide N | full talk
**Total demos:** <n> across <m> slides

### Per demo (when added/changed)
**Slide N — <demo name>** (proves: <the claim>)
- prompt 1: <verbatim text>
- prompt 2: <verbatim text>   ← follow-up, same context
- Notes cue: ▶ demo: <name> (added/verified)

### Talk-level (rehearsal pass)
| # | Slide | Demo | Prompts | Status |
|---|-------|------|---------|--------|
| 1 | s1 | Mouse paint hello | 1 | ✅ rehearsed |
| 2 | s12 | Rig status | 2 | ⚠️ slow (~90s) |

### Next
1. <fix / re-rehearse / 'all demos ready'>
```

## Examples
**User:** "beat 6 needs proof that local is faster"

**Agent:**
1. Reads beat: claim = local beats cloud on latency; draft demo line: "live timing, cloud vs local"
2. Proposes: name "Local vs Cloud Timing" (section-oriented), 1 prompt, terminal shape
3. Asks: what exactly should I have you type? User: "just run the benchmark script"
4. Shapes: "open a new terminal window and run this command in it: ~/benchmarks/latency.sh"
5. User confirms → demos.py add-demo + add-prompt. Frozen. Adds ▶ cue to slide notes.

**User:** "rehearse the talk"

**Agent:** runs each demo via test in talk order; reports: 27/29 clean, s38 'Code Tetris' took 4 min (beat is 60s) → suggests pre-warming the project open, s40 webcam prompt ambiguous (two webcams) → adds "the laptop webcam" now, not on stage.
