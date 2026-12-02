---
name: marketing
description: Writes the external-facing marketing block for a talk into talk.json meta.marketing via a validated CLI. Reads the draft's shaped meta (audience, goal, core message) + talk title, proposes a 2-3 sentence hook in the audience's voice, and on approval writes it with event context (name, date, place, host, url). This is THE text the mini website event page, social posts and banners consume. Use when a talk needs its promo copy, an event page block, or banner text.
allowed-tools: bash read_file
---

## Overview
The marketing block is the ONLY external-facing copy for a talk — event page, social post, banner. It lives at `talk.json meta.marketing` and is written EXCLUSIVELY through this skill's CLI (`marketing.py set`). No hand-editing of talk.json, ever.

Inputs it reads (never modifies):
- `talks/<name>/draft.md` meta — audience, goal, core message (the shaped strategy)
- `talks/<name>/talk.json` — title (+ existing meta if any)
- `profile/profile.json` — only to know who is speaking (name), never to copy bio text

## The Message — hard rules
- **2-3 sentences max.** Warns above 4. This is a hook, not an abstract.
- **Audience POV.** "You'll see…" / "Find out how…" — what THEY get, not what the speaker did.
- **Plain language, no jargon.** If a non-engineer wouldn't say it, cut it.
- **Must stand alone.** Event name/date/place are NOT in the message — they live in `meta.marketing.event` and the consumer appends them.
- **Derived, not invented.** The message must be traceable to the draft's core message + goal + audience. If the draft meta is empty or weak, STOP and go back to @skill:draft first — do not brainstorm strategy here.

## Workflow
1. **Read inputs:** `read_file` the draft.md Meta section + talk.json title. If draft meta (audience/goal/core message) is missing or empty → tell the user to finish the draft first. Stop.
2. **Propose** the message in plain text (2-3 sentences) + the event facts you'll attach. End with "Sound good?" — NEVER write before approval.
   - Offer 2 variants if the first feels flat (one punchy, one informative).
3. **On approval, execute:**
   ```
   python3 <skill-folder>/scripts/marketing.py --talk talks/<name> set \
     --message "<approved text>" \
     [--event-name "..."] [--date "..."] [--place "..."] [--host "..."] [--url "..."]
   ```
   The CLI schema-validates and saves. Report what was written.
4. **Show on request:** `marketing.py --talk talks/<name> show`

## Event facts
Collect from the user or an existing source (e.g. an event website) — never guess dates or addresses. All five fields optional; attach only what is known. If the talk has no event (internal, unconference lightning talk), set the message alone.

## Rules
- Write path is ONE: `marketing.py set`. Never edit talk.json by hand for this field.
- Never invent event facts (date, place, host, url) — ask or verify.
- Never let the message exceed 3 sentences to "be safe" — short and sharp beats complete and boring.
- Speaker identity is NOT in the message (the consumer knows who is speaking from profile.json). Exception: a named keynote where "with <name>" is part of the hook — only if the user asks.
- Re-running `set` overwrites the whole block (idempotent).

## Output Format (proposal)
```
### 📣 Marketing — <talk title>

**Message (2-3 sentences):**
> <proposed text>

**Event facts:**
- Name: ...
- Date: ...
- Place: ...
- Host: ...
- URL: ...

Sound good?
```

## Resources
| File | Description |
|---|---|
| `scripts/marketing.py` | CLI: `set` (write meta.marketing, schema-validated) / `show` (print current block). |
