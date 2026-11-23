#!/bin/bash
# demo_server.sh — manage the decision-demo HTTP server without blocking the agent session.
#
# Usage:
#   ./demo_server.sh start [port]   Start detached (idempotent).
#   ./demo_server.sh stop           Stop the tracked server cleanly.
#   ./demo_server.sh status         running/stopped (exit 0 if running).
#   ./demo_server.sh go [port]      Start if needed, then print the ready URL.
#
# Non-blocking: launched via nohup + setsid + disown so the calling shell
# (and the agent session) never waits on it. Only ever kills the exact PID
# from our pidfile — never a broad pkill/fuser.
set -uo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
PORT="${PORT:-8790}"
PIDFILE="/tmp/decision-demo-server.pid"
LOGFILE="/tmp/decision-demo-server.log"
SERVER="$DIR/../assets/decision_demo.py"

is_running() {
  [ -f "$PIDFILE" ] || return 1
  local pid; pid="$(cat "$PIDFILE" 2>/dev/null || true)"
  [ -n "${pid:-}" ] && kill -0 "$pid" 2>/dev/null || return 1
  curl -fsS -o /dev/null --max-time 3 "http://localhost:${PORT}/health" 2>/dev/null || return 1
  return 0
}

cmd_start() {
  if is_running; then
    echo "already running pid=$(cat "$PIDFILE") url=http://localhost:${PORT}"
    return 0
  fi
  # Clean up a stale tracked instance (exact PID only).
  if [ -f "$PIDFILE" ]; then
    local old; old="$(cat "$PIDFILE" 2>/dev/null || true)"
    if [ -n "${old:-}" ] && kill -0 "$old" 2>/dev/null; then
      kill "$old" 2>/dev/null || true; sleep 1
      kill -9 "$old" 2>/dev/null || true
    fi
    rm -f "$PIDFILE"
  fi
  [ -f "$SERVER" ] || { echo "server script not found at $SERVER" >&2; return 1; }
  cd "$DIR" || exit 1
  nohup setsid python3 "$SERVER" > "$LOGFILE" 2>&1 &
  local pid=$!
  disown "$pid" 2>/dev/null || true
  echo "$pid" > "$PIDFILE"
  for _ in $(seq 1 20); do
    if curl -fsS -o /dev/null --max-time 1 "http://localhost:${PORT}/health" 2>/dev/null; then break; fi
    sleep 0.25
  done
  if is_running; then
    echo "started pid=$pid port=$PORT log=$LOGFILE"
  else
    echo "FAILED to start — check $LOGFILE" >&2; return 1
  fi
}

cmd_stop() {
  [ -f "$PIDFILE" ] || { echo "not running (no pidfile)"; return 0; }
  local pid; pid="$(cat "$PIDFILE" 2>/dev/null || true)"
  if [ -n "${pid:-}" ] && kill -0 "$pid" 2>/dev/null; then
    kill "$pid" 2>/dev/null || true; sleep 1
    kill -0 "$pid" 2>/dev/null && kill -9 "$pid" 2>/dev/null || true
    echo "stopped pid=$pid"
  else
    echo "not running (stale pidfile)"
  fi
  rm -f "$PIDFILE"
}

cmd_status() {
  if is_running; then
    echo "running pid=$(cat "$PIDFILE") url=http://localhost:${PORT}"; return 0
  fi
  echo "stopped"; return 1
}

cmd_go() {
  cmd_start >/dev/null
  if is_running; then echo "http://localhost:${PORT}"; return 0; fi
  echo "server failed to start — see $LOGFILE" >&2; return 1
}

CMD="${1:-}"
case "$CMD" in
  start)  PORT="${2:-8790}"; cmd_start ;;
  stop)   cmd_stop ;;
  status) cmd_status ;;
  go)     PORT="${2:-8790}"; cmd_go ;;
  *) echo "usage: $0 {start|stop|status|go} [port]" >&2; exit 2 ;;
esac