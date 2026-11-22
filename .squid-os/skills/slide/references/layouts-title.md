# Layout: title

Just a title. One statement, nothing else on screen.

## What it renders
- The slide title, left-aligned (full-screen slide titles are left-aligned per the design system)
- Nothing else — no bullets, no images

## Best at
- A single statement that needs the whole slide to breathe
- Transitions where the words ARE the moment

## Avoid for
- Anything with supporting content — 2 lines is `title-rows`, a list is `columns`
- When you actually want a section break with a payoff line → `title-rows` with step reveal

## Content schema
```jsonc
{ "layout": "title",
  "content": { "title": "Going down the Local AI Rabbit Hole" } }
```

## CLI args
```
slide.py --talk TALK add --layout title --title "..."
```

## Note
Mirego's 47 slides use `cover` for slide 1 and never needed bare `title` — most "statement" slides became `title-rows`. Reach for `title` only when truly one line and nothing more.
