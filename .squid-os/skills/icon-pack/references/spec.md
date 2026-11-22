# Icon Pack Spec — THE family contract

Defined before batch 1. Sacred after: visual direction changes happen HERE
first, then icons regenerate — never ad-hoc prompt drift.

## Canvas & grid
- 512×512 px, square
- Subject centered, ~10% margin all sides, nothing touching edges
- Visual weight: subject fills ~70-80% of the canvas height

## Gradient & shading (the squid mark's logic)
- Body gradient: gold #f0c040 (top-left) → orange #f08912 (bottom-right)
- Light source: top-left, always
- Highlight: soft pale-gold blob upper-left of the main form (like the squid's head sheen)
- Underside: subtle darker-orange inner shadow for volume
- No flat fills — every surface has the gradient + highlight treatment

## Form language
- Smooth rounded forms, generous corner radii — NO sharp corners
- Friendly, chunky, approachable (the squid is a mascot, not a wireframe)
- Details/eyes/openings: dark plum #2a1f28
- Max 3 distinct shapes per icon — one hero form + supporting elements
- Recognizable at 32px: if the silhouette loses meaning small, simplify

## Background
- ALWAYS alpha (fully transparent). Icons composite onto any slide bg.

## Palette lock
- Allowed: gold #f0c040, orange #f08912, cream #f4e8e0 (highlights),
  dark plum #2a1f28 (details), plus lightens/darkens of these for shading
- NEVER: other hues, grayscale bodies, black outlines

## Naming
- `<concept>.png`, lowercase kebab-case (bash.png, qr-code.png, git-branch.png)
- Lives in: engine/icons/icons/

## Pack inventory
<!-- curated icons, added after each batch -->
| Icon | Batch | Date | Notes |
|------|-------|------|-------|
| (empty — batch 1 pending) | | | |
