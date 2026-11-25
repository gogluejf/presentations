# Prompt style: ICONS

Use for: icon-style images in our visual language (tool icons, feature marks,
small illustrative glyphs that sit inside slides).

## Template

```
Create a single icon for a presentation slide (square canvas, 1:1).

Subject: <WHAT the icon represents>, rendered as a clean modern icon.

Style: match the attached reference images — same rendering style and finish.
The gold squid mark (attached) defines our brand look: smooth rounded forms,
soft gold-to-orange gradient shading (gold → orange, exact values: {{PALETTE}}), subtle highlights,
gentle dark outlines where needed. The icon must look like it was made by the
same hand as the squid mark.

Colors: gold/orange gradient body, cream highlights, dark plum
details/eyes if any (exact values: {{PALETTE}}). No other hues.

Composition: centered, generous margin around the subject, nothing touching
the edges.

Background: fully transparent (alpha channel).

No text, no words, or letters — never copy any text from the attached reference images.
```

## Placeholders (substitute before sending — never send raw)
- `{{PALETTE}}` → run `python3 <skill-folder>/scripts/palette.py` (live values from the design system)

## Rules
- Square canvas, subject centered with margin
- Transparent background always (icons composite onto any slide bg)
- The squid mark IS the style anchor — when in doubt, "make it look like the
  squid's family member"
- One concept per icon; abstract is fine, ambiguous is not
