# Layout: full-screen

Full-bleed image takes the whole slide; the slide title renders as an overlay.

## What it renders
- Image stretched/covered to fill the entire slide (no margins)
- Slide title overlaid (standard title position, sized for contrast over imagery)
- No other content — this layout is image + title only

## Best at
- Atmospheric beats: "I Bought an RTX 5090" over a photo of the actual desk
- Visual impact moments where the picture IS the story and words are minimal
- Photo-heavy transitions

## Avoid for
- Images the audience must study pixel-by-pixel → `single-image` (keeps margins, natural size)
- Slides with lists/charts alongside the image → `columns`
- As a default for every photo — save full-bleed for the 1-2 moments that need impact

## Content schema
```jsonc
{ "layout": "full-screen",
  "content": { "image": "workstation-setup-bg" } }   // asset id; slide.title overlays
```

## CLI args
```
slide.py --talk TALK add --layout full-screen --image ASSET_ID --title "..."
```

## Mirego example (s10)
```jsonc
{ "id": 10, "layout": "full-screen",
  "content": { "image": "workstation-setup-bg" },
  "title": "I Bought an RTX 5090",
  "notes": ["$2k card, 32GB VRAM", "Photo of the actual setup on my desk"] }
```
