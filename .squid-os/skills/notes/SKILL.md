---
name: notes
description: "Optimizes speaker notes for delivery: trims talk.json notes to key phrases, adds demo/pause/transition cues, runs read-aloud and pacing checks. Use when preparing to deliver a talk or when a slide's notes feel wrong. Notes are skeleton, not script — they trigger your memory, they are never read."
allowed-tools: bash read_file edit_file
---

## Overview
Speaker notes are SKELETON, not script. They are key phrases that trigger the full thought from memory, story beats in the speaker's own shorthand, and cues (demo triggers, pauses, transitions) — never full sentences to perform. The content is born in the draft (beats carry raw notes); this skill OPTIMIZES what already exists in talk.json: trims to key-phrase density, adds ▶ cue markers, checks transitions between slides, and stress-tests deliverability (read-aloud, pacing, cold-recovery). It never invents speech from scratch — empty notes mean 'go think at the draft beat', not 'AI, write my speech'. The test for any note: glance for 2 seconds while the slide is up → do you remember what to say and do?

## Variables
- `<skill-folder>` — directory containing this SKILL.md
- `<working-dir>` — active working directory and project root for the current session (the presentations repo)

## Instructions
### 1. What notes are (and are not)

Notes live in talk.json per slide (`notes: [ ... ]`). They are the delivery layer of a talk that is fundamentally a SPEECH.

**They ARE:**
- **Key phrases** — the first word(s) of each thought; enough to trigger the rest from memory (3-7 short phrases per slide)
- **Story beats** — what happens on this slide, in the speaker's own shorthand
- **Cues** — `▶` markers for actions: demo triggers, pauses, "look at them", transitions
- **The why-anchor** — one line: what this slide proves / why it exists (your re-entry point if you lose your place)

**They are NOT:**
- Full sentences to perform — that's a teleprompter; reading it kills the talk
- Rich prose or essays — if a note is a paragraph, it belongs in the draft, not here
- Markup — no [word|color], no code marks. Plain speech shorthand only.
- Invented from nothing — content is born in the draft beats. Empty notes = go think at the beat, don't generate speech.

**The 2-second test:** glance at the note while the slide is up → do you remember what to say AND do? Yes = good. Need to read along = too much. Nothing comes back = too little.

### 2. The note categories (what a complete slide's notes contain)

1. **The hook line** — the first phrase you speak when this slide appears. Short, speakable, in YOUR voice. This is the only part that may be a near-full sentence (first words anchor you).
2. **The beats** — 2-5 key phrases for the thoughts you cover while the slide is up. Shorthand, not sentences: "cloud = 800ms, local = 40ms" not "As you can see, the cloud took eight hundred milliseconds..."
3. **The why-anchor** — one line on what this slide proves. For cold recovery: land here mid-talk, read it, rejoin.
4. **The cues** — `▶` lines for anything DO-able:
   - `▶ demo: <demo name>` — trigger point (the demos skill owns the prompt; the note marks WHEN)
   - `▶ pause` / `▶ let it land` — rhythm
   - `▶ look at them` / `▶ wait for laughter` — stage business
5. **The exit** — how you leave this slide: the transition phrase or question that pulls to the next ("and that's exactly when it broke…")

Not every slide needs all five — a section break may be just hook + exit. A demo slide NEEDS the cue exact.

### 3. Workflow

CLI: `python3 <skill-folder>/scripts/notes.py --talk talks/<name> <verb>`
- `show [--slide N]` — read current notes (always start here)
- `add --slide N --text "..."` / `edit --slide N --index I --text "..."` / `remove --slide N --index I`
- `from-draft --beat N --slide M` — pull the draft beat's raw notes into the slide as a starting point

