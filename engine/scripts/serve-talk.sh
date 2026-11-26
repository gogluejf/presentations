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

# Refuse to open a browser on another talk's server.
IDENTITY=$(python3 - "$PORT" <<'PYTHON'
import json, sys, urllib.request
try:
    with urllib.request.urlopen(f"http://127.0.0.1:{sys.argv[1]}/state", timeout=1) as r:
        print(json.load(r).get("talk", "unknown"))
except Exception:
    pass
PYTHON
)
if [ -n "$IDENTITY" ]; then
  if [ "$IDENTITY" = "$TALK" ]; then
    echo "already live talk=$TALK port=$PORT log=$LOGFILE"
    exit 0
  fi
  echo "Port $PORT serves '$IDENTITY', not '$TALK'. Stop that talk first or choose another port." >&2
  exit 1
fi

export DECK_DIR="$ROOT/talks/$TALK"
TOTAL_SLIDES=$(python3 -c "import json; print(len(json.load(open('$ROOT/talks/$TALK/talk.json'))['slides']))" 2>/dev/null || echo "999")
export TOTAL_SLIDES

nohup python3 "$SCRIPT_DIR/server.py" "$PORT" < /dev/null > "$LOGFILE" 2>&1 &
SERVER_PID=$!
echo "$SERVER_PID" > "$PIDFILE"

# Report success only after this process is alive and serves the right talk.
for i in $(seq 1 50); do
  if ! kill -0 "$SERVER_PID" 2>/dev/null; then
    cat "$LOGFILE" >&2
    rm -f "$PIDFILE"
    exit 1
  fi
  if python3 - "$PORT" "$TALK" <<'PYTHON'
import json, sys, urllib.request
try:
    with urllib.request.urlopen(f"http://127.0.0.1:{sys.argv[1]}/state", timeout=.5) as r:
        ok = json.load(r).get("talk") == sys.argv[2]
    sys.exit(0 if ok else 1)
except Exception:
    sys.exit(1)
PYTHON
  then
    echo "started talk=$TALK pid=$SERVER_PID port=$PORT log=$LOGFILE"
    exit 0
  fi
  sleep .1
done
kill "$SERVER_PID" 2>/dev/null || true
rm -f "$PIDFILE"
echo "Server failed readiness check; see $LOGFILE" >&2
exit 1
