# Layout: title

One statement, nothing else. The single most minimal layout.

## What it renders
- A centered `<h2 class="big">` (64px) in the middle of an empty slide
- No body content, no image, no footer elements beyond the standard slide footer
- The slide's `title` field is IGNORED — the statement lives in `content.title`

## Options (full list)
| Where | Key | Values | Default | Effect |
|---|---|---|---|---|
| content | `title` | text | required | the big centered statement (supports markup) |

That's it. No reveal, no other keys.

## Best at
- A single claim that needs the whole screen to land ("Local is 20x faster")
- A section punchline between denser slides
- A question you're about to answer on the next slide

## Avoid for
- Anything with supporting content → `title-rows` or `columns`
- More than one idea → this layout has no room for a second thought

## Content schema
```jsonc
{ "layout": "title",
  "content": { "title": "Local AI Is [Not a Toy|gold]" } }
```

## CLI args
```
slide.py --talk TALK add --layout title --title "Local AI Is Not a Toy"
```
Note: `--title` here populates `content.title` (the big line). The slide-level title is set from the same value.

## Mirego example
```jsonc
{ "id": 15, "layout": "title",
  "content": { "title": "So Why Does Everyone Say Local Is Slower?" },
  "title": "So Why Does Everyone Say Local Is Slower?" }
```
