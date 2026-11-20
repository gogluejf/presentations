# Deck Build Strategy

Source of truth: `slides.md` (content, images, demos, cues)
Design system: `design-system.md` (colors, fonts, layouts)
Notes: `notes.md` (speaker notes per slide)
Images: `assets/images/` (use -bg.png variants where available)

## Tech
- Reveal.js via CDN, no build step
- Single index.html + one style.css
- highlight.js for code blocks
- Transition: none (instant cut)
- Aspect: 16:9, 1920x1080

## Structure
```
deck/
├── index.html
├── css/style.css
└── images -> ../assets/images (symlink)
```

## Layout mapping
- Image slide → .l1 (title + image) or .l4 (full-bleed)
- Text only → .l2 (centered Apple style)
- Two column → .l3
- Slide 0, 3, 9, 18, 22, 43 → background variant B
- Slides 0, 44 → background variant C

## Persistent elements (every slide)
- Bottom-right: [play arrow if demo] + squid-mark + slide number
- Play arrow: orange, only when Demo column != "—"

## Fragments / special handling
Read "Cue" column in slides.md. Apply:
- "fragment" → <span class="fragment">
- "<pre><code>" → use highlight.js block with real content
- "two-column" → .l3 layout
- "screenshot static" → just the image, no fragments

## Speaker notes
From notes.md, embed in <aside class="notes"> per slide.

## Build order (matches agenda)

| Batch | Slides | Section |
|-------|--------|---------|
| 1 | 0–17 | **My Journey** (intro → motivation → rabbit hole → GPU → rig-stack → squid born → self-aware → observability seed) |
| 2 | 18–28 | **Why Local AI** (architecture vision → trade-offs → VRAM → quantization → proof → performance → hardware) |
| 3 | 29–44 | **Superpowerize your OS** (lean design → tools → skills → coding → env → git → observability → eyes → extend → recap) |

Each batch = one commit. Review after each section.
