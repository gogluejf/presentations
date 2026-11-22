#!/usr/bin/env python3
"""Notes skill CLI — manage speaker notes per slide.

Usage:
  notes.py add --slide N --text "note line"
  notes.py edit --slide N --index I --text "new text"
  notes.py remove --slide N --index I
  notes.py show [--slide N]
  notes.py from-draft --beat N --slide M
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent.parent / "engine" / "lib"))
import talk_json as tj


def cmd_add(args):
    data = tj.load(args.talk)
    tj.add_note(data, args.slide, args.text)
    tj.save(args.talk, data)
    print(f"Added note to slide {args.slide}")


def cmd_edit(args):
    data = tj.load(args.talk)
    slide = tj.get_slide(data, args.slide)
    notes = slide.get("notes", [])
    if args.index < 0 or args.index >= len(notes):
        print(f"Note index {args.index} out of range (0..{len(notes)-1})", file=sys.stderr)
        sys.exit(1)
    notes[args.index] = args.text
    tj.save(args.talk, data)
    print(f"Edited note {args.index} on slide {args.slide}")


def cmd_remove(args):
    data = tj.load(args.talk)
    slide = tj.get_slide(data, args.slide)
    notes = slide.get("notes", [])
    if args.index < 0 or args.index >= len(notes):
        print(f"Note index {args.index} out of range", file=sys.stderr)
        sys.exit(1)
    notes.pop(args.index)
    tj.save(args.talk, data)
    print(f"Removed note {args.index} from slide {args.slide}")


def cmd_show(args):
    data = tj.load(args.talk)
    if args.slide:
        slide = tj.get_slide(data, args.slide)
        notes = slide.get("notes", [])
        print(f"Slide {args.slide}: {slide.get('title', '(no title)')}")
        for i, n in enumerate(notes):
            print(f"  {i+1}. {n}")
    else:
        for s in data["slides"]:
            notes = s.get("notes", [])
            if notes:
                print(f"--- Slide {s['id']}: {s.get('title', '')} ---")
                for n in notes:
                    print(f"  {n}")
                print()


def cmd_from_draft(args):
    """Copy a draft beat's text as the initial note for a slide."""
    import json
    draft_path = Path(args.talk) / "draft.json"
    if not draft_path.exists():
        print("No draft.json found", file=sys.stderr)
        sys.exit(1)
    draft = json.loads(draft_path.read_text())
    if args.beat < 1 or args.beat > len(draft["beats"]):
        print(f"Beat {args.beat} out of range (1..{len(draft['beats'])})", file=sys.stderr)
        sys.exit(1)
    beat_text = draft["beats"][args.beat - 1]["text"]
    data = tj.load(args.talk)
    tj.add_note(data, args.slide, beat_text)
    tj.save(args.talk, data)
    print(f"Copied beat {args.beat} → slide {args.slide} notes")


def main():
    parser = argparse.ArgumentParser(description="Notes skill CLI")
    parser.add_argument("--talk", required=True)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("add")
    p.add_argument("--slide", type=int, required=True)
    p.add_argument("--text", required=True)

    p = sub.add_parser("edit")
    p.add_argument("--slide", type=int, required=True)
    p.add_argument("--index", type=int, required=True)
    p.add_argument("--text", required=True)

    p = sub.add_parser("remove")
    p.add_argument("--slide", type=int, required=True)
    p.add_argument("--index", type=int, required=True)

    p = sub.add_parser("show")
    p.add_argument("--slide", type=int, default=None)

    p = sub.add_parser("from-draft")
    p.add_argument("--beat", type=int, required=True)
    p.add_argument("--slide", type=int, required=True)

    args = parser.parse_args()
    {"add": cmd_add, "edit": cmd_edit, "remove": cmd_remove,
     "show": cmd_show, "from-draft": cmd_from_draft}[args.cmd](args)


if __name__ == "__main__":
    main()