**Optimize pass (the main job), per slide or whole talk:**
1. `show` the slide's notes + its content (read talk.json) — know what's on screen
2. If notes empty/thin: pull from the draft beat (`from-draft`) or ask the speaker for the key phrases — NEVER invent the speech
3. Trim to key-phrase density: full sentence → first words of the thought. Paragraph → 2-3 phrases
4. Add missing cues: does this slide trigger a demo? need a pause? has an exit line?
5. Check the transition INTO and OUT of this slide against its neighbors (`show` both) — the talk must flow when slides are back-to-back
6. Apply edits via the CLI, confirm the changed notes back to the user

**Talk-level pass (before delivery):**
- Read the WHOLE talk's notes top to bottom as a script skeleton — where does the story sag? where do two slides say the same thing?
- Pacing: estimate ~30-60s of speech per slide; total vs the time slot. Flag slides that will make you race (too many phrases) or freeze (none)
- Demo adjacency: the slide BEFORE a demo has its exact setup line? the slide AFTER has the payoff ready?
- Openings/closings: first 2 and last 2 slides get the most complete notes (hook line near-full); the middle stays bullet-shorthand

### 4. The read-aloud test (the #1 tool)

Read every note phrase OUT LOUD (or via @skill:os-voice when available). Rules:
- You stumble over it → the words are wrong, not your delivery. Rewrite until it flows
- It sounds like writing ("furthermore", passive voice, clauses) → rewrite as speech
- It sounds like YOU → keep it
- A phrase you'd never say in conversation doesn't belong in a talk

The read-aloud pass is what separates notes from documentation. Run it on the whole talk at least once before delivery — stumbling points found here save failures on stage.

## Rules
- Notes are skeleton, not script — key phrases that trigger memory, never text to read
- 3-7 short phrases per slide; a paragraph-length note is a draft beat in disguise — trim it
- Plain speech only: no [word|color] markers, no code marks, no markdown
- Never invent speech from scratch — empty notes means go to the draft beat or ask the speaker
- Every demo slide has its exact ▶ cue; the slide before a demo has its setup line
- Every slide has an exit (transition phrase) except the last
- First 2 and last 2 slides get the most complete notes; middle stays shorthand
- Read-aloud test on all notes before delivery — stumbling = rewrite the words
- Pacing check: ~30-60s of speech per slide vs the talk's time slot
- The 2-second test is the acceptance criterion: glance → remember what to say AND do
- Notes live in talk.json (single source of truth); edit via the CLI, keep draft.md history untouched

## Output Format
```
## 📝 Notes Report

**Talk:** <name> · **Scope:** slide N | full talk
**Changed:** <n> slide(s)

### Per slide (when optimized)
**Slide N — <title>**
- Before: <what was wrong: too much / no cues / no exit / stumbles>
- After:
  * <phrase 1>
  * <phrase 2>
  * ▶ <cue>
  * → exit: <transition phrase>

### Talk-level (when run)
- Pacing: ~<est> min estimated vs <slot> min — <ok | race risk at sX | freeze risk at sY>
- Transitions: <all flow | sX→sY jumps>
- Read-aloud: <clean | rewrote sX, sY>

### Next
1. <action or 'notes ready for rehearsal'>
```

## Examples
**User:** "slide 14 notes feel like I'm reading a novel"

**Agent:**
1. show --slide 14 → 4 long sentences describing the transcript
2. Trims to key phrases:
   * "gave it tools, no prompt engineering"
   * "asked if it sees its own root folder"
   * ▶ demo: open galaga with minimal toolset
   * "it listed its OWN filesystem — that's the moment"
   * → exit: "and five tools turned out to be enough"
3. Confirms the 4 phrases back to the user

**User:** "am I ready to deliver?"

**Agent:**
1. Full-talk pass: pacing ~24min vs 30min slot ✅, but s20-s22 both say 'local wins' — merge candidate
2. Demo adjacency: s15 setup line missing → adds "watch this — same prompt, two machines"
3. Read-aloud: s8 stumbles (written voice) → rewrites 2 phrases
4. Reports: 3 fixes applied, one merge decision needed from you — ready after that
