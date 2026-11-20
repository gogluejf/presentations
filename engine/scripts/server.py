#!/usr/bin/env python3
"""Deck HTTP server — serves the deck/ folder with no-cache headers."""
import http.server
import os
import sys

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8470
TALK_DIR = os.environ.get("DECK_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "talks", "mirego")
DIR = os.path.join(TALK_DIR, "deck")


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=os.path.abspath(DIR), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    print(f"serving {os.path.abspath(DIR)} on port {PORT}", flush=True)
    http.server.HTTPServer(("", PORT), Handler).serve_forever()
