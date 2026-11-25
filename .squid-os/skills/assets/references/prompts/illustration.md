# Prompt style: presentation ILLUSTRATION

Use for: illustrations and visual metaphors that carry a slide.

## Aspect ratio (pick by layout BEFORE writing the prompt)

| Layout / placement | Aspect | Why |
|---|---|---|
| `full-screen` | 16:9 landscape | full-bleed, edge to edge |
| `single-image` (one image carries the slide) | 16:9 landscape | wide hero under a title |
| `columns` — 2 columns | ~4:3 landscape | each column is a wide-ish panel |
| `columns` — 3+ columns | **1:1 square** (or 3:4 portrait if the column is tall/narrow) | each slot is narrow; a wide 16:9 crop wastes space or gets letterboxed |
| small accent / icon-like | 1:1 square | composites anywhere |

State the chosen ratio explicitly in the prompt's first line (e.g. "square 1:1"
or "portrait 3:4"). Do NOT default to 16:9 for multi-column slides.

## Template

```
Create a presentation slide image (<ASPECT RATIO from the table above>) showing <SUBJECT>.

Style: use the attached image as a STRICT VISUAL STYLE REFERENCE — not a
composition or content reference. Clean, minimalist, semi-flat vector
illustration. Restrained gold-to-orange gradients, dark plum accents, warm
cream highlights (exact palette: {{PALETTE}}). Crisp contours, thin
outlines, subtle dimensional shading. Minimal glow — no bloom, no neon
effects, no excessive reflections. Simple, recognizable shapes with consistent
visual weight. Generous negative space, clear visual hierarchy. Modern,
professional presentation aesthetic. Maintain the same visual identity, color
palette and rendering style as the reference — do NOT reproduce its content.

Composition: <WHERE the subject sits, what fills the frame, negative space>.
The image will sit under/next to slide text, so keep the focal point clear
and leave breathing room.

Brand: the gold squid mark (attached) may appear as a small accent element
when appropriate — or full-bleed if the moment calls for it. Never distort it.

Background: fully transparent PNG background with a real alpha channel — ALWAYS.
The slide provides the background; if the subject needs environmental context
(e.g. a floor shadow, atmosphere), suggest it subtly in the composition notes
for the {{BG_VARIANT}} dark-plum slide background — but the rendered file must
still be transparent.

Finish: avoid glossy 3D rendering, metallic effects, decorative ribbons, heavy
borders, and unnecessary visual complexity.

Text: NO text, words, or letters anywhere in the image — EXCEPT when the
subject itself requires wordmarks (e.g. a logo wall). In that case, ONLY the
explicitly listed wordmarks are allowed, rendered cleanly. NEVER reproduce or
copy any text visible in the attached reference images.
```

## Placeholders (substitute before sending — never send raw)
- `{{PALETTE}}` → run `python3 <skill-folder>/scripts/palette.py` (live values from the design system)
- `{{BG_VARIANT}}` → the slide's bg variant gradient (A/B/C) from the same script
- `{{SUBJECT}}`, aspect ratio, composition notes → filled per asset

## Rules
- Always attach the style example + squid mark before sending (style example = style only, never copy its content or text)
- **Shape references (real logos etc.) are SHAPE-SOURCE ONLY** — take the recognizable mark shape, restyle it into the deck palette/treatment. Never paste the reference literally (its original colors/style break the set). Say this explicitly in the prompt whenever real-logo refs are attached.
- **Pick the aspect ratio from the table first** — 16:9 is for full-screen /
  single-image only; use 1:1 (or 3:4) for 3+ column layouts. State it in line 1.
- "No text" is non-negotiable — slides carry the words, art carries the feeling (exception: subjects that REQUIRE wordmarks, like a logo wall — then only the explicitly listed ones)
- One subject per image; if the prompt needs "and", split into two assets
- The output is ALWAYS a transparent PNG — gen AI defaults to white/baked bg otherwise, so verify the alpha channel after download (pixel check); if GPT baked a background anyway, re-ask or apply bg-match
