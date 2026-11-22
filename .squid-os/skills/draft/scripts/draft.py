#!/usr/bin/env python3
"""Draft skill CLI — manage the talk draft (working document, pre-slide stage).

The draft is a WORKING DOCUMENT for shaping the story before slides exist.
It is NOT the source of truth — talk.json is. The draft is scratch space:
- Meta: audience, goal, core message, demo strategy
- Story arc: high-level narrative guide
- Beats: ## title + type tag + notes bullets + optional visual list

Per-beat structure:
  ## Beat N: <keyword/title>
  type: story|claim|question|personal|transition
  visual:            (optional — one line per image candidate, max 3)
  * <what to show and why>
  demo:              (optional — one rough line of what live proof is needed, max 2;
                      NO prompt text — prompts belong to the demos skill)
  * <rough idea>
  notes:             (2-5 bullets, plain speech → speaker notes)
  * <thought>

Workflow:
1. init --template 10min|30min → creates draft.md from template
2. Edit draft.md freely (brainstorm with the AI coach)
3. parse → machine-readable view of the beats (for the AI during lock conversations)
4. Locking is AI-DRIVEN (no script): the AI proposes each beat as a slide in
   plain language, the user agrees/adjusts, then the AI calls slide.py /
   notes.py / assets.py / demos.py directly. See SKILL.md §3.
5. After locking, talk.json is authoritative — edit via the other skills.

Usage:
  draft.py --talk TALK init [--template 10min|30min]
  draft.py --talk TALK show
  draft.py --talk TALK parse
"""

import argparse
import json
import re
import sys
from pathlib import Path


TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "assets"


def _load_template(name):
    return (TEMPLATES_DIR / f"template_{name}.md").read_text()


def cmd_init(args):
    talk_dir = Path(args.talk)
    talk_dir.mkdir(parents=True, exist_ok=True)
    draft_path = talk_dir / "draft.md"

    if draft_path.exists() and not args.force:
        print(f"error: {draft_path} already exists. Use --force to overwrite.", file=sys.stderr)
        sys.exit(1)

    template = _load_template(args.template)
    draft_path.write_text(template)
    print(f"Created {draft_path} from {args.template} template")
    print("Edit it with the AI coach. When beats are solid, the AI locks them to talk.json (see SKILL.md §3).")


def cmd_show(args):
    talk_dir = Path(args.talk)
    draft_path = talk_dir / "draft.md"

    if not draft_path.exists():
        print(f"No draft found at {draft_path}. Run 'init' first.", file=sys.stderr)
        sys.exit(1)

    content = draft_path.read_text()
    print(content)


def _parse_draft(draft_text):
    """Parse draft.md into sections: [{title, type, visual, demo, notes, meta}]"""
    sections = []
    current = None
    field = None  # which sub-field we're in: 'visual', 'demo' or 'notes'

    for line in draft_text.split("\n"):
        # Any ## section closes the current one
        if line.startswith("## "):
            if current:
                sections.append(current)
            title = line[3:].strip()
            m = re.match(r'^Beat \d+: (.+)$', title)
            if m:
                title = m.group(1).strip()
            is_meta = title in ("Meta", "Beats") or title.startswith("Story Arc")
            current = {"title": title, "type": "", "visual": [], "demo": [], "notes": [], "meta": is_meta}
            field = None
            continue

        if not current:
            continue

        stripped = line.strip()
        if stripped.startswith("type:"):
            current["type"] = stripped[5:].strip()
            field = None
            continue
        if stripped == "visual:":
            field = "visual"
            continue
        if stripped == "demo:":
            field = "demo"
            continue
        if stripped == "notes:":
            field = "notes"
            continue

        # Bullets under visual/demo/notes (strip trailing ← comments)
        if stripped.startswith("* ") and field:
            item = stripped[2:].split("←")[0].strip()
            if item:
                current[field].append(item)
            continue

        # Other lines in meta sections
        if current.get("meta") and stripped:
            current.setdefault("bullets", []).append(stripped)

    if current:
        sections.append(current)

    return sections


def cmd_parse(args):
    talk_dir = Path(args.talk)
    draft_path = talk_dir / "draft.md"

    if not draft_path.exists():
        print(f"No draft found at {draft_path}. Run 'init' first.", file=sys.stderr)
        sys.exit(1)

    sections = _parse_draft(draft_path.read_text())
    beats = [s for s in sections if not s.get("meta")]
    out = []
    for i, b in enumerate(beats, 1):
        entry = {"beat": i, "title": b["title"], "type": b.get("type", "")}
        if b.get("visual"):
            entry["visual"] = b["visual"]
        if b.get("demo"):
            entry["demo"] = b["demo"]
        if b.get("notes"):
            entry["notes"] = b["notes"]
        out.append(entry)
    print(json.dumps(out, indent=2, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description="Draft skill CLI")
    parser.add_argument("--talk", required=True)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="Create draft.md from template")
    p.add_argument("--template", choices=["10min", "30min"], default="30min")
    p.add_argument("--force", action="store_true", help="Overwrite existing draft")

    sub.add_parser("show", help="Display draft.md")

    sub.add_parser("parse", help="Machine-readable view of beats (JSON)")

    args = parser.parse_args()
    {"init": cmd_init, "show": cmd_show, "parse": cmd_parse}[args.cmd](args)


if __name__ == "__main__":
    main()
