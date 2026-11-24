#!/usr/bin/env python3
"""
demo_control.py — drive the decision-demo server remotely (CLI / skill).

Pushes a command into the server's in-memory queue; the open page polls /poll
every 200ms and runs it (fill box + generate, or score) via the same code path
as a manual click. The demo page must be open for commands to take effect.

Usage:
  demo_control.py generate "I tried to cancel my subscription..."   # fill box + generate questions
  demo_control.py score                                              # score the current questions
  demo_control.py reset                                              # clear page back to empty statement box
  demo_control.py status                                             # is the server up?

Env: DEMO_PORT (default 8790), DEMO_HOST (default localhost).
"""
import json
import os
import sys
import urllib.request

HOST = os.environ.get("DEMO_HOST", "localhost")
PORT = os.environ.get("DEMO_PORT", "8790")
BASE = f"http://{HOST}:{PORT}"


def post(path, payload):
    req = urllib.request.Request(
        BASE + path, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode())


def get(path):
    req = urllib.request.Request(BASE + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode())


def cmd_generate(statement):
    out = post("/trigger/generate", {"statement": statement})
    print(f"queued generate: {statement!r}")
    print("the open page will fill the box and generate within ~200ms")


def cmd_score(_args):
    out = post("/trigger/score", {})
    print("queued score")
    print("the open page will score the current questions within ~200ms")


def cmd_reset(_args):
    out = post("/trigger/reset", {})
    print("queued reset")
    print("the open page will clear back to an empty statement box within ~200ms")


def cmd_status(_args):
    try:
        h = get("/health")
        print(f"server up at {BASE} ({h})")
        return 0
    except Exception as e:
        print(f"server not reachable at {BASE}: {e}", file=sys.stderr)
        return 1


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    cmd, rest = args[0], args[1:]
    try:
        if cmd == "generate":
            if not rest:
                print("usage: demo_control.py generate \"<statement>\"", file=sys.stderr)
                return 2
            cmd_generate(" ".join(rest))
        elif cmd == "score":
            cmd_score(rest)
        elif cmd == "reset":
            cmd_reset(rest)
        elif cmd == "status":
            return cmd_status(rest)
        else:
            print(f"unknown command: {cmd}\n{__doc__}".strip(), file=sys.stderr)
            return 2
    except Exception as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
