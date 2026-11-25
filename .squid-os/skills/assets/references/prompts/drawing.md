# Prompt style: DRAWING (stylized 3D cartoon)

Use for: stylized 3D-cartoon drawings — characters, objects, scenes that need
more dimension than illustration but must stay in the deck visual identity.

## Template

```
Create a presentation slide image (<ASPECT RATIO>) showing <SUBJECT>.

Style: use the attached image as a STRICT VISUAL STYLE REFERENCE — not a
content or composition reference. Stylized 3D cartoon illustration with clean,
defined contours. Semi-realistic proportions with slightly exaggerated
geometry. Dark plum materials, gold and orange accents, warm cream highlights
(exact palette: {{PALETTE}}). Smooth gradients, rich dimensional shading, crisp
surface details. Controlled warm lighting with subtle ambient shadows.
Restrained glow, limited to illuminated elements. Premium video game
illustration aesthetic. Clean, professional, presentation-ready composition.

Background: fully transparent PNG background with a real alpha channel.

Finish: avoid photorealism, excessive bloom, oversaturated lighting, heavy
reflections, and unnecessary decorative effects.

Maintain the same visual identity, rendering quality, and color palette as the
reference — do NOT reproduce its content.
```

## Placeholders (substitute before sending — never send raw)
- `{{PALETTE}}` → run `python3 <skill-folder>/scripts/palette.py` (live values from the design system)
- `<ASPECT RATIO>` / `<SUBJECT>` → filled per asset (see aspect table in illustration.md)

## Rules
- Default to **alpha** background — drawings are composites over slides
- Attach **ref-style-drawing.png** (the 3D-cartoon style example) + squid mark; shape refs are SHAPE-SOURCE ONLY (never pasted literally)
- One subject per image; "and" → split into two assets
- Post-gen: verify the alpha channel actually exists (pixel check) — if GPT baked a background anyway, re-ask or apply bg-match
