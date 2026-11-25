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

No ack, no flush. Command persists until a new one overwrites it.
Deck ignores the command if it's already on that slide.
"""
import http.server
import json
import os
import sys
import threading
import time

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8470
TALK_DIR = os.environ.get("DECK_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "talks", "mirego")
DIR = os.path.join(TALK_DIR, "deck")
TOTAL_SLIDES = int(os.environ.get("TOTAL_SLIDES", "999"))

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
