#!/usr/bin/env python3
"""Live-run skill CLI — serve, stop, status, current-slide.

Usage:
  live.py serve [--port 8470]
  live.py stop
  live.py status
  live.py current-slide
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent.parent / "engine" / "lib"))
import talk_json as tj

ENGINE_DIR = Path(__file__).resolve().parent.parent.parent.parent.parent / "engine"
OS_VISION = Path.home() / ".config/squid-os/skills/os-vision/scripts/os_vision.py"


def _open_in_chromium(url: str):
    """Open the deck in a Chromium app window (per README). Returns True if launched."""
    for binary in ("chromium", "chromium-browser"):
        path = shutil.which(binary)
        if not path:
            continue
        try:
            subprocess.Popen(
                [path, f"--app={url}"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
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
        if _open_in_chromium(url):
            print(f"opened {url} in chromium --app")
        else:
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
    """Find the deck window, screenshot it, read slide number, return slide data."""
    # Step 1: Find the presentation window
    result = subprocess.run(
        ["python3", str(OS_VISION), "find", "Presentation"],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        print("Could not find presentation window", file=sys.stderr)
        sys.exit(1)
    windows = json.loads(result.stdout)
    matches = windows.get("matches", [])
    if not matches:
        print("No presentation window found", file=sys.stderr)
        sys.exit(1)
    win_id = matches[0]["id"]

    # Step 2: Screenshot
    result = subprocess.run(
        ["python3", str(OS_VISION), "screenshot", "--id", str(win_id)],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        print(f"Screenshot failed: {result.stderr}", file=sys.stderr)
        sys.exit(1)
    shot = json.loads(result.stdout)
    screenshot_path = shot["path"]
    print(f"Screenshot: {screenshot_path}")

    # Step 3: Read slide number from screenshot (vision/OCR)
    # For now: print the screenshot path for AI inspection
    # TODO: Add OCR or CDP-based slide number extraction
    print(f"Inspect {screenshot_path} to read slide number.")

    # Step 4: If we can determine the slide number, look up JSON
    # (This step requires the AI to read the screenshot and call back
    #  with the slide number, or a future CDP integration)
    data = tj.load(args.talk)
    print(f"\nTalk: {data['title']} ({len(data['slides'])} slides)")
    print("Slide list:")
    for s in data["slides"]:
        demos = len(s.get("demos", []))
        marker = "▶" if demos else " "
        print(f"  {marker} {s['id']:>2}. {s.get('title', '(no title)')}")


def main():
    parser = argparse.ArgumentParser(description="Live-run skill CLI")
    parser.add_argument("--talk", required=True)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("serve")
    p.add_argument("--port", type=int, default=8470)
    p.add_argument("--no-open", dest="open", action="store_false",
                   help="don't auto-open in chromium --app")

    sub.add_parser("stop")

    p = sub.add_parser("status")
    p.add_argument("--port", type=int, default=8470)

    sub.add_parser("current-slide")

    args = parser.parse_args()
    {"serve": cmd_serve, "stop": cmd_stop, "status": cmd_status,
     "current-slide": cmd_current_slide}[args.cmd](args)


if __name__ == "__main__":
    main()
