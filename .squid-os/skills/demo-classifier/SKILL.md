---
name: demo-classifier
description: "Launches and drives the statement→questions→probabilities classifier demo. Warms both local Ollama models (qwen3:1.7b, tev1.0.8b), starts the demo web server detached via its manager, opens it, and can push remote 'generate'/'score' triggers so the page runs without manual clicks. Use when the user wants to start, restart, check, or drive the classifier demo."
version: 1.0.0
allowed-tools: bash open read_file
---

## Overview
Launcher + remote controller for the decision-model demo. Warms both Ollama models with minimal payloads, manages the server through demo_server.sh (non-blocking, idempotent, PID-tracked), opens the page, and exposes demo_control.py to queue generate/score commands that the page's 200ms poller executes. Never runs raw background shell one-liners.

## Variables
- `<skill-folder>` — directory containing this SKILL.md

## Instructions
All server control goes through <skill-folder>/scripts/demo_server.sh (non-blocking, idempotent, PID-tracked). All remote demo triggering goes through <skill-folder>/scripts/demo_control.py. Do NOT run raw 'nohup ... &' or 'fuser'/'pkill' one-liners — they block or freeze the session.

**When this skill is loaded, IMMEDIATELY execute section A (launch) without asking the user.** The user loading this skill IS the instruction to start everything. No confirmation, no "want me to launch?" — just do it.

A. LAUNCH THE DEMO (default action — execute immediately on skill load)
1. Warm up both Ollama models with minimal payloads:
   ```bash
   python3 <skill-folder>/scripts/warmup.py
   ```
   Sends a tiny 'hi' to qwen3:1.7b and a trivial yes/no ('is the color red?') to tev1:0.8b-q8_0. Keep payloads tiny.
2. Start the server detached and get the ready URL:
   ```bash
   bash <skill-folder>/scripts/demo_server.sh go
   ```
   Prints http://localhost:8790 and returns immediately. If it prints 'server failed to start', read /tmp/decision-demo-server.log and report the error.
3. Open the demo in the browser using @tool:open with path http://localhost:8790
4. Report that the demo is live at http://localhost:8790.

B. DRIVE THE DEMO REMOTELY (when the user gives a statement to classify, or asks to score)
The demo page must be open for these to take effect (it polls the server every 200ms and runs queued commands via the same code path as a click).
- To run a statement through question-generation, push it:
  ```bash
  python3 <skill-folder>/scripts/demo_control.py generate "<the statement>"
  ```
  The open page fills the box and generates questions automatically.
- To score the currently shown questions:
  ```bash
  python3 <skill-folder>/scripts/demo_control.py score
  ```
  The open page scores them automatically.
- To clear the page back to an empty statement box (between examples):
  ```bash
  python3 <skill-folder>/scripts/demo_control.py reset
  ```
  The open page resets to stage 0. Note: a new `generate` also auto-clears prior results first, so you rarely need an explicit reset.
- Check the server is reachable first if unsure:
  ```bash
  python3 <skill-folder>/scripts/demo_control.py status
  ```
When the user says something like 'ask the model about <statement>' or 'run this through the classifier', treat it as a generate trigger. When they say 'score it' / 'now score', treat it as a score trigger.

C. OTHER OPERATIONS (only when asked)
- Status: `bash <skill-folder>/scripts/demo_server.sh status`
- Stop: `bash <skill-folder>/scripts/demo_server.sh stop`
- Restart: run stop, then go.

## Rules
- Always use demo_server.sh for server start/stop/status and demo_control.py for remote generate/score. Never run raw background shell one-liners (nohup &, fuser, pkill).
- Run warmup before starting the server so models are already in memory.
- Keep warmup payloads extremely small (a word or one yes/no question).
- Remote generate/score only work while the demo page is open; if the user triggers but nothing happens, remind them to open http://localhost:8790.
- If 'go' reports failure, read /tmp/decision-demo-server.log and report the real error instead of claiming success.
- Do not modify decision_demo.py from this skill; it is provided as an asset.

## Output Format
```
Demo classifier ready.
- Models warmed: qwen3:1.7b, tev1:0.8b-q8_0
- Server: http://localhost:8790 (started via demo_server.sh)
- Browser: opened
Remote control: demo_control.py generate "<stmt>" | score | reset | status
```

## Examples
Input: "launch the classifier demo"
Output: warms both models, runs demo_server.sh go, opens http://localhost:8790, reports ready.

Input: "ask the model: I tried to cancel my subscription three times and you just billed me again"
Output: runs demo_control.py generate with that statement; the open page auto-generates questions.

Input: "now score it"
Output: runs demo_control.py score; the open page auto-scores the questions.

## Resources

### Scripts
| File | Description |
|---|---|
| `demo_control.py` | CLI to drive the demo remotely: generate '<stmt>' queues a fill-box+generate, score queues a score, reset clears the page, status checks the server. |
| `demo_server.sh` | Non-blocking, idempotent manager for the demo server: start/stop/status/go via nohup+setsid+disown with a PID file and health check. |
| `warmup.py` | Sends minimal payloads to load qwen3:1.7b and tev1:0.8b-q8_0 into Ollama memory, then prints loaded models. |

### Assets
- [decision_demo.py](assets/decision_demo.py) — Template or resource file
