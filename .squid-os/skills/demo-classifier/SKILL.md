---
name: demo-classifier
description: "Launches the statement→questions→probabilities classifier demo: warms both local Ollama models (qwen3:1.7b, tev1:0.8b) with tiny calls, then starts the demo web server detached via its manager script and opens it in the browser. Use when the user wants to start, restart, or check the classifier demo."
version: 1.0.0
allowed-tools: bash open read_file
---

## Overview
One-shot launcher for the decision-model demo. Warms both Ollama models with minimal payloads so inference is instant, then manages the demo server through demo_server.sh (start/stop/status/go — non-blocking, idempotent, PID-tracked) and opens the page. Never runs raw background shell one-liners.

## Variables
- `<skill-folder>` — directory containing this SKILL.md

## Instructions
All server control goes through the manager script at <skill-folder>/scripts/demo_server.sh. It is non-blocking, idempotent, and PID-tracked — do NOT run raw 'nohup ... &' or 'fuser'/'pkill' one-liners; those block or freeze the session.

To launch the demo (the normal case), run these steps in order:

1. Warm up both Ollama models with minimal payloads so the first real inference is instant:
   ```bash
   python3 <skill-folder>/scripts/warmup.py
   ```
   This sends a tiny 'hi' completion to qwen3:1.7b and a trivial yes/no ('is the color red?') to tev1:0.8b-q8_0. Keep payloads tiny — speed over quality.

2. Start the server (detached) and get the ready URL:
   ```bash
   bash <skill-folder>/scripts/demo_server.sh go
   ```
   On success it prints http://localhost:8790 and returns immediately. If it prints 'server failed to start', read /tmp/decision-demo-server.log and report the error.

3. Open the demo in the browser using @tool:open with path http://localhost:8790

4. Report that the demo is live at http://localhost:8790.

Other operations (only when asked):
- Check state: `bash <skill-folder>/scripts/demo_server.sh status`
- Stop it: `bash <skill-folder>/scripts/demo_server.sh stop`
- Restart: run stop, then go.

## Rules
- Always use demo_server.sh for any server start/stop/status. Never run raw background shell one-liners (nohup &, fuser, pkill) — they block or freeze the agent session.
- Run warmup before starting the server so models are already in memory.
- Keep warmup payloads extremely small (a word or one yes/no question).
- If 'go' reports failure, read /tmp/decision-demo-server.log and report the real error instead of claiming success.
- Do not modify decision_demo.py from this skill; it is provided as an asset.

## Output Format
```
Demo classifier ready.
- Models warmed: qwen3:1.7b, tev1:0.8b-q8_0
- Server: http://localhost:8790 (started via demo_server.sh)
- Browser: opened
```

## Examples
Input: "launch the classifier demo"
Output: warms both models, runs demo_server.sh go, opens http://localhost:8790, reports ready.

## Resources

### Scripts
| File | Description |
|---|---|
| `demo_server.sh` | Non-blocking, idempotent manager for the demo server: start/stop/status/go via nohup+setsid+disown with a PID file and health check. |
| `warmup.py` | Sends minimal payloads to load qwen3:1.7b and tev1:0.8b-q8_0 into Ollama memory, then prints loaded models. |

### Assets
- [decision_demo.py](assets/decision_demo.py) — Template or resource file
