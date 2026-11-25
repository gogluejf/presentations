#!/usr/bin/env python3
"""Live-run skill CLI — talk-day operations.

Usage:
  live.py --talk TALK serve [--port 8470]      start server + open chromium --app
  live.py --talk TALK stop                     stop server
  live.py --talk TALK status                   running? + HTTP probe
  live.py --talk TALK current-slide            get current slide number from /pos
  live.py --talk TALK slide N                  print slide N: title, notes, demos+prompts
  live.py --talk TALK goto N                   jump the open deck to slide N (via /nav)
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
    port = url.rsplit(":", 1)[-1]
    # Check if an --app window for this port is already running
    try:
        import urllib.request, json as _json
        tabs = _json.load(urllib.request.urlopen("http://localhost:9222/json", timeout=2))
        for t in tabs:
            if f":{port}" in t.get("url", ""):
                print(f"deck already open at {t['url']}")
                return True
    except Exception:
        pass
    for binary in ("chromium", "chromium-browser"):
        path = shutil.which(binary)
        if not path:
            continue
        try:
            subprocess.Popen(
                [path, f"--app={url}"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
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
        url = f"http://localhost:{args.port}"
        if not _open_in_chromium(url):
            print(f"could not find chromium — open manually: {url}", file=sys.stderr)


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
    """Get the current slide number from the server's /pos endpoint."""
    port = args.port or 8470
    result = subprocess.run(
        ["curl", "-s", "--max-time", "5", f"http://localhost:{port}/pos"],
        capture_output=True, text=True, timeout=10
    )
    if result.returncode != 0:
        print(f"Could not reach server at port {port}", file=sys.stderr)
        sys.exit(1)
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        print("Server returned invalid JSON from /pos", file=sys.stderr)
        sys.exit(1)
    slide = data.get("slide")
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


def _nav_get(port: int):
    """GET /nav → pending command or {}."""
    result = subprocess.run(
        ["curl", "-s", "--max-time", "5", f"http://localhost:{port}/nav"],
        capture_output=True, text=True, timeout=10
    )
    try:
        return json.loads(result.stdout) if result.stdout.strip() else {}
    except json.JSONDecodeError:
        return {}


def _send_nav(port: int, payload: dict):
    """POST a nav command to the deck server. Returns the command id.
    The open deck page polls /nav, jumps, then acks — the server flushes on ack,
    so nothing is lost if a poll is missed."""
    result = subprocess.run(
        ["curl", "-s", "-X", "POST", f"http://localhost:{port}/nav",
         "-H", "Content-Type: application/json",
         "-d", json.dumps(payload)],
        capture_output=True, text=True, timeout=5
    )
    if result.returncode != 0:
        print(f"Nav failed: {result.stderr.strip()}", file=sys.stderr)
        sys.exit(1)
    try:
        return json.loads(result.stdout).get("id")
    except json.JSONDecodeError:
        return None


def _wait_ack(port: int, cmd_id: int, timeout: float = 4.0):
    """Wait until the deck page acks the command (polls /nav until empty)."""
    if cmd_id is None:
        return False
    deadline = time.time() + timeout
    while time.time() < deadline:
        time.sleep(0.2)
        if not _nav_get(port):
            return True
    return False


def _current_pos(port: int):
    """Server-side current slide (reported by the deck page), or None."""
    result = subprocess.run(
        ["curl", "-s", "--max-time", "5", f"http://localhost:{port}/pos"],
        capture_output=True, text=True, timeout=10
    )
    try:
        return json.loads(result.stdout).get("slide")
    except json.JSONDecodeError:
        return None


def cmd_goto(args):
    """Jump the open deck to slide N; wait for the page's ack."""
    data = tj.load(Path("talks") / _norm_talk(args.talk))
    total = len(data["slides"])
    if not (1 <= args.n <= total):
        print(f"Slide {args.n} out of range (1..{total})", file=sys.stderr)
        sys.exit(1)
    cmd_id = _send_nav(args.port, {"slide": args.n})
    if _wait_ack(args.port, cmd_id):
        print(f"→ deck is on slide {args.n}")
    else:
        print(f"→ command sent for slide {args.n}, but no ack yet — is the deck window open?", file=sys.stderr)
        sys.exit(1)


def cmd_step(args):
    """Next/prev slide using the server-reported position."""
    pos = _current_pos(args.port)
    if pos is None:
        print("Server doesn't know the current slide yet — is the deck window open? "
              "(it reports its position a moment after load)", file=sys.stderr)
        sys.exit(1)
    target = pos + (1 if args.direction == "next" else -1)
    data = tj.load(Path("talks") / _norm_talk(args.talk))
    total = len(data["slides"])
    if not (1 <= target <= total):
        print(f"Already at the {'last' if args.direction == 'next' else 'first'} slide ({pos}/{total}).")
        return
    cmd_id = _send_nav(args.port, {"slide": target})
    if _wait_ack(args.port, cmd_id):
        print(f"→ deck is on slide {target}")
    else:
        print(f"→ command sent for slide {target}, but no ack yet — is the deck window open?", file=sys.stderr)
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

    sub.add_parser("stop")

    p = sub.add_parser("status")
    p.add_argument("--port", type=int, default=8470)

    p = sub.add_parser("current-slide", help="get current slide number from /pos")
    p.add_argument("--port", type=int, default=8470)

    p = sub.add_parser("slide", help="print one slide's title/demos/notes by number")
    p.add_argument("n", type=int)

    p = sub.add_parser("goto", help="jump the open deck to slide N")
    p.add_argument("n", type=int)
    p.add_argument("--port", type=int, default=8470)

    for name in ("next", "prev"):
        p = sub.add_parser(name, help=f"step to the {name} slide (server knows current position)")
        p.add_argument("--port", type=int, default=8470)

    p = sub.add_parser("search", help="find slides by title/content/demo text")
    p.add_argument("words")

    sub.add_parser("list-demos")

    args = parser.parse_args()
    if args.cmd in ("next", "prev"):
        args.direction = args.cmd
        cmd_step(args)
        return
    {"serve": cmd_serve, "stop": cmd_stop, "status": cmd_status,
     "current-slide": cmd_current_slide, "slide": cmd_slide,
     "goto": cmd_goto, "search": cmd_search,
     "list-demos": cmd_list_demos}[args.cmd](args)


if __name__ == "__main__":
    main()
