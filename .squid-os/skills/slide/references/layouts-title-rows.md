# Layout: title-rows

1-3 big centered lines. The section-break pattern (often with background variant B).

## What it renders
- 1-N large centered lines, stacked with generous spacing
- Each line supports inline markup (`[word|gold]` etc.)
- Reveal: all | step — step is typical for breaks (line 1 lands, then the payoff line)

## Best at
- Section breaks: "I left my CTO role …to explore AI full time"
- One or two big statements that need to breathe
- Payoff lines where the SECOND line is the punchline (use step reveal)

## Avoid for
- More than 3 lines → wall of text; that's `row-groups`
- Lines that are actually list items (parallel, not sequential) → `columns`
- A slide with only a title and nothing else → that's `title`

## Content schema
```jsonc
{ "layout": "title-rows",
  "content": { "rows": ["I left my CTO role", "[…to explore AI full time|gold]"],
               "reveal": "all | step" } }
```

## CLI args
```
slide.py --talk TALK add --layout title-rows --row "line one" --row "line two" [--reveal all|step]
```

## Mirego example (s3)
```jsonc
{ "id": 3, "layout": "title-rows",
  "content": { "rows": ["I left my CTO role", "[…to explore AI full time|gold]"],
               "reveal": "step" },
  "title": "I left my CTO role …to explore AI full time",
  "notes": ["Left to explore AI full time", "Not a hobby — this is the job now"] }
```
