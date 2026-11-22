# Layout: cover

Slide 1 of the talk. Logo + talk title, centered. Everything else is spoken.

## What it renders
- Talk logo (capped ~260px max-height, centered)
- Title below the logo (44px, centered)
- Flex column, centered in the slide body
- Background variant C typical

## Best at
- Opening the talk with identity (logo) + promise (title) in one glance

## Avoid for
- Anywhere except slide 1. A second "big centered title" is `title` or `title-rows`.

## Content schema
```jsonc
{ "layout": "cover",
  "content": { "title": "Going down the Local AI Rabbit Hole",
               "image": "squid-logo" } }
```
- `image`: asset id of the logo (talk-level asset registry)

## CLI args
```
slide.py --talk TALK add --layout cover --title "..." [--image ASSET_ID]
```

## Mirego example (s1)
```jsonc
{ "id": 1, "layout": "cover",
  "content": { "title": "Going down the Local AI Rabbit Hole",
               "image": "squid-logo" },
  "bg": "C",
  "ai_notes": "Opening slide: squid logo (max-height ~26vh) centered above a big centered headline." }
```
