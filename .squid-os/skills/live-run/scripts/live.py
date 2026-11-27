#!/usr/bin/env python3
"""Live-run skill CLI — talk-day operations.

Usage:
  live.py --talk TALK serve [--port 8470]      start server if not running (idempotent) + open chromium --app
  live.py --talk TALK reset [--port 8470]      restart the server from scratch AND jump the deck to slide 1
  live.py --talk TALK stop                     stop server
  live.py --talk TALK status                   running? + HTTP probe
  live.py --talk TALK current-slide            get current slide number from /state
  live.py --talk TALK slide N                  print slide N: title, notes, demos+prompts
  live.py --talk TALK goto N                   jump the open deck to slide N (via /go)
  live.py --talk TALK next                     advance one step: fragment, falling through to next slide (/step)
  live.py --talk TALK prev                     go back one step: fragment, falling through to prev slide (/step)
  live.py --talk TALK search "topic words"     find slides by title/content text
  live.py --talk TALK list-demos               whole-talk demo rhythm at a glance
"""

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent.parent / "engine" / "lib"))
import talk_json as tj

ENGINE_DIR = Path(__file__).resolve().parent.parent.parent.parent.parent / "engine"


def _norm_talk(talk: str) -> str:
    """Accept 'mcgill' or 'talks/mcgill' — return just the talk name."""
    p = Path(talk)
    if p.name == "talks":
        return p.parts[-1] if len(p.parts) > 1 else talk
    return p.name


