# Prompt style: icon pack generation

One icon per send. Weave the relevant spec.md sections into EVERY prompt.

## Template

```
Create a single app-style icon (square canvas, 1:1, 512x512).

Subject: <CONCEPT> — rendered as a clean modern icon that reads instantly
as "<CONCEPT>" even at 32px.

Family match: this icon belongs to an existing icon family. Match the
attached icons EXACTLY — same rendering style, same gradient, same form
language, same visual weight. It must look made by the same hand in the
same session.

Style contract:
- Body gradient: gold #f0c040 (top-left) to orange #f08912 (bottom-right),
  light source top-left, soft pale-gold highlight blob on the upper-left of
  the main form, subtle darker-orange inner shadow on undersides
- Smooth rounded forms, generous corner radii, no sharp corners, chunky and
  friendly
- Details/eyes/openings in dark plum #2a1f28
- Maximum 3 distinct shapes: one hero form + supporting elements
- Subject centered, ~10% margin, fills ~70-80% of canvas height

Background: fully transparent (alpha channel).

No text, no words, no letters, no labels.
```

## Rules
- Attach 2-3 EXISTING PACK ICONS as references (batch 1: the squid mark)
- One subject per prompt — "terminal with a prompt cursor" is one concept;
  "terminal and git and cloud" is three icons
- If the concept is abstract (e.g. "plan"), pick ONE concrete metaphor and
  commit — don't hedge with combined symbols
- After download: check silhouette at small size, gradient angle vs family,
  margin consistency — curation happens before the next send
