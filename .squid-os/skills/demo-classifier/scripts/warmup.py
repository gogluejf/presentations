#!/usr/bin/env python3
"""Minimal Ollama warmup: tiny calls to load both demo models into memory."""
import json, urllib.request

OLLAMA = "http://localhost:11434"

def post(path, payload):
    req = urllib.request.Request(
        OLLAMA + path, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())

# 1) qwen3: one word, thinking off -> fast
post("/api/generate", {
    "model": "qwen3:1.7b", "prompt": "hi", "stream": False,
    "think": False, "keep_alive": "1h", "options": {"num_predict": 5},
})
print("warmed qwen3:1.7b")

# 2) tev1: trivial yes/no decision
post("/v1/systemone", {
    "model": "tev1:0.8b-q8_0",
    "state": "The color is red.",
    "questions": {"is_red": {"type": "noul", "instructions": "Is the color red?"}},
    "keep_alive": "1h",
})
print("warmed tev1:0.8b-q8_0")

# confirm loaded
req = urllib.request.Request(OLLAMA + "/api/ps")
with urllib.request.urlopen(req, timeout=10) as r:
    ps = json.loads(r.read().decode())
names = [m["name"] for m in ps.get("models", [])]
print("loaded:", ", ".join(names) if names else "(none)")
