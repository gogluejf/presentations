# Layout: single-image

Exactly one image carries the slide. Title sits above/beside it. The most-used layout in Mirego (21 of 47 slides).

## What it renders
- One image, centered, sized to fit without dominating
- Slide title rendered per the standard title rules (left-aligned for full-screen feel, or centered)
- Optional step reveal: image appears on keypress (useful for a "here's the proof" beat)

## Best at
- Charts, diagrams, screenshots, photos where the IMAGE is the argument
- "Show don't tell" beats: the audience studies the image while you talk

## Avoid for
- Two+ images → `columns` with image columns
- Image as decoration behind text → `full-screen`
- No image at all → you don't need this layout

## Content schema
```jsonc
{ "layout": "single-image",
  "content": { "image": "token-maximalist-cycle-bg",   // asset id
               "reveal": "all | step" } }              // step = image appears on keypress
```

## CLI args
```
slide.py --talk TALK add --layout single-image --image ASSET_ID [--title "..."] [--reveal all|step]
```

## Mirego example (s5)
```jsonc
{ "id": 5, "layout": "single-image",
  "content": { "image": "token-maximalist-cycle-bg" },
  "title": "Token Inflation",
  "notes": ["Vibe Code generate Slop Code, context keeps growing",
            "The cycle: bigger model → more tokens → more cost → need bigger GPU"] }
```
