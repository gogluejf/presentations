# Layout: columns

2-4 parallel things side by side. Each column carries ONE content type: `list`, `image`, `code`, or `paragraph`. Columns align on shared grid rows (titles line up across columns).

## What it renders
- N grid columns sharing a centered container (default width **66%**)
- Each column has 3 zones, top to bottom:
  - **title zone** → `.kicker` (orange uppercase label) if the column has a `title`; empty slot otherwise (keeps rows aligned)
  - **content zone** → the typed content below
  - **subtext zone** → `.col-sub` (centered line under the content) — ONLY for image columns with `subtext`
- Content types:
  - `list` → `<ul>` bullets (orange markers), items support markup
  - `image` → `<img>` (sized to content-zone height); if the column also has `subtext`, the image switches to compact QR style (30vh, rounded, centered)
  - `code` → verbatim `<pre class="col-code">` panel (dark bg, mono); set `language=` for highlight.js syntax coloring — without it the panel is plain text
  - `paragraph` → flowing `<p>` text, no bullets
- Reveal: `all` (default) | `step` (columns appear left→right, each column after the first is a fragment)

## Options (full list)
| Where | Key | Values | Default | Effect |
|---|---|---|---|---|
| content | `width` | `auto` or `N%` | `66%` | container width (`auto` = fit-content) |
| content | `reveal` | `all` \| `step` | `all` | step = per-column reveal |
| column | `title` | text | — | kicker above the column |
| column | `weight` | number | `1` | relative grid track width (e.g. 1 vs 2 = ⅓/⅔) |
| column | `align` | `left` \| `center` | `left` | centers title + content + subtext in that column — use for image/QR columns |
| content (image) | `image` | asset id | required | image source |
| content (image) | `subtext` | text | — | label under the image; triggers compact QR sizing |
| content (image) | `items` | list | — | optional spec bullets under the image |
| content (list) | `items` | list | required | bullet lines |
| content (code) | `text` | text | required | verbatim code |
| content (code) | `language` | hljs lang | `text` | syntax highlighting (yaml, python, go…) |
| content (paragraph) | `text` | text | required | paragraph body |

## Best at
- Comparisons: local vs cloud, before/after, options A/B/C
- "My reasons" + "Agenda" pairs
- Labeled image rows (QR codes, product shots): image + subtext + `align=center`
- Any content where PARALLELISM is the point

## Avoid for
- Strict sequences the audience must follow top-to-bottom → `row-groups` or `code-steps`
- 5+ columns → spreadsheet; split into two slides
- One column with content and one empty → just a list, use `title-rows`

## Content schema
```jsonc
{ "layout": "columns",
  "content": {
    "columns": [
      { "title": "Local",
        "content": { "type": "list", "items": ["Models", "Concurrency"] } },
      { "title": "Cloud",
        "content": { "type": "list", "items": ["Black box", "Slow"] } },
      { "content": { "type": "image", "image": "rtx-5090",
                     "subtext": "32GB VRAM · Dense + fast" },
        "align": "center",            // center this column's zones
        "weight": 2 }                 // twice as wide as the others
    ],
    "width": "66%",                   // container width (default 66%)
    "reveal": "step" } }              // all (default) | step
```

## CLI args
```
slide.py --talk TALK add --layout columns \
  --col "type=list;title=Local;items=a|b|c" \
  --col "type=image;image=rtx-5090;subtext=32GB VRAM;align=center" \
  [--weight 1 2] [--width "66%"] [--reveal all|step]
```
Column spec syntax: `key=value` pairs separated by `;`; items separated by `|`. Values may contain commas and extra `=`. Code columns accept `language=yaml` etc. — include it or the panel renders as plain text with no syntax highlighting.

## Mirego examples
s4 (two lists):
```jsonc
{ "id": 4, "layout": "columns",
  "content": {
    "columns": [
      { "title": "Why local",
        "content": { "type": "list", "items": ["Love OSS", "Hate vendor lock-in", "Find labs irresponsible"] } },
      { "title": "Agenda",
        "content": { "type": "list", "items": ["1 · My Journey", "2 · Why Local AI", "3 · Superpowerize your OS"] } }
    ],
    "width": "66%" },
  "title": "My Motivation for Local AI" }
```
s47 (QR row — image + subtext + center):
```jsonc
{ "id": 47, "layout": "columns",
  "content": {
    "columns": [
      { "content": { "type": "image", "image": "qr-squid-os", "subtext": "Squid-OS" }, "align": "center" },
      { "content": { "type": "image", "image": "qr-rig-stack", "subtext": "Rig-Stack" }, "align": "center" },
      { "content": { "type": "image", "image": "qr-linkedin", "subtext": "Connect with me" }, "align": "center" } ] },
  "title": "Stop Renting. Join the Rabbit Hole." }
```
