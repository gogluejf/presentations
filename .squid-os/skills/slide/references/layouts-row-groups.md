# Layout: row-groups

Lines grouped into visual clusters. Tight spacing inside a group, big gap between groups. Each group can be one reveal step.

## What it renders
- Centered stacked rows (`.rows-body`, full content zone)
- Each **group** = a `<span class="row-group">` block (padding-bottom 48px between groups)
- Each **line** = a `<p class="row-line row-STYLE">` (max-width 100%, white-space nowrap — long lines overflow, keep them short)
- Line styles (the `style` key):
  | style | class | look |
  |---|---|---|
  | `title` | `.row-title` | 36px bold |
  | `code` | `.row-code` | 36px mono |
  | `subtle` | `.row-subtle` | 32px dim |
  | `text` | `.row-text` | 40px normal (default for unknown styles) |
  | `bigtitle` | `.row-bigtitle` | 48px bold |
- Reveal: `all` (default) | `step` — with `step`, every group AFTER THE FIRST is a fragment (appears on keypress). Group 1 is always visible.

## Options (full list)
| Where | Key | Values | Default | Effect |
|---|---|---|---|---|
| content | `groups` | list of `{lines: [...]}` | required | the groups |
| content | `reveal` | `all` \| `step` | `all` | step = per-group reveal |
| line | `style` | title/code/subtle/text/bigtitle | `text` | sizing/color per line |
| line | `text` | text | required | supports markup markers |

## Best at
- Content the audience READS/SCANS: spec sheets, environment dumps — header line + related detail lines as one cluster
- Anything with natural grouping logic (OS info, skills list, projects…)

**vs title-rows:** reads/scans with grouping → here; statements the audience should feel → `title-rows`.

## Avoid for
- Flat lists with no grouping → `columns` or `title-rows`
- More than ~5 groups → wall of text; split the slide
- Lines longer than ~40 chars → they overflow (nowrap); shorten or use `code-steps`

## Content schema
```jsonc
{ "layout": "row-groups",
  "content": {
    "groups": [
      { "lines": [
        { "style": "title",  "text": "[OS]" },
        { "style": "code",   "text": "os: linux · arch: amd64" },
        { "style": "subtle", "text": "[~/src/squid-os|gold] (git)" } ] },
      { "lines": [
        { "style": "title", "text": "[Skills]" },
        { "style": "text",  "text": "browser-use · plan-runner" } ] }
    ],
    "reveal": "step" } }
```

## CLI args
```
slide.py --talk TALK add --layout row-groups \
  --line "style=title;text=[OS]" \
  --line "style=code;text=os: linux" \
  --new-group \
  --line "style=title;text=[Skills]" \
  [--reveal step]
```
- One `--line` = one visible row; repeat for more lines in the SAME group
- `--new-group` starts the next group (one reveal step each with `--reveal step`)
- Every group needs at least one line

## Mirego example (s34)
```jsonc
{ "id": 34, "layout": "row-groups",
  "content": {
    "groups": [
      { "lines": [ { "style": "title", "text": "[OS]" },
                   { "style": "code",  "text": "os: linux · arch: amd64" } ] },
      { "lines": [ { "style": "title", "text": "[Working Directory]" },
                   { "style": "code",  "text": "[~/src/squid-os|gold] (git)" } ] } ],
    "reveal": "step" },
  "title": "Your Environment" }
```
