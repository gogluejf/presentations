#!/bin/bash
# Stop a talk's deck server. Usage: ./stop-talk.sh <talk-name>
set -euo pipefail
TALK="${1:?usage: stop-talk.sh <talk-name>}"
PIDFILE="/tmp/serve-deck-${TALK}.pid"
if [ -f "$PIDFILE" ]; then
  PID="$(cat "$PIDFILE" 2>/dev/null || true)"
  if [ -n "${PID:-}" ] && kill -0 "$PID" 2>/dev/null; then
    kill "$PID" 2>/dev/null || true
    # Wait for the process to release the port
    for i in $(seq 1 20); do
      kill -0 "$PID" 2>/dev/null || break
      sleep 0.1
    done
    echo "stopped talk=$TALK pid=$PID"
  else
    echo "not running (stale pidfile)"
  fi
  rm -f "$PIDFILE"
else
  echo "no pidfile for talk=$TALK — not tracked"
fi
