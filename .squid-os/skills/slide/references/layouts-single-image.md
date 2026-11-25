# Layout: single-image

ONE image carries the slide. Title above (optional), image centered in the content zone.

## What it renders
- Optional `h2.tl-title` top-center (from the slide's `title` field)
- `.slide-body` content zone (inset 173px top / 96px sides / 97px bottom) with ONE `<img class="content">`
- Image is `object-fit: contain`, max 100% of the zone — never cropped, never distorted
- With `reveal: step`, the image itself is a fragment (hidden until keypress)

## Options (full list)
| Where | Key | Values | Default | Effect |
|---|---|---|---|---|
| content | `image` | asset id | required | the image |
| content | `width` | `auto` or `N%` | `66%` | container width (centered) |
| content | `reveal` | `all` \| `step` | `all` | step = image appears on keypress |
| slide | `title` | text | — | title above the image (omit for image-only slides) |

## Best at
- A diagram, screenshot, or photo that IS the argument
- Product shots, architecture diagrams, benchmark screenshots
- Breathing room between dense slides

## Avoid for
- Two+ images → `columns` (image columns)
- Image needs pixel-by-pixel study → `full-screen`
- Image is just decoration next to text → `columns` (image + list)

## Content schema
```jsonc
{ "layout": "single-image",
  "content": { "image": "rtx-5090", "reveal": "step" },
  "title": "The Card That Changed Everything" }
```

## CLI args
```
slide.py --talk TALK add --layout single-image \
  --image rtx-5090 [--title "..."] [--width "66%"] [--reveal all|step]
```

## Mirego example (s5)
```jsonc
{ "id": 5, "layout": "single-image",
  "content": { "image": "journey-timeline" },
  "title": "My Journey into Local AI" }
```