def _open_in_chromium(url: str):
    """Open the deck in a Chromium app window. Skip if already open."""
    # A fresh talk-specific URL forces a real document load. Matching only
    # the port incorrectly reused the previous talk's already-loaded DOM.
    for binary in ("chromium", "chromium-browser"):
        path = shutil.which(binary)
        if not path:
            continue
        try:
            subprocess.Popen(
                [path, f"--app={url}"],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            print(f"opened {url} in chromium --app")
            return True
        except OSError:
            continue
    return False


def cmd_serve(args):
    talk_name = Path(args.talk).name
    script = ENGINE_DIR / "scripts" / "serve-talk.sh"
    result = subprocess.run(["bash", str(script), talk_name, str(args.port)],
                            capture_output=True, text=True)
    print(result.stdout.strip())
    if result.returncode != 0:
        print(result.stderr, file=sys.stderr)
        sys.exit(1)
    if args.open:
        url = f"http://localhost:{args.port}/?talk={talk_name}&launch={time.time_ns()}"
        if not _open_in_chromium(url):
            print(f"could not find chromium — open manually: {url}", file=sys.stderr)


def cmd_reset(args):
    """Reset position and timers atomically, without restarting the server."""
    data = tj.load(Path("talks") / _norm_talk(args.talk))
    result = _post(args.port, "/reset", {})
    if _wait_confirmed(args.port, result["target"], timeout=6.0):
        print(f"→ deck reset to slide 1/{len(data['slides'])}; timer stopped until leaving cover")
    else:
        print("→ reset sent; waiting for deck to reach cover", file=sys.stderr)
        sys.exit(1)


def cmd_stop(args):
    talk_name = Path(args.talk).name
    script = ENGINE_DIR / "scripts" / "stop-talk.sh"
    result = subprocess.run(["bash", str(script), talk_name],
                            capture_output=True, text=True)
    print(result.stdout.strip())


def cmd_status(args):
    talk_name = Path(args.talk).name
    script = ENGINE_DIR / "scripts" / "talk-status.sh"
    result = subprocess.run(["bash", str(script), talk_name, str(args.port)],
                            capture_output=True, text=True)
    print(result.stdout.strip())


def cmd_current_slide(args):
    """Get the current slide number from the server's /state endpoint."""
    port = args.port or 8470
    slide = _current_pos(port)
    if not slide:
        print("Server has no position yet — is the deck page open?", file=sys.stderr)
        sys.exit(1)
    print(slide)


def cmd_slide(args):
    """Return one slide's object: title, demos (+ prompts), notes."""
    data = tj.load(Path("talks") / _norm_talk(args.talk))
    try:
        slide = tj.get_slide(data, args.n)
    except (ValueError, IndexError):
        print(f"Slide {args.n} not found in {args.talk}", file=sys.stderr)
        sys.exit(1)
    print(f"Slide {slide['id']} — {slide.get('title', '(no title)')}")
    notes = slide.get("notes") or []
    if notes:
        print("\nNotes:")
        for n in notes:
            print(f"  - {n}")
    demos = slide.get("demos") or []
    if demos:
        print("\nDemos:")
        for i, d in enumerate(demos):
            print(f"  demo {i}: {d['name']}")
            for j, p in enumerate(d["prompts"]):
                print(f"    prompt {j+1}: {p}")
    else:
        print("\nNo demos on this slide.")


def _post(port: int, path: str, payload: dict):
    """POST JSON to a deck-server endpoint; returns parsed body or exits."""
    result = subprocess.run(
        ["curl", "-s", "--max-time", "5", "-X", "POST",
         f"http://localhost:{port}{path}",
         "-H", "Content-Type: application/json",
         "-d", json.dumps(payload)],
        capture_output=True, text=True, timeout=10
    )
    if result.returncode != 0:
        print(f"Could not reach server at port {port}", file=sys.stderr)
        sys.exit(1)
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        print("Server returned invalid JSON", file=sys.stderr)
        sys.exit(1)
    if not data.get("ok"):
        print(data.get("error", f"{path} failed"), file=sys.stderr)
        sys.exit(1)
    return data


def _wait_confirmed(port: int, target: dict, timeout: float = 4.0) -> bool:
    """Poll /state until the deck's actual position matches target."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        time.sleep(0.2)
        r = subprocess.run(
            ["curl", "-s", "--max-time", "5", f"http://localhost:{port}/state"],
            capture_output=True, text=True, timeout=10
        )
        try:
            st = json.loads(r.stdout)
        except json.JSONDecodeError:
            continue
        a, t = st.get("actual", {}), st.get("target", {})
        if (a.get("slide") == t.get("slide") and a.get("frag") == t.get("frag")
                and a.get("slide") == target.get("slide")
                and a.get("frag") == target.get("frag")):
            return True
    return False


def _current_pos(port: int):
    """Deck-reported actual slide from /state, or None."""
    r = subprocess.run(
        ["curl", "-s", "--max-time", "5", f"http://localhost:{port}/state"],
        capture_output=True, text=True, timeout=10
    )
    try:
        return json.loads(r.stdout).get("actual", {}).get("slide")
    except json.JSONDecodeError:
        return None


def cmd_goto(args):
    """Jump the open deck to slide N; wait for the page's ack."""
    data = tj.load(Path("talks") / _norm_talk(args.talk))
    total = len(data["slides"])
    if not (1 <= args.n <= total):
        print(f"Slide {args.n} out of range (1..{total})", file=sys.stderr)
        sys.exit(1)
    data = _post(args.port, "/go", {"slide": args.n})
    if _wait_confirmed(args.port, data["target"]):
        print(f"→ deck is on slide {args.n}")
    else:
        print(f"→ command sent for slide {args.n}, but no confirmation yet — is the deck window open?", file=sys.stderr)
        sys.exit(1)


def cmd_step(args):
    """Next/prev slide using the server's /next or /prev endpoint."""
    direction = 1 if args.direction == "next" else -1
    data = _post(args.port, "/step", {"dir": direction})
    target = data["target"]
    if _wait_confirmed(args.port, target):
        print(f"→ deck is on slide {target['slide']} (frag {target['frag']})")
    else:
        print(f"→ step sent toward slide {target['slide']}, but no confirmation yet — is the deck window open?", file=sys.stderr)
        sys.exit(1)


def cmd_next_slide(args):
    """Skip ahead one whole slide (to its frag 0), regardless of fragments."""
    port = args.port
    cur = _current_pos(port)
    if not cur:
        print("Server has no position yet — is the deck page open?", file=sys.stderr)
        sys.exit(1)
    r = subprocess.run(
        ["curl", "-s", "--max-time", "5", f"http://localhost:{port}/state"],
        capture_output=True, text=True, timeout=10
    )
    try:
        st = json.loads(r.stdout)
    except json.JSONDecodeError:
        print("Could not read /state", file=sys.stderr)
        sys.exit(1)
    total = st.get("total", 0)
    target_slide = cur + 1
    if target_slide > total:
        print(f"Already on last slide ({cur}/{total})", file=sys.stderr)
        sys.exit(1)
    data = _post(port, "/go", {"slide": target_slide, "frag": 0})
    t = data["target"]
    if _wait_confirmed(port, t):
        print(f"→ deck is on slide {t['slide']} (frag {t['frag']})")
    else:
        print(f"→ jump sent for slide {target_slide}, but no confirmation yet — is the deck window open?", file=sys.stderr)
        sys.exit(1)


def _slide_text(slide):
    """Flatten a slide's searchable text (title + content strings + demo names)."""
    parts = [slide.get("title", "")]

    def walk(node):
        if isinstance(node, str):
            parts.append(node)
        elif isinstance(node, dict):
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(slide.get("content", {}))
    for d in slide.get("demos", []):
        parts.append(d.get("name", ""))
    return " ".join(parts).lower()


def cmd_search(args):
    """Search slide titles/content/demo names for the given words (case-insensitive)."""
    data = tj.load(Path("talks") / _norm_talk(args.talk))
    needles = args.words.lower().split()
    hits = []
    for s in data["slides"]:
        text = _slide_text(s)
        if all(n in text for n in needles):
            hits.append(s)
    if not hits:
        print(f"No slides match: {args.words!r}")
        return
    for s in hits:
        demos = len(s.get("demos", []))
        marker = "▶" if demos else " "
        print(f"{marker} {s['id']:>2}. {s.get('title', '(no title)')}")
    if len(hits) == 1:
        print(f"\nExact match — jump with: live.py --talk {args.talk} goto {hits[0]['id']}")
    else:
        print(f"\n{len(hits)} matches — pick one, then: live.py --talk {args.talk} goto <n>")


def cmd_list_demos(args):
    """Whole-talk demo rhythm: every demo name with its slide number."""
    data = tj.load(Path("talks") / _norm_talk(args.talk))
    any_demo = False
    for s in data["slides"]:
        for d in s.get("demos", []):
            any_demo = True
            nprompts = len(d.get("prompts", []))
            kind = f"{nprompts} prompt{'s' if nprompts != 1 else ''}" if nprompts else "manual beat"
            print(f"s{s['id']:>2}  {d['name']}  ({kind})")
    if not any_demo:
        print("No demos in this talk yet.")


def main():
    parser = argparse.ArgumentParser(description="Live-run skill CLI")
    parser.add_argument("--talk", required=True)
    sub = parsers = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("serve")
    p.add_argument("--port", type=int, default=8470)
    p.add_argument("--no-open", dest="open", action="store_false",
                   help="don't auto-open in chromium --app")

    p = sub.add_parser("reset", help="explicit restart: stop+start server and jump deck to slide 1")
    p.add_argument("--port", type=int, default=8470)

    sub.add_parser("stop")

    p = sub.add_parser("status")
    p.add_argument("--port", type=int, default=8470)

    p = sub.add_parser("current-slide", help="get current slide number from /state")
    p.add_argument("--port", type=int, default=8470)

    p = sub.add_parser("slide", help="print one slide's title/demos/notes by number")
    p.add_argument("n", type=int)

    p = sub.add_parser("goto", help="jump the open deck to slide N")
    p.add_argument("n", type=int)
    p.add_argument("--port", type=int, default=8470)

    for name in ("next", "prev"):
        p = sub.add_parser(name, help=f"step to the {name} slide (server knows current position)")
        p.add_argument("--port", type=int, default=8470)

    p = sub.add_parser("next-slide", help="skip ahead one whole slide (to frag 0), skipping its fragments")
    p.add_argument("--port", type=int, default=8470)

    p = sub.add_parser("search", help="find slides by title/content/demo text")
    p.add_argument("words")

    sub.add_parser("list-demos")

    args = parser.parse_args()
    if args.cmd in ("next", "prev"):
        args.direction = args.cmd
        cmd_step(args)
        return
    {"serve": cmd_serve, "reset": cmd_reset, "stop": cmd_stop, "status": cmd_status,
     "current-slide": cmd_current_slide, "slide": cmd_slide,
     "goto": cmd_goto, "search": cmd_search,
     "list-demos": cmd_list_demos,
     "next-slide": cmd_next_slide}[args.cmd](args)


if __name__ == "__main__":
    main()
