---
name: draft
description: Shapes the presentation narrative before slides exist. Creates draft.md from 10min/30min templates, coaches the user through audience/goal/core-message, enforces the 5-beat story arc (Hook→Problem→Solution→Proof→Takeaway), challenges weak slides, suggests demo placements, and locks sections to talk.json.
allowed-tools: bash read_file write_file edit_file
---

## Overview
The draft is the strategic backbone of a presentation — a loose markdown file where the story is shaped BEFORE any slides are built. It contains meta (audience, goal, core message, demo strategy), a 5-beat story arc, and slide sections (title + 2-4 main ideas). The AI actively coaches: it challenges slides that don't advance the narrative, flags missing proof, suggests where demos belong, and ensures the story flows. When sections are locked, they become slides in talk.json with the bullets as speaker notes.

## Variables
- `<skill-folder>` — directory containing this SKILL.md
- `<working-dir>` — active working directory and project root for the current session

## Instructions
### 1. Initialize

- Ask: what's the talk about? (one sentence)
- Ask: how long? (10min or 30min — default 30min)
- Create `talks/<name>/` if it doesn't exist
- Run: `python3 <skill-folder>/scripts/draft.py --talk talks/<name> init --template <duration>`
- Open draft.md and fill in Meta TOGETHER with the user

### 2. Shape the Story (the important part)

**Meta — non-negotiable before any slides:**
- **Audience:** Who exactly? What do they already know/believe? What do they resist?
- **Goal:** After this talk, what should they FEEL, THINK, or DO? (pick one primary)
- **Core message:** If they remember ONE thing, what is it? (one sentence)
- **Demo strategy:** Which claims need live proof? What breaks if we skip a demo?

**Story Arc — enforce the 5 beats:**
1. **Hook** (1-2 slides): Why should they listen RIGHT NOW? Not "today I'll talk about X" — that's death. Start with tension, surprise, or a question they didn't know they had.
2. **Problem** (2-4 slides): Make them feel the pain. What's broken? What are they losing? Use THEIR words, not yours. Escalate — don't state the problem once, build it.
3. **Solution** (3-6 slides): What did you build/do? Architecture, decisions, trade-offs. Show the thinking, not just the result.
4. **Proof** (2-5 slides): Demos, numbers, before/after. SHOW don't tell. Each demo must prove a specific claim from the Problem section.
5. **Takeaway** (1-2 slides): What should they DO differently tomorrow? One clear call to action. Not a summary — a directive.

**Challenge every slide:**
- "What does this slide PROVE? If you cut it, what breaks?"
- "This is your opinion, not evidence. Where's the proof?"
- "Slide N jumps to solution before the problem lands. Reorder?"
- "Two slides say the same thing. Merge or differentiate?"
- "This claim needs a demo. Which one?"

**Bullets = future speaker notes:**
- 2-4 per slide, max
- Each bullet is a THOUGHT, not a sentence they'll read aloud
- "Why local AI" is good. "Local AI is great because it's private, fast, and cheap" is a note, not a bullet

### 3. Lock to talk.json

When a section is solid:
- Single: `python3 <skill-folder>/scripts/draft.py --talk talks/<name> lock --slide N`
- All: `python3 <skill-folder>/scripts/draft.py --talk talks/<name> lock-all`
- Creates slides with layout=title (placeholder), title from ##, bullets as notes[]
- User then sets real layouts via slide.py

### 4. Iterate

- Edit draft.md freely as the story evolves
- Re-lock changed sections
- Draft stays as human-readable source of truth alongside talk.json
- Never delete draft.md — it's the backbone for future edits

## Rules
- Meta (audience, goal, core message, demo strategy) MUST be filled before locking any slides
- Every slide must answer: "What does this prove? What breaks if I cut it?"
- 5-beat arc is non-negotiable: Hook → Problem → Solution → Proof → Takeaway
- Hook must NOT be "today I'll talk about X" — start with tension/surprise/question
- Problem must escalate, not state once
- Every claim in Solution/Proof needs evidence (demo, number, before/after)
- Takeaway is a DIRECTIVE (do this), not a summary (I covered these things)
- 2-4 bullets per slide max — bullets are thoughts, not sentences
- Challenge weak slides actively — don't let filler slides through
- Suggest demo placements where claims need proof
- Draft.md is the source of truth — never delete it
- Locking creates placeholder slides (layout=title) — user sets real layouts via slide.py

## Output Format
```
## 🎯 Draft Created

**Talk:** <title>
**Duration:** <10min|30min> → <N> slides
**File:** talks/<name>/draft.md

### Meta (fill together BEFORE any slides)
- **Audience:** <who, what they know, what they resist>
- **Goal:** <feel/think/do — pick ONE primary>
- **Core message:** <one sentence>
- **Demo strategy:** <which claims need live proof>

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
- [ ] Every slide answers "what does this prove?"
- [ ] No filler slides
- [ ] Demos placed where claims need proof
- [ ] Takeaway is a directive, not a summary

### Next
1. Fill meta together
2. Brainstorm each slide: title + 2-4 main ideas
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
7. Shapes Hook: "Not 'today I'll talk about local AI.' Instead: 'Last week I timed my LSP autocomplete. Cloud: 800ms. Local: 40ms. You've been waiting 20x longer than you need to.'"
8. Challenges Problem slide 4: "This says 'cloud is expensive.' That's not pain. What did they LOSE? Bill shock? Data leak scare? Make it specific."
9. Suggests demo placement: "Slide 12 claims 'local is 20x faster.' You NEED the live timing demo here, not in Proof. Move it."
10. When ready: `draft.py lock-all` → 25 slides in talk.json

## Resources

### Scripts
| File | Description |
|---|---|
| `draft.py` | Draft CLI: init from template, show, lock sections to talk.json |

### Assets
- [template_10min.md](assets/template_10min.md) — Template or resource file
- [template_30min.md](assets/template_30min.md) — Template or resource file
