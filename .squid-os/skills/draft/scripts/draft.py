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
  visual:            (optional — one line per image candidate)
  * <what to show and why>
  notes:             (2-5 bullets, plain speech → speaker notes)
  * <thought>

Workflow:
1. init --template 10min|30min → creates draft.md from template
2. Edit draft.md freely (brainstorm with the AI coach)
3. Locking is AI-DRIVEN (no script): the AI proposes each beat as a slide in
   plain language, the user agrees/adjusts, then the AI calls slide.py /
   notes.py / assets.py directly to create it. See SKILL.md §3.
4. After locking, talk.json is authoritative — edit via the other skills.

Usage:
  draft.py --talk TALK init [--template 10min|30min]
  draft.py --talk TALK show
"""

import argparse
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


def main():
    parser = argparse.ArgumentParser(description="Draft skill CLI")
    parser.add_argument("--talk", required=True)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="Create draft.md from template")
    p.add_argument("--template", choices=["10min", "30min"], default="30min")
    p.add_argument("--force", action="store_true", help="Overwrite existing draft")

    sub.add_parser("show", help="Display draft.md")

    args = parser.parse_args()
    {"init": cmd_init, "show": cmd_show}[args.cmd](args)


if __name__ == "__main__":
    main()
