# Prompt style: presentation ART

Use for: atmospheric art, illustrations, visual metaphors that carry a slide.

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

Style: match the attached reference images exactly — same rendering style,
lighting, and mood. This is part of a presentation deck with a consistent
visual identity; it must look like it belongs to the same set.

Theme & colors: dark plum background (#2a1f28 family), accents in gold
(#f0c040) and orange (#f08912), soft cream highlights (#f4e8e0). Keep the
palette tight — no other hues.

Composition: <WHERE the subject sits, what fills the frame, negative space>.
The image will sit under/next to slide text, so keep the focal point clear
and leave breathing room.

Brand: the gold squid mark (attached) may appear as a small accent element
when appropriate — or full-bleed if the moment calls for it. Never distort it.

Background: <either "use the dark plum theme background" OR "fully transparent
background (alpha channel)" — pick one, never both>.

No text, no words, no letters anywhere in the image.
```

## Rules
- Always attach BOTH reference images before sending
- **Pick the aspect ratio from the table first** — 16:9 is for full-screen /
  single-image only; use 1:1 (or 3:4) for 3+ column layouts. State it in line 1.
- "No text" is non-negotiable — slides carry the words, art carries the feeling
- One subject per image; if the prompt needs "and", split into two assets
- State the background explicitly (theme color or alpha) — gen AI defaults to white otherwise
