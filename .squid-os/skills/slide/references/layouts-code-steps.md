# Layout: code-steps

A conversation/command sequence revealed step by step. One dark code panel; each chunk is a fragment that appears on keypress.

## What it renders
- ONE `.code-body` panel (left/right 96px insets, top 145px, height 815px — matches original s14 geometry)
- Dark bg `#1a1218`, mono 26px, line-height 1.4, cream text (`var(--title)`)
- Each **chunk** = one reveal step. A chunk may start with a `## header` line → rendered bold gold, followed by its bullet lines (keeps related lines grouped)
- Lines within a chunk are joined with `<br>` (each bullet = its own visual line)
- The whole block is EXCLUDED from highlight.js (footer script skips `.code-slide`) — so inline `` `code` `` markers render as plain `<code>` (gold, nowrap) and URLs never get shredded by hljs tokenization
- Reveal is always per-chunk: single chunk = static; multiple chunks = fragments in order

## Options (full list)
| Where | Key | Values | Default | Effect |
|---|---|---|---|---|
| content | `chunks` | list of text blocks | required | each block = one step |
| content | `reveal` | `step` \| `all` | `step` | `step` = per-chunk fragments |
| content | `language` | any string | `text` | sets `class="language-X"` on the `<code>` (cosmetic only — hljs is skipped for this layout) |
| chunk text | `## header` | first line | — | bold gold group header inside the chunk |
| chunk text | `` `code` `` | inline | — | gold mono span (no hljs) |
| chunk text | `[word\|color]` | inline | — | color spans (gold/orange/dim/green/red) |

## Best at
- AI chat transcripts (user prompt → AI reply → tool call → result)
- Command sequences the audience must WATCH build up
- Login flows, agent traces, terminal sessions

## Avoid for
- Static code the audience reads all at once → `columns` (code column) or `row-groups`
- More than ~4-5 chunks → too many keypresses; split the slide
- Long unbroken lines > ~70 chars → they wrap; keep bullets short

## Content schema
```jsonc
{ "layout": "code-steps",
  "content": {
    "chunks": [
      "[Me|orange]: do you see the file in your root folder?",
      "[>AI|dim]: Let me check.\n↳ [✓|green] [bash|orange] · ls -la [~/src/|gold]",
      "## You are a login expert\n• Open `https://foo.bar` and wait.\n• Type `jf` in username."
    ],
    "reveal": "step",
    "language": "markdown" } }
```

## CLI args
```
slide.py --talk TALK add --layout code-steps \
  --chunk "line one" \
  --chunk "## Header\n• bullet one\n• bullet two" \
  [--reveal step] [--language markdown]
```
Each `--chunk` = one reveal step. Use `\n` inside the chunk string for line breaks.

## Mirego examples
s14 (chat transcript, 4 chunks):
```jsonc
{ "id": 14, "layout": "code-steps",
  "content": {
    "chunks": [
      "[Me|orange]: do you see the file in your root folder?",
      "[>AI|dim]: Let me check the root of the working directory.",
      "↳ [✓|green] [bash|orange] · ls -la [~/src/squid-os/|gold] | head -30",
      "[>AI|dim]: Yes — I can see the contents of [~/src/squid-os/|gold]." ],
    "reveal": "step", "language": "text" },
  "title": "Your OS, Superpowerized" }
```
s32 (agent prompt, 2 chunks with headers):
```jsonc
{ "id": 32, "layout": "code-steps",
  "content": {
    "chunks": [
      "## You are a login filler page expert\n• Open `https://foo.bar` and wait for full page load.\n• Focus the username field, type `jf`.",
      "## You are a foo.bar expert\n• Run `~/login.go` to open a session." ],
    "reveal": "step", "language": "markdown" },
  "title": "The Agent Prompt" }
```
