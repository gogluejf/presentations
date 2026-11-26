#!/usr/bin/env python3
"""Deck HTTP server — serves the deck/ folder with no-cache headers.

Nav API (single source of truth, converge-based):
  GET  /state   → {target:{slide,frag}, actual:{slide,frag}, seq, confirmed}
  POST /go      → body {slide, frag?}: set target absolutely
  POST /step    → body {dir:±1}: advance one fragment; fall through to
                 next/prev slide when fragments are exhausted (server knows
                 per-slide fragment counts from the built deck)
  POST /report  → body {slide, frag, seq, manual?}: versioned position report;
                 updates actual; sets confirmed when actual == target

Voice channel (companion hold-to-talk):
  POST /voice/start   → shells out to `squid-voice-gw start` (sponge capture)
  POST /voice/stop    → shells out to `squid-voice-gw stop`
  GET  /voice/status  → gateway status passthrough

Design: commands are intents, not guarantees. The deck page polls /state and
converges on target every cycle; /report closes the loop so every client can
see whether a move actually landed (confirmed). No ack handshake needed —
re-checking reality every poll is what makes it resilient.
"""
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


# Count fragment steps from the actual built markup, not layout guesses.
from html.parser import HTMLParser


class FragmentCounts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.counts = {}
        self.groups = []
        self.depth = 0
        self.slide = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "section":
            if self.depth == 0:
                self.slide += 1
                self.groups = []
            self.depth += 1
        if self.depth and "fragment" in attrs.get("class", "").split():
            self.groups.append(attrs.get("data-fragment-index"))

    def handle_endtag(self, tag):
        if tag == "section":
            self.depth -= 1
            if self.depth == 0:
                self.counts[self.slide] = (sum(g is None for g in self.groups)
                    + len({g for g in self.groups if g is not None}))


def _load_fragments():
    parser = FragmentCounts()
    with open(os.path.join(DIR, "index.html")) as f:
        parser.feed(f.read())
    return parser.counts


FRAGMENTS = _load_fragments()
TOTAL_SLIDES = max(FRAGMENTS.keys()) if FRAGMENTS else int(os.environ.get("TOTAL_SLIDES", "999"))

_lock = threading.Lock()
_seq = 0
_target = {"slide": 1, "frag": 0}
_actual = {"slide": 1, "frag": 0}
_confirmed = True
_pos_since = time.time()
_start = None  # epoch of first slide change (timer start), None until then


def _state():
    """Snapshot of the whole nav state (call under lock)."""
    return {
        "talk": os.path.basename(os.path.abspath(TALK_DIR)),
        "target": dict(_target),
        "actual": dict(_actual),
        "seq": _seq,
        "confirmed": _confirmed,
        "total": TOTAL_SLIDES,
        "since": _pos_since,
        "start": _start,
    }


def _bump_seq():
    """Increment command sequence (call under _lock)."""
    global _seq
    _seq += 1


def _mark_unconfirmed():
    global _confirmed
    _confirmed = False


def maybe_start_timer(slide):
    """Start the presentation timer on the first move off slide 1 (call under _lock)."""
    global _start
    if _start is None and slide != 1:
        _start = time.time()


def set_pos_since():
    global _pos_since
    _pos_since = time.time()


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

    # ── voice channel ────────────────────────────────────────────────────────
    # The deck server is the companion's only network peer; it shells out to
    # the squid-voice-gw CLI so no HTTP-to-HTTP coupling between the daemons.
    _voice_lock = threading.Lock()
    _voice_busy = False

    def _voice_cmd(self, action):
        """Run `squid-voice-gw <action>` in a worker thread (stop can block
        for several seconds during transcription). Returns immediately."""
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
                with Handler._voice_lock:
                    Handler._voice_busy = False

        with Handler._voice_lock:
            if action == 'start' and Handler._voice_busy:
                return False  # already capturing — ignore duplicate start
            Handler._voice_busy = True
        threading.Thread(target=worker, daemon=True).start()
        return True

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
        if path == "/state":
            with _lock:
                result = _state()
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
            ok = self._voice_cmd(action)
            self._json({"ok": ok, "action": action,
                        **({} if ok else {"error": "busy"})})
            return
        if path == "/reset":
            # Keep sequence monotonic: reports in flight before reset are stale.
            global _start
            with _lock:
                _target.update(slide=1, frag=0)
                _start = None
                _bump_seq()
                _mark_unconfirmed()
                set_pos_since()
                result = _state()
            self._json({"ok": True, **result})
            return
        if path == "/go":
            cmd = self._read_json()
            slide = cmd.get("slide")
            if not isinstance(slide, int) or slide < 1:
                self._json({"ok": False, "error": "missing valid slide"}, 400)
                return
            if slide > TOTAL_SLIDES:
                self._json({"ok": False, "error": "slide out of range"}, 400)
                return
            frag = cmd.get("frag", 0)
            if not isinstance(frag, int) or frag < 0:
                frag = 0
            max_frag = FRAGMENTS.get(slide, 0)
            frag = min(frag, max_frag)
            with _lock:
                _target["slide"] = slide
                _target["frag"] = frag
                _bump_seq()
                _mark_unconfirmed()
                result = _state()
            self._json({"ok": True, **result})
            return
        if path == "/step":
            cmd = self._read_json()
            direction = cmd.get("dir", 1)
            if direction not in (1, -1):
                self._json({"ok": False, "error": "dir must be ±1"}, 400)
                return
            with _lock:
                # Queue rapid commands from the pending target, not stale actual.
                slide, frag = _target["slide"], _target["frag"]
                total_frags = FRAGMENTS.get(slide, 0)
                if direction == 1:
                    if frag < total_frags:
                        frag += 1
                    elif slide < TOTAL_SLIDES:
                        slide += 1
                        frag = 0
                else:
                    if frag > 0:
                        frag -= 1
                    elif slide > 1:
                        slide -= 1
                        frag = FRAGMENTS.get(slide, 0)
                _target["slide"] = slide
                _target["frag"] = frag
                _bump_seq()
                _mark_unconfirmed()
                result = _state()
            self._json({"ok": True, **result})
            return
        if path == "/report":
            body = self._read_json()
            slide = body.get("slide")
            frag = body.get("frag", 0)
            if not isinstance(slide, int) or slide < 1:
                self._json({"ok": False, "error": "missing valid slide"}, 400)
                return
            if not isinstance(frag, int) or frag < 0:
                frag = 0
            with _lock:
                global _confirmed
                # A delayed acknowledgement must never overwrite a newer command.
                if body.get("seq") != _seq:
                    self._json({"ok": False, "stale": True, **_state()})
                    return
                if body.get("manual") is True:
                    _target.update(slide=slide, frag=frag)
                    _bump_seq()
                if _actual["slide"] != slide and _target == {"slide": slide, "frag": frag}:
                    maybe_start_timer(slide)
                slide_changed = slide != _actual["slide"]
                _actual.update(slide=slide, frag=frag)
                if slide_changed:
                    set_pos_since()
                _confirmed = _actual == _target
                result = {"ok": True, **_state()}
            self._json(result)
            return
        self.send_error(405)


if __name__ == "__main__":
    print(f"serving {os.path.abspath(DIR)} on port {PORT} "
          f"({TOTAL_SLIDES} slides, frags={ {k: v for k, v in sorted(FRAGMENTS.items()) if v} })",
          flush=True)
    http.server.ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
