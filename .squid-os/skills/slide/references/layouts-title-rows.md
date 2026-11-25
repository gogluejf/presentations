# Layout: title-rows

Section break or 1-3 big centered lines. No slide title of its own — the lines ARE the content.

## What it renders
- Centered stacked lines (`.break-body`, dead-center on the slide)
- Each row = a `<span>` at 67px, bold, line-height 1.35
- Row 1 is always visible; with `reveal: step`, rows 2+ are gold fragments (appear on keypress)
- NO `h2` title is rendered — this layout has no title zone (the rows carry everything)

## Options (full list)
| Where | Key | Values | Default | Effect |
|---|---|---|---|---|
| content | `rows` | list of text | required | 1-3 big lines (markup supported) |
| content | `reveal` | `all` \| `step` | `all` | step = rows 2+ appear as gold fragments |

## Best at
- ANY statement the audience should FEEL, not read: section breaks ("PART 2 · WHY LOCAL AI"), punchlines, single big statements (this layout replaced the old `title` layout)
- A 2-3 line thesis between sections
- Before/after pairs shown one at a time (`step`)

**vs row-groups:** feels → here; reads/scans with grouping or hierarchy → `row-groups`.

## Avoid for
- More than 3 lines → wall of text; use `row-groups`
- Lines that need grouping/hierarchy → `row-groups`
- Any supporting visual → `columns` / `single-image`

## Content schema
```jsonc
{ "layout": "title-rows",
  "content": {
    "rows": [
      "PART 2",
      "[Why Local AI|gold]"
    ],
    "reveal": "step" } }
```

## CLI args
```
slide.py --talk TALK add --layout title-rows \
  --row "PART 2" --row "Why Local AI" [--reveal step]
```

## Mirego example (s15)
```jsonc
{ "id": 15, "layout": "title-rows",
  "content": {
    "rows": ["The Cloud Is a Rental", "[Your OS Should Own Your Models|gold]"],
    "reveal": "step" },
  "title": "" }
```


## Title handling
The slide's `title` field is REAL (first row, markers stripped; explicit
`--title` wins). The renderer does NOT print it as an h2 — the rows ARE the
slide. CSS `.break-body` slides simply never show `h2.tl-title`. This keeps
companion/draft/search working with a genuine title, no per-artifact hacks.
