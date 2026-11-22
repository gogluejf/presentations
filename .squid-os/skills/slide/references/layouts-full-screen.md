# Layout: full-screen

Full-bleed image with a title overlaid at the bottom-left. The most cinematic layout.

## What it renders
- `<img class="full">` covering the ENTIRE slide (position absolute, inset 0, object-fit cover — edges crop)
- A gradient `.overlay` (transparent top → dark bottom 82%) so the title stays readable
- Optional `h2.fs-title` bottom-left (left 96px, bottom 130px, max-width 85%, z-index 5)
- NO content zone — this is image + overlay + title only

## Options (full list)
| Where | Key | Values | Default | Effect |
|---|---|---|---|---|
| content | `image` | asset id | required | full-bleed background |
| slide | `title` | text | — | overlaid bottom-left (omit for pure image slides) |

## Best at
- Emotional/cinematic beats (a city, a lab, a product hero shot)
- Section openers where the image sets the mood
- Photos that need to be felt, not studied

## Avoid for
- Images the audience must read pixel-by-pixel → `single-image` (contain, no crop)
- Diagrams/charts → cropping destroys them; use `single-image` or `columns`

## Content schema
```jsonc
{ "layout": "full-screen",
  "content": { "image": "lab-hero" },
  "title": "This Is Where It Happens" }
```

## CLI args
```
slide.py --talk TALK add --layout full-screen \
  --image lab-hero [--title "..."]
```

## Mirego example (s10)
```jsonc
{ "id": 10, "layout": "full-screen",
  "content": { "image": "datacenter-full" },
  "title": "The Cloud You're Renting From" }
```
