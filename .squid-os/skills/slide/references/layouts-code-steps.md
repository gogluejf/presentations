# Layout: code-steps

N text/code chunks revealed one at a time. Built for conversations and command sequences.

## What it renders
- Stacked chunks, each revealed on keypress (step reveal is the point of this layout)
- Chunks support inline markup: speaker labels (`[Me|orange]:`, `[>AI|dim]:`), tool names in code style, status marks (`[✓|green]`)
- Optional `language` for syntax highlighting when chunks are real code (default "text")
- Monospace-friendly rendering; whitespace preserved

## Best at
- AI conversation transcripts (user → AI → tool call → result)
- Command sequences the audience should watch happen in order
- "Watch what happened" storytelling where ORDER is the argument

## Avoid for
- Static code the audience reads all at once → `row-groups` or `custom`
- More than ~5 chunks → the slide drags; split into two slides
- Content with no sequence logic → that's just a list, use `columns`

## Content schema
```jsonc
{ "layout": "code-steps",
  "content": { "chunks": ["chunk one", "chunk two"],
               "reveal": "all | step",      // step = per chunk (the norm here)
               "language": "text" } }       // optional syntax-highlighting language
```

## CLI args
```
slide.py --talk TALK add --layout code-steps --chunk "..." [--chunk "..."]* [--reveal all|step] [--language LANG]
```

## Mirego example (s14)
```jsonc
{ "id": 14, "layout": "code-steps",
  "content": {
    "chunks": [
      "[Me|orange]: do you see the file in your root folder?",
      "[>AI|dim]: Let me check the root of the working directory.",
      "↳ [✓|green] [bash|orange] · ls -la ~/src/squid-os/ | head -30",
      "[>AI|dim]: Yes — I can see the contents of ~/src/squid-os/."
    ],
    "reveal": "step",
    "language": "text" },
  "title": "I Gave Tools, It Became Self-Aware" }
```
Color encoding used across Mirego: orange = human/local, dim = machine/cloud, green = success.
