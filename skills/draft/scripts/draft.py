#!/usr/bin/env python3
"""Draft skill CLI — manage the talk draft (beats + notes, story stage).

Usage:
  draft.py new --title "Talk title" [--goal "one sentence"]
  draft.py add-beat --text "beat text" [--type story|claim|transition] [--after N]
  draft.py move --from N --to M
  draft.py remove --beat N
  draft.py show
  draft.py advise
"""

import argparse
import json
import os
import sys
from pathlib import Path

# Shared lib
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent / "engine" / "lib"))
import talk_json as tj

DRAFT_FILE = "draft.json"


def _draft_path(talk_dir):
    return Path(talk_dir) / DRAFT_FILE


def _load_draft(talk_dir):
    p = _draft_path(talk_dir)
    if not p.exists():
        print(f"No draft in {talk_dir}. Run: draft.py new --title ...", file=sys.stderr)
        sys.exit(1)
    with open(p) as f:
        return json.load(f)


def _save_draft(talk_dir, draft):
    p = _draft_path(talk_dir)
    with open(p, "w") as f:
        json.dump(draft, f, indent=2, ensure_ascii=False)
        f.write("\n")


def cmd_new(args):
    talk_dir = Path(args.talk)
    talk_dir.mkdir(parents=True, exist_ok=True)
    draft = {
        "title": args.title,
        "goal": args.goal or "",
        "beats": []
    }
    _save_draft(talk_dir, draft)
    print(f"Created draft: {talk_dir / DRAFT_FILE}")
    print(f"Title: {args.title}")
    if args.goal:
        print(f"Goal: {args.goal}")


def cmd_add_beat(args):
    talk_dir = Path(args.talk)
    draft = _load_draft(talk_dir)
    beat = {"text": args.text, "type": args.type or "story"}
    if args.after is not None:
        draft["beats"].insert(args.after, beat)
    else:
        draft["beats"].append(beat)
    _save_draft(talk_dir, draft)
    print(f"Added beat {len(draft['beats'])}: {args.text[:60]}")


def cmd_move(args):
    talk_dir = Path(args.talk)
    draft = _load_draft(talk_dir)
    beats = draft["beats"]
    if args.from_idx < 0 or args.from_idx >= len(beats):
        print(f"Beat index {args.from_idx} out of range (0..{len(beats)-1})", file=sys.stderr)
        sys.exit(1)
    item = beats.pop(args.from_idx)
    beats.insert(args.to_idx, item)
    _save_draft(talk_dir, draft)
    print(f"Moved beat to position {args.to_idx}")


def cmd_remove(args):
    talk_dir = Path(args.talk)
    draft = _load_draft(talk_dir)
    beats = draft["beats"]
    if args.beat_idx < 0 or args.beat_idx >= len(beats):
        print(f"Beat index {args.beat_idx} out of range", file=sys.stderr)
        sys.exit(1)
    removed = beats.pop(args.beat_idx)
    _save_draft(talk_dir, draft)
    print(f"Removed: {removed['text'][:60]}")


def cmd_show(args):
    talk_dir = Path(args.talk)
    draft = _load_draft(talk_dir)
    print(f"# {draft['title']}")
    if draft.get("goal"):
        print(f"Goal: {draft['goal']}")
    print()
    for i, b in enumerate(draft["beats"]):
        tag = f"[{b['type']}]" if b.get("type") else ""
        print(f"  {i+1}. {tag} {b['text']}")
    print(f"\n{len(draft['beats'])} beats")


def cmd_advise(args):
    talk_dir = Path(args.talk)
    draft = _load_draft(talk_dir)
    beats = draft["beats"]
    print(f"=== Story Advisor: {draft['title']} ===\n")
    print(f"Beats: {len(beats)}")
    if not draft.get("goal"):
        print("⚠ No goal set. What's the ONE sentence they should remember?")
    types = [b.get("type", "story") for b in beats]
    claims = types.count("claim")
    transitions = types.count("transition")
    stories = types.count("story")
    print(f"  story: {stories}, claim: {claims}, transition: {transitions}")
    if claims == 0:
        print("⚠ No claims marked. Which beats need proof (demos)?")
    if len(beats) > 0:
        print(f"\nFirst beat: \"{beats[0]['text'][:80]}\"")
        print(f"Last beat:  \"{beats[-1]['text'][:80]}\"")
        if draft.get("goal") and beats[-1]["text"].lower() != draft["goal"].lower():
            print("⚠ Last beat ≠ goal. Ending should land the one-sentence goal.")
    print("\nQuestions to ask yourself:")
    print("  - What did they believe before? What should they believe after?")
    print("  - Which beat is the turning point? Does it land?")
    print("  - Read each beat aloud — where do you stumble?")


def main():
    parser = argparse.ArgumentParser(description="Draft skill CLI")
    parser.add_argument("--talk", required=True, help="Path to talk directory")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("new")
    p.add_argument("--title", required=True)
    p.add_argument("--goal", default=None)

    p = sub.add_parser("add-beat")
    p.add_argument("--text", required=True)
    p.add_argument("--type", choices=["story", "claim", "transition"], default=None)
    p.add_argument("--after", type=int, default=None)

    p = sub.add_parser("move")
    p.add_argument("--from", dest="from_idx", type=int, required=True)
    p.add_argument("--to", dest="to_idx", type=int, required=True)

    p = sub.add_parser("remove")
    p.add_argument("--beat", type=int, required=True)

    sub.add_parser("show")
    sub.add_parser("advise")

    args = parser.parse_args()
    {"new": cmd_new, "add-beat": cmd_add_beat, "move": cmd_move,
     "remove": cmd_remove, "show": cmd_show, "advise": cmd_advise}[args.cmd](args)


if __name__ == "__main__":
    main()
