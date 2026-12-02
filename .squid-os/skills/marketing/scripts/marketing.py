#!/usr/bin/env python3
"""Marketing skill CLI — write the external-facing marketing block into talk.json.

The marketing block is what the mini website event page, social posts and
banners consume. It lives at talk.json meta.marketing:

    "meta": {
      "marketing": {
        "message": "2-3 sentence hook, audience POV",
        "event": { "name": "...", "date": "...", "place": "...", "host": "...", "url": "..." }
      }
    }

Usage:
  marketing.py --talk TALK set --message "..." [--event-name ...] [--date ...] [--place ...] [--host ...] [--url ...]
  marketing.py --talk TALK show
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent.parent / "engine" / "lib"))
import talk_json as tj


def _load(talk: str) -> dict:
    p = Path(talk) / "talk.json"
    if not p.exists():
        print(f"error: no talk.json at {p}. Run slide.py init first.", file=sys.stderr)
        sys.exit(1)
    return tj.load(talk)


def cmd_set(args):
    data = _load(args.talk)
    msg = args.message.strip()
    if not msg:
        print("error: --message is required", file=sys.stderr)
        sys.exit(1)
    # Discipline: 2-3 sentences max (warn, don't block)
    n_sentences = sum(1 for s in msg.replace("!", ".").replace("?", ".").split(".") if s.strip())
    if n_sentences > 4:
        print(f"warning: message looks like {n_sentences} sentences — keep it to 2-3", file=sys.stderr)

    meta = data.setdefault("meta", {})
    marketing = {"message": msg}
    event = {}
    if args.event_name:
        event["name"] = args.event_name
    if args.date:
        event["date"] = args.date
    if args.place:
        event["place"] = args.place
    if args.host:
        event["host"] = args.host
    if args.url:
        event["url"] = args.url
    if event:
        marketing["event"] = event
    meta["marketing"] = marketing

    tj.validate(data)
    tj.save(args.talk, data)
    print(f"Set meta.marketing ({len(msg)} chars" + (f", event: {event.get('name', '?')}" if event else "") + ")")


def cmd_show(args):
    data = _load(args.talk)
    m = (data.get("meta") or {}).get("marketing")
    if not m:
        print("(no marketing block yet)")
        return
    print(json.dumps(m, indent=2, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--talk", required=True, help="Talk directory (contains talk.json)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("set", help="Write meta.marketing into talk.json (schema-validated)")
    p.add_argument("--message", required=True, help="The 2-3 sentence hook, audience POV")
    p.add_argument("--event-name", default=None)
    p.add_argument("--date", default=None)
    p.add_argument("--place", default=None)
    p.add_argument("--host", default=None)
    p.add_argument("--url", default=None)

    sub.add_parser("show", help="Print the current meta.marketing block")

    args = ap.parse_args()
    {"set": cmd_set, "show": cmd_show}[args.cmd](args)


if __name__ == "__main__":
    main()
