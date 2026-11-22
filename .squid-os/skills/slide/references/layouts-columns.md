# Layout: columns

2-4 parallel things side by side. Each column carries EITHER a list OR an image; both support optional title; images also optional subtext.

## What it renders
- N flex columns sharing the slide width (optional container `width`, e.g. "66%")
- List columns: optional title + bulleted items (left-aligned)
- Image columns: optional over-title + image + optional subtext below
- Columns align on shared grid rows (titles line up across columns)
- Optional per-column flex weights
- Reveal: all | step (step = columns appear one by one, left to right)

## Best at
- Comparisons: local vs cloud, before vs after, options A/B/C
- "My reasons" + "Agenda" pairs
- Any content where PARALLELISM is the point

## Avoid for
- Strict sequences the audience must follow top-to-bottom → `row-groups` or `code-steps`
- 5+ columns → it becomes a spreadsheet; split into two slides
- One column with content and one empty → that's just a list, use `title-rows`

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
                     "title": "RTX 5090",
                     "subtext": "32GB VRAM · Dense + fast" } }
    ],
    "width": "66%",            // optional container width (default 66%)
    "reveal": "all | step" } }
```

## CLI args
```
slide.py --talk TALK add --layout columns \
  --col "type=list;title=Local;items=a|b|c" \
  --col "type=image;image=rtx-5090;title=RTX 5090;subtext=32GB VRAM" \
  [--weight 1 2] [--width "66%"] [--reveal all|step]
```
Column spec syntax: `key=value` pairs separated by `;`; items separated by `|`. Values may contain commas and extra `=`. Code columns accept an optional `language=` key (e.g. `language=yaml`) — include it or the panel renders as plain text with no syntax highlighting.

## Mirego example (s4)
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
