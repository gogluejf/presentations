# Layout: custom

The escape hatch. Freeform content + `ai_notes` drive an AI generation pass (phase 2 of the two-phase build).

## What it renders
- Whatever the phase-2 AI pass produces from `ai_notes` + content
- Content is freeform JSON — common shapes seen in Mirego: `lines` arrays with per-line `style` (title/text/subtle/code)
- Supports fragments (step reveal) when ai_notes asks for them
- Background variants A/B/C available

## Best at
- Outliers no standard layout expresses: multi-diagram stacks, data/benchmark rows, title-less slides
- Highly expressive one-off moments where the design is specific and won't recur

## Avoid for
- As a default — if a standard layout fits, use it (custom skips deterministic rendering, costs an AI pass, and is harder to rebuild predictably)
- Without concrete ai_notes — vague instructions produce vague slides

## ai_notes discipline
Concrete generation instructions, not vibes:
- GOOD: "Centered stacked lines: dim gift-banner date on top, then the reveal line, then the gold punchline. Lines 2-3 are fragments (step reveal)."
- BAD: "Make it look nice and impactful"

## Content schema
```jsonc
{ "layout": "custom",
  "content": { /* freeform */ },
  "ai_notes": "concrete instructions to the AI generator" }
```

## CLI args
```
slide.py --talk TALK add --layout custom --title "..." --ai-notes "..."
```
(No content args — set content by editing talk.json directly or via the AI pass.)

## Mirego example (s23)
```jsonc
{ "id": 23, "layout": "custom",
  "content": {
    "lines": [
      { "text": "🎁 Aug 14 🎁", "style": "subtle" },
      { "text": "Alibaba shipped Qwen 3.8 27B", "style": "text" },
      { "text": "[just a little bit behind Fable 5 ♾️|gold]", "style": "text" }
    ] },
  "title": "The Myth: \"Local AI Is a Toy\"",
  "bg": "B",
  "ai_notes": "Centered stacked lines: dim gift-banner date on top, then the reveal — 'Alibaba shipped Qwen 3.8 27B', then the gold punchline. Lines 2-3 are fragments (step reveal)." }
```
