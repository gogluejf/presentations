# Layout: row-groups

Lines grouped into visual clusters. Tight spacing inside a group, bigger gap between groups. Whole stack centered on the page. No boxes.

## What it renders
- N groups; each group = 1-N lines
- Line styles: `title` | `text` | `subtle` | `code` (code = mono font + code color)
- Inline markup works in every line
- Reveal: all | step — step reveals per GROUP (the norm when groups build an argument)

## Best at
- "Feature → payoff" pairs: a code-style line followed by a subtle explanation line
- Building an argument in 2-4 visual beats that are TIGHTER than full slides but looser than one list
- Mixed typography moments (code + prose + emphasis) without boxes or cards

## Avoid for
- Flat lists with no grouping logic → `columns`
- Long conversations (5+ steps) → `code-steps`
- More than ~4 groups → the slide is overloaded; split it

## Content schema
```jsonc
{ "layout": "row-groups",
  "content": {
    "groups": [
      { "lines": [ { "style": "code",   "text": "`bash` · `read` · `write` · `edit`" },
                   { "style": "subtle", "text": "all it needs to code" } ] },
      { "lines": [ { "style": "code",   "text": "`[open|gold]`" },
                   { "style": "text",   "text": "[changes your entire OS experience|gold]" } ] }
    ],
    "reveal": "all | step" } }        // step = per group
```

## CLI args
```
slide.py --talk TALK add --layout row-groups \
  --line "style=code;text=\`bash\` · \`read\`" \
  --line "style=subtle;text=all it needs to code" \
  --new-group \
  --line "style=text;text=next group line" \
  [--reveal all|step]
```
One `--line` = one visible row; repeat for more lines in the same group; `--new-group` starts the next group (= one reveal step).

## Mirego example (s34)
```jsonc
{ "id": 34, "layout": "row-groups",
  "content": {
    "groups": [
      { "lines": [ { "style": "code",   "text": "`bash` · `read` · `write` · `edit`" },
                   { "style": "subtle", "text": "all it needs to code" } ] },
      { "lines": [ { "style": "code",   "text": "`[open|gold]`" },
                   { "style": "text",   "text": "[changes your entire OS experience|gold]" } ] }
    ],
    "reveal": "step" },
  "title": "Fewer Tools Are Better" }
```
