#!/usr/bin/env python3
"""Deck HTTP server — serves the deck/ folder with no-cache headers.

Nav channel (simple, no ack):
  GET  /nav           → pending command {"slide": M} or {}
                        (deck polls every ~200ms; if slide != current, it goes there)
  POST /nav           → body {"slide": M}: set the target; overwrites any previous
  POST /next          → advance one slide from current pos
  POST /prev          → go back one slide from current pos
  POST /pos           → body {"slide": M}: deck reports its position (user-initiated only)
  GET  /pos           → current known position {"slide": M} or {}

Voice channel (companion hold-to-talk):
  POST /voice/start   → shells out to `squid-voice-gw start` (sponge capture)
  POST /voice/stop    → shells out to `squid-voice-gw stop`
  GET  /voice/status  → gateway status passthrough
"""
from collections import deque
import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
import time

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8470
TALK_DIR = os.environ.get("DECK_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "talks", "mirego")
DIR = os.path.join(TALK_DIR, "deck")
TOTAL_SLIDES = int(os.environ.get("TOTAL_SLIDES", "999"))

_reveal_commands = deque(maxlen=32)  # Separate from whole-slide /nav.
_lock = threading.Lock()
_nav_target = None   # e.g. 15 — the slide the deck should be on
_pos = 1             # start at slide 1 by default
_pos_since = time.time()
_start = None       # epoch of first slide change (timer start), None until then


def _set_nav(slide):
    global _nav_target
    with _lock:
        _nav_target = slide


def _get_nav():
    with _lock:
        return _nav_target


def _set_pos(slide):
    global _pos, _pos_since, _start, _nav_target
    with _lock:
        if _start is None and slide != 1:
            _start = time.time()
        _pos = slide
        _pos_since = time.time()
        # Clear nav target if deck arrived at it
        if _nav_target == slide:
            _nav_target = None


def _get_pos():
    with _lock:
        return _pos, _pos_since, _start


# ── voice channel ────────────────────────────────────────────────────────────
# The deck server is the companion's only network peer; it shells out to the
# squid-voice-gw CLI so no HTTP-to-HTTP coupling between the two daemons.
_voice_lock = threading.Lock()
_voice_busy = False


def _voice_cmd(action):
    """Run `squid-voice-gw <action>` in a worker thread (stop can block for
    several seconds during transcription). Returns immediately."""
    global _voice_busy
    cli = shutil.which('squid-voice-gw') or os.path.expanduser(
        '~/.local/bin/squid-voice-gw')

    def worker():
        global _voice_busy
        try:
            r = subprocess.run([cli, action], capture_output=True, text=True,
                               timeout=30)
            print(f"voice/{action}: {r.stdout.strip() or r.stderr.strip()}",
                  flush=True)
        except (OSError, subprocess.TimeoutExpired) as e:
            print(f"voice/{action} failed: {e}", flush=True)
        finally:
            with _voice_lock:
                _voice_busy = False

    with _voice_lock:
        if action == 'start' and _voice_busy:
            return False  # already capturing — ignore duplicate start
        _voice_busy = True
    threading.Thread(target=worker, daemon=True).start()
    return True


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=os.path.abspath(DIR), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, fmt, *args):
        pass

    def _json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            data = {}
        return data if isinstance(data, dict) else {}

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/voice/status":
            cli = shutil.which('squid-voice-gw') or os.path.expanduser(
                '~/.local/bin/squid-voice-gw')
            try:
                r = subprocess.run([cli, 'status'], capture_output=True,
                                   text=True, timeout=10)
                self._json(json.loads(r.stdout or '{}'))
            except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError) as e:
                self._json({"ok": False, "error": str(e)}, 502)
            return
        if path == "/reveal":
            wait = "wait" in self.path.split("?", 1)[1].split("&") if "?" in self.path else False
            deadline = time.monotonic() + (5 if wait else 0)
            while True:
                with _lock:
                    while _reveal_commands and time.monotonic() - _reveal_commands[0][1] > 3:
                        _reveal_commands.popleft()
                    if _reveal_commands:
                        command = {"dir": _reveal_commands.popleft()[0]}
                    else:
                        command = None
                if command is not None:
                    self._json(command)
                    return
                if not wait or time.monotonic() >= deadline:
                    self._json({})
                    return
                time.sleep(0.05)
            return
        if path == "/nav":
            target = _get_nav()
            self._json({"slide": target} if target else {})
            return
        if path == "/pos":
            pos, since, start = _get_pos()
            result = {"slide": pos, "since": since}
            if start:
                result["start"] = start
            self._json(result)
            return
        if path == "/companion":
            companion_path = os.path.join(os.path.abspath(DIR), "companion.html")
            if os.path.exists(companion_path):
                with open(companion_path, "rb") as f:
                    body = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_error(404, "companion.html not found — run companion.py first")
            return
        super().do_GET()

    def do_POST(self):
        path = self.path.split("?")[0]
        if path in ("/voice/start", "/voice/stop"):
            action = path.rsplit("/", 1)[1]
            ok = _voice_cmd(action)
            self._json({"ok": ok, "action": action,
                        **({} if ok else {"error": "busy"})})
            return
        if path == "/reveal":
            direction = self._read_json().get("dir")
            if type(direction) is not int or direction not in (-1, 1):
                self._json({"ok": False, "error": "dir must be -1 or 1"}, 400)
                return
            with _lock:
                _reveal_commands.append((direction, time.monotonic()))
            self._json({"ok": True})
            return
        if path == "/nav":
            cmd = self._read_json()
            slide = cmd.get("slide")
            if not isinstance(slide, int) or slide < 1:
                self._json({"ok": False, "error": "missing valid slide"}, 400)
                return
            if slide > TOTAL_SLIDES:
                self._json({"ok": False, "error": "slide out of range"}, 400)
                return
            _set_nav(slide)
            self._json({"ok": True, "slide": slide})
            return
        if path == "/pos":
            body = self._read_json()
            slide = body.get("slide")
            if isinstance(slide, int) and slide > 0:
                _set_pos(slide)
            self._json({"ok": True})
            return
        if path == "/next" or path == "/prev":
            current, _, _ = _get_pos()
            if current is None:
                self._json({"ok": False, "error": "no position yet"}, 400)
                return
            delta = 1 if path == "/next" else -1
            target = current + delta
            if target < 1:
                self._json({"ok": False, "error": "already at first slide"}, 400)
                return
            if target > TOTAL_SLIDES:
                self._json({"ok": False, "error": "already at last slide"}, 400)
                return
            _set_nav(target)
            self._json({"ok": True, "slide": target})
            return
        self.send_error(405)


if __name__ == "__main__":
    print(f"serving {os.path.abspath(DIR)} on port {PORT}", flush=True)
    http.server.ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
