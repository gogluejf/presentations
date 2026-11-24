# Layout: cover

Slide 1: logo + talk title (+ optional subtext), centered. The only layout that uses `content.title` as the visible headline.

## What it renders
- `.cover-body` centered column (flex, gap 40px)
- Optional `<img class="cover-logo">` (max-height 260px, never stretched)
- Optional `<h2 class="cover-title">` (44px, normal weight — deliberately NOT bold; it's a wordmark-style title)
- Optional `<p class="cover-subtext">` (24px dim)
- The slide-level `title` field is IGNORED (no h2.tl-title) — everything comes from `content`

## Options (full list)
| Where | Key | Values | Default | Effect |
|---|---|---|---|---|
| content | `image` | asset id | — | logo above the title |
| content | `title` | text | — | the big centered talk title (markup ok) |
| content | `subtext` | text | — | dim line under the title (date, venue, tagline) |

All three optional, but a cover with none of them is an empty slide — use at least `title`.

## Best at
- Slide 1 only. Logo + talk name + one context line.

## Avoid for
- Anywhere else — every other layout has its own title treatment

## Content schema
```jsonc
{ "layout": "cover",
  "content": {
    "image": "squid-logo",
    "title": "Superpowerize Your OS",
    "subtext": "[Local AI|gold] · Mirego 2026" } }
```

## CLI args
```
slide.py --talk TALK add --layout cover \
  --image squid-logo --title "Superpowerize Your OS" [--subtext "Local AI · Mirego 2026"]
```

(Cover uses `--subtext` for the dim line under the title; `--title` becomes `content.title`.)

## Mirego example (s1)
```jsonc
{ "id": 1, "layout": "cover",
  "content": {
    "image": "squid-logo",
    "title": "Superpowerize Your OS with Local AI",
    "subtext": "Mirego · 2026" },
  "title": "" }
```
