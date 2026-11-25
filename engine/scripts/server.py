#!/usr/bin/env python3
"""Deck HTTP server — serves the deck/ folder with no-cache headers.

Nav channel for live-run (poll + ack, nothing lost):
  GET  /nav           → pending command {"id": N, "slide": M} or {}
                        (deck page polls every ~500ms; command stays pending until acked)
  POST /nav           → body {"slide": M}: new command; returns {"id": N}
  POST /nav/ack       → body {"id": N}: client confirms it navigated; server flushes
One slot: a new POST overwrites any pending (unacked) command.
"""
import http.server
import json
import os
import sys
import threading

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8470
TALK_DIR = os.environ.get("DECK_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "talks", "mirego")
DIR = os.path.join(TALK_DIR, "deck")

_nav_lock = threading.Lock()
_nav_cmd = None   # e.g. {"id": 7, "slide": 15}
_nav_seq = 0
_pos = None       # last slide number reported by the open deck page


def _post(cmd_body):
    global _nav_cmd, _nav_seq
    with _nav_lock:
        _nav_seq += 1
        _nav_cmd = {"id": _nav_seq, **cmd_body}
        return _nav_cmd["id"]


def _ack(cmd_id):
    global _nav_cmd
    with _nav_lock:
        if _nav_cmd and _nav_cmd["id"] == cmd_id:
            _nav_cmd = None
            return True
        return False


def _set_pos(slide):
    global _pos
    with _nav_lock:
        _pos = slide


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
            with _nav_lock:
                cmd = dict(_nav_cmd) if _nav_cmd else {}
            self._json(cmd)
            return
        if path == "/pos":
            with _nav_lock:
                pos = _pos
            self._json({"slide": pos} if pos else {})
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
            if "slide" not in cmd:
                self._json({"ok": False, "error": "missing slide"}, 400)
                return
            cmd_id = _post(cmd)
            self._json({"ok": True, "id": cmd_id})
            return
        if path == "/nav/ack":
            body = self._read_json()
            self._json({"ok": _ack(body.get("id"))})
            return
        if path == "/pos":
            body = self._read_json()
            slide = body.get("slide")
            if isinstance(slide, int) and slide > 0:
                _set_pos(slide)
            self._json({"ok": True})
            return
        self.send_error(405)


if __name__ == "__main__":
    print(f"serving {os.path.abspath(DIR)} on port {PORT}", flush=True)
    http.server.ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
