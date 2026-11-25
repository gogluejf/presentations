#!/bin/bash
# Start a talk's deck server in the BACKGROUND (daemonized).
# Usage: ./serve-talk.sh <talk-name> [port]     (default port 8470)
# Idempotent: if an instance is already running, does nothing and reports it.
# Returns immediately.
set -euo pipefail

TALK="${1:?usage: serve-talk.sh <talk-name> [port]}"
PORT="${2:-8470}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
PIDFILE="/tmp/serve-deck-${TALK}.pid"
LOGFILE="/tmp/serve-deck-${TALK}.log"

# already running? do nothing
if [ -f "$PIDFILE" ]; then
  OLD_PID="$(cat "$PIDFILE" 2>/dev/null || true)"
  if [ -n "${OLD_PID:-}" ] && kill -0 "$OLD_PID" 2>/dev/null; then
    echo "already live talk=$TALK pid=$OLD_PID port=$PORT log=$LOGFILE"
    exit 0
  fi
fi

export DECK_DIR="$ROOT/talks/$TALK"
TOTAL_SLIDES=$(python3 -c "import json; print(len(json.load(open('$ROOT/talks/$TALK/talk.json'))['slides']))" 2>/dev/null || echo "999")
export TOTAL_SLIDES
nohup python3 "$SCRIPT_DIR/server.py" "$PORT" > "$LOGFILE" 2>&1 &
SERVER_PID=$!
echo "$SERVER_PID" > "$PIDFILE"

echo "started talk=$TALK pid=$SERVER_PID port=$PORT log=$LOGFILE"
