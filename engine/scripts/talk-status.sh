#!/bin/bash
# Status of a talk's deck server. Usage: ./talk-status.sh <talk-name> [port]
set -euo pipefail
TALK="${1:?usage: talk-status.sh <talk-name> [port]}"
PORT="${2:-8470}"
PIDFILE="/tmp/serve-deck-${TALK}.pid"
if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
  CODE="$(curl -s -o /dev/null -w '%{http_code}' "http://localhost:$PORT/" || true)"
  echo "running talk=$TALK pid=$(cat "$PIDFILE") port=$PORT http=$CODE"
else
  echo "not running talk=$TALK"
fi
