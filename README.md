# Presentations

One repo, two layers: a shared **engine** and one folder per **talk**.

```
presentations/
├── engine/                     ← shared machinery (write once)
│   ├── scripts/                ← local server + serve-talk.sh
│   ├── build/                  ← how to build a deck (Reveal.js rules, strategy)
│   └── template-deck/          ← index.html + css skeleton for new talks
└── talks/                      ← one self-contained folder per presentation
    ├── <talk-name>/
    │   ├── slides.md           ← content (source of truth)
    │   ├── notes.md            ← speaker notes per slide
    │   ├── demo.md             ← live demo cues
    │   ├── assets/images/      ← images for this talk
    │   └── deck/               ← nested git repo → GitHub Pages (published)
    │       ├── index.html
    │       ├── css/style.css
    │       └── images/         ← real files (copied from ../assets/images)
    ├── mirego/                 ← GenAI Mirego / squid-os deck (live)
    ├── mcgill/                 ← (empty, starting)
    └── terra-agentica/         ← (empty, starting)
```

## Rules
- `slides.md` is the source of truth. The deck is built from it, never edited by hand first.
- Build docs AND design system live in `engine/build/` (shared by all talks). If a talk needs a different look, it adds its own `design-system.md` that overrides the shared one.
- `deck/` is its own git repo with its own GitHub remote. The parent repo ignores all `talks/*/deck/`.
- Publishing = push `deck/` to its GitHub repo → GitHub Pages serves it. No server needed online.

## Serve a talk locally

**The ONLY way to start/stop the server** — never run `server.py` directly, and never run it in the foreground:

```bash
./engine/scripts/serve-talk.sh mirego        # start (background, port 8470)
./engine/scripts/serve-talk.sh mcgill 9000   # start on custom port
./engine/scripts/talk-status.sh mirego       # is it running? + HTTP check
./engine/scripts/stop-talk.sh mirego         # stop
```

Rules that keep this from breaking:
- `serve-talk.sh` daemonizes: kills any previous instance, writes `/tmp/serve-deck-<talk>.pid`, logs to `/tmp/serve-deck-<talk>.log`, and **returns immediately**. It is safe to re-run.
- Never `python3 engine/scripts/server.py ...` by hand — without the wrapper there is no PID file, no log, and if an AI tool runs it, the call hangs until the server dies.
- One server per port. If two talks must run at once, give them different ports.
- The server serves `talks/<talk>/deck/` only. That folder must exist (for new talks, copy `engine/template-deck/` first).

Then open the deck: `chromium --app=http://localhost:8470`.

## AI assistant protocol (during a talk)
1. Start the server (`serve-talk.sh <talk>`).
2. Open `chromium --app=http://localhost:<port>`.
3. Load the `os-vision` skill — screenshot the presentation window to identify the current slide.
4. On "help me" / "what am I demoing?": screenshot → read slide number/title → look up `demo.md` (primary), `slides.md` + `notes.md` (secondary) → reply with punchy demo bullets + a one-liner joke. Never fabricate; if no cue exists, say so.

## Starting a new talk
1. `cp -r engine/template-deck talks/<name>/deck` (then strip .tpl suffixes)
2. Create `slides.md`, `notes.md`, `demo.md`, `assets/images/` (design system is shared in `engine/build/`)
3. `cd talks/<name>/deck && git init && git remote add origin git@github.com:...`
