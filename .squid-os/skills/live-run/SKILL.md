---
name: live-run
description: "Talk-day operations for a live presentation: serve/stop/status the deck server, open chromium --app exactly once at talk start, answer mid-talk questions (where am I, what demo fires), and navigate the open deck (next/prev/jump to slide or topic) via the /step + /go converge API. The speaker dictates intent in their own words — any language — and the AI maps it to an action. Use during a talk or its rehearsal."
---

## Variables
- `<skill-folder>` — directory containing this SKILL.md (CLI: <skill-folder>/scripts/live.py)
- `<talk>` — talk folder name under talks/ (e.g. mirego, mcgill)
- `<port>` — server port (default 8470; check with status if unsure)

## Instructions
### 1. Talk start (before slide 1)
1. `live.py --talk <talk> serve [--port N]` — starts the daemonized server IF NOT ALREADY RUNNING (idempotent: if it's live, it just says "already live" and does nothing) AND opens chromium --app exactly once at talk start. Never run server.py directly, never foreground, and never call a generic `open` tool during iteration or rebuilds.
2. `live.py --talk <talk> status` — confirm running + HTTP OK.
3. Load this skill once at talk start; it stays in context for the whole talk.

**Reset (ONLY on explicit request):** "restart the presentation", "reset the deck", "start over from slide 1" → `live.py --talk <talk> reset` — kills the server, starts it fresh, and jumps the open deck to slide 1. NEVER use reset as the default for "start <talk> deck" — that is `serve`. Reset only when the user explicitly asks to restart/restart-from-the-top a running presentation.

### 2. Mid-talk: "help me" / "where am I" / "what am I demoing?" (any language, any phrasing)
1. `live.py --talk <talk> current-slide` — returns the current slide number (via server `/state`).
2. `live.py --talk <talk> slide <n>` — prints title, notes, demos with full prompts.
3. Reply PUNCHY — max ~8 lines, glanceable in 5 seconds:
   - line 1: 📍 Slide N — Title
   - **Demos:** header, then numbered demo names only (e.g. "1. Panic game control") — NEVER show prompt text in the help readout
   - **Notes:** header, then bullet list with each note summarized to ≤5 words
   - one italic one-liner (joke/bridge for the audience), max 1 line
   - no demo on the slide → omit the Demos section entirely; say "no demo here — just talk" instead
   - something broken → one short ⚠️ line ("server not responding — is chromium open?")

### 3. Navigation — the speaker dictates intent in their own words (any language); map to an action and EXECUTE IMMEDIATELY
- "next" / "la suivante" / "pass to the next" → `live.py --talk <talk> next`
- "prev" / "back one" / "précédente" → `live.py --talk <talk> prev`
- "slide 15" / "go to 15" / "va à 15" → goto 15
- "jump to the tetris bit" / "go where we do qr" / "la partie sur les GPU" → `live.py search "<topic words>"`: exactly 1 match → goto it immediately; several matches → list them in ONE short line, ask which, then goto the chosen one.

**next/prev vs goto — use the right one:**
- Relative moves ("next", "prev", "one more", "back") → ALWAYS use `next`/`prev`. The server knows the current position and handles bounds. Never compute current±1 yourself.
- Absolute jumps ("slide 15", "go to 3", "first", "last") → use `goto N`. For "first"/"last" you need the total: run `current-slide` + read talk.json slide count, or just `goto 1` / `goto <total>`.
- If the speaker changes slides manually (keyboard, click) between your commands, `next`/`prev` always work off the live server position — no stale-state bug. `goto` with a hardcoded number is the only way to land wrong.
- NEVER ask for confirmation before navigating. The speaker's instruction IS the command. No "want me to go there?", no "shall I jump?" — just execute.
- Mechanics: `live.py --talk <talk> goto <n> [--port P]` POSTs to the deck server's `/go` endpoint; the open deck page polls `/state` every 200ms and converges on the target (slide, frag) itself. No window focus, no keystrokes, no reload. live.py then waits for `/state` to show confirmed before reporting success. If goto fails, check status first (server down?).
- `next`/`prev` hit the server's `/step` endpoint, which advances one fragment and falls through to the next/prev slide at the edges — computed server-side from the live target, immune to stale-state if the speaker navigated manually between commands.

### 4. Demos mid-talk
- "trigger the demo" / "do the demo" / "lance le démo" / "go" → take the current slide's first un-fired demo, prompt 1. EXECUTE it with your own tools (bash for terminal prompts, browser-use for browser prompts, open for files) — exactly like a user prompt. live.py never spawns anything.
- "more" / "next step" / "encore" → next prompt of the same demo; when exhausted, next demo's prompt 1.
- Track position within the talk from context; if lost, re-run current-slide.

### 5. Other intents
- "list the demos" / "when is the tetris bit again" → `live.py list-demos` (whole-talk rhythm: slide numbers + names)
- "is the server ok" / recovery → `live.py status`; if not running → serve again
- "restart the presentation" / "reset" / "start over from slide 1" (explicit) → `live.py --talk <talk> reset` — NEVER as default; only when explicitly requested
- Ambiguous intent → ask ONE short question, never guess navigation targets.

### 6. Talk end
`live.py --talk <talk> stop` — kill the server.


## Rules
- NO CONFIRMATION FOR NAVIGATION — when the speaker says next/prev/jump/go-to, execute immediately. The only time you ask is when search returns multiple matches and you genuinely can't tell which one they meant. Never say "want me to go there?" or "shall I jump?"
- The speaker's words are intent, not commands — any language, any phrasing; map to the closest action, ask ONE short question only when navigation target is ambiguous
- live.py NEVER spawns terminals/browsers/windows — demo prompts are executed by the AI with its own tools, exactly like user prompts
- Navigation goes through the /go + /step HTTP channels only — no xdotool key mashing, no URL typing, no window focus for nav
- current-slide uses the server's /state endpoint (no screenshots, no os-vision) — the deck page reports its real position (slide + fragment) continuously
- Punchy readback: max ~6 lines, glanceable in 5 seconds; never fabricate a demo cue; if broken, one short ⚠️ line
- Server lifecycle only via serve/stop/reset (daemonized wrapper scripts) — never run server.py directly or foreground. `serve` is idempotent (never kills a running instance); `reset` is the explicit restart and ONLY runs when the user explicitly asks for it
- Browser launch happens ONLY through `serve` at talk start; do not open additional browser windows after rebuilds, navigation, or slide changes. Tell the user to refresh the existing presentation window if needed.
