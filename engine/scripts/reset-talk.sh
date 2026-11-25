#!/bin/bash
# Reset a talk's deck server: stop any running instance, then start fresh.
# Usage: ./reset-talk.sh <talk-name> [port]     (default port 8470)
# Use only for an explicit presentation restart.
set -euo pipefail

TALK="${1:?usage: reset-talk.sh <talk-name> [port]}"
PORT="${2:-8470}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PIDFILE="/tmp/serve-deck-${TALK}.pid"

# stop tracked instance if alive
if [ -f "$PIDFILE" ]; then
  OLD_PID="$(cat "$PIDFILE" 2>/dev/null || true)"
  if [ -n "${OLD_PID:-}" ] && kill -0 "$OLD_PID" 2>/dev/null; then
    kill "$OLD_PID" 2>/dev/null || true
    sleep 1
    echo "stopped old instance talk=$TALK pid=$OLD_PID"
  else
    echo "no live instance (stale pidfile)"
  fi
  rm -f "$PIDFILE"
else
  echo "no pidfile for talk=$TALK — nothing to stop"
fi

bash "$SCRIPT_DIR/serve-talk.sh" "$TALK" "$PORT"
