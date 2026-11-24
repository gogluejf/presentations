#!/usr/bin/env python3
"""
Decision-model demo server (stdlib only, no deps).

Two-stage pipeline on one page:
  Stage 1: type a statement -> qwen3:1.7b proposes 3 questions + choices
  Stage 2: press again      -> tev1:0.8b scores each question via /v1/systemone

Run:  python3 decision_demo.py            (serves http://localhost:8790)
"""
import json
import time
import urllib.request
import threading
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

OLLAMA = "http://localhost:11434"
GEN_MODEL = "qwen3:1.7b"        # proposes questions
DECIDE_MODEL = "tev1:0.8b-q8_0" # scores them
KEEP_ALIVE = "1h"               # keep both warm through the talk
PORT = 8790

# In-memory command queue for remote triggering (CLI/skill -> server -> page).
# The page polls /poll every 200ms and drains pending commands. Thread-safe:
# triggers append from one handler thread, /poll drains from another.
_CMD_LOCK = threading.Lock()
_CMD_QUEUE = deque()            # each item: {"cmd": "generate"|"score", "statement": str|None}


def ollama_post(path, payload):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        OLLAMA + path, data=data, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode())


# ---------- Stage 1: generate questions with qwen3 ----------
def generate_questions(statement):
    prompt = (
        "You are a triage assistant. Given the customer statement below, generate "
        "exactly 3 sharp decision questions that would help route or assess it. "
        "For each question provide a short id, the question text, and 2-4 answer "
        "choices. Return ONLY valid JSON in this exact shape:\n"
        '{"questions":[{"id":"...","question":"...","choices":["...","..."]}]}\n\n'
        f'Customer statement: "{statement}"'
    )
    out = ollama_post("/api/generate", {
        "model": GEN_MODEL,
        "prompt": prompt,
        "stream": False,
        "think": False,          # off -> fast
        "keep_alive": KEEP_ALIVE,
        "options": {"num_predict": 300},
    })
    text = out.get("response", "").strip()
    # strip any stray code fences just in case
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    data = json.loads(text)
    qs = data["questions"][:3]
    for q in qs:
        q.setdefault("id", q.get("id") or "q")
        q["choices"] = list(q.get("choices", []))[:4]
    return qs


# ---------- Stage 2: score with the decision model ----------
def decide(statement, questions):
    qmap = {}
    for q in questions:
        qid = q["id"]
        if len(q["choices"]) >= 2:
            # choice question: criteria is an object mapping each choice -> hint
            crit = {c: c.replace("_", " ") for c in q["choices"]}
            qmap[qid] = {"type": "choice", "instructions": q["question"], "criteria": crit}
        else:
            qmap[qid] = {"type": "noul", "instructions": q["question"]}
    out = ollama_post("/v1/systemone", {
        "model": DECIDE_MODEL,
        "state": statement,
        "questions": qmap,
        "keep_alive": KEEP_ALIVE,
    })
    answers = out.get("answers", {})
    results = []
    for q in questions:
        a = answers.get(q["id"], {})
        probs = a.get("probabilities") or {}
        if not probs and "noul" in a:
            probs = {"Yes": a["noul"], "No": round(1 - a["noul"], 6)}
        top = max(probs.items(), key=lambda kv: kv[1])[0] if probs else None
        results.append({
            "id": q["id"],
            "question": q["question"],
            "choices": q["choices"],
            "probabilities": probs,
            "top": top,
            "confidence": a.get("confidence"),
        })
    return results


# ---------- HTML ----------
HTML = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Statement → Questions → Probabilities</title>
<style>
  :root{
    --bg:#0d1117; --panel:#161b22; --panel2:#1c2330; --line:#2b3444;
    --text:#e6edf3; --muted:#8b98a9; --accent:#58a6ff; --accent2:#bc8cff;
    --good:#3fb950; --warn:#d29922; --bad:#f85149;
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--text);
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
    line-height:1.5}
  .wrap{max-width:860px;margin:0 auto;padding:40px 20px 80px}
  h1{font-size:22px;font-weight:600;letter-spacing:.2px;margin:0 0 4px}
  .sub{color:var(--muted);font-size:14px;margin-bottom:28px}
  .stage-tag{display:inline-block;font-size:11px;font-weight:700;letter-spacing:1px;
    text-transform:uppercase;color:var(--accent);border:1px solid var(--line);
    border-radius:999px;padding:3px 10px;margin-bottom:14px}
  .card{background:var(--panel);border:1px solid var(--line);border-radius:14px;
    padding:20px 22px;margin-bottom:22px}
  textarea{width:100%;min-height:96px;resize:vertical;background:var(--panel2);
    color:var(--text);border:1px solid var(--line);border-radius:10px;padding:14px;
    font-size:16px;font-family:inherit}
  textarea:focus{outline:none;border-color:var(--accent)}
  .hint{color:var(--muted);font-size:13px;margin-top:10px}
  kbd{background:var(--panel2);border:1px solid var(--line);border-bottom-width:2px;
    border-radius:5px;padding:1px 6px;font-size:12px;font-family:inherit}
  button{cursor:pointer;border:none;border-radius:10px;padding:12px 18px;font-size:15px;
    font-weight:600;font-family:inherit;transition:transform .05s ease,opacity .15s}
  button:active{transform:translateY(1px)}
  button:disabled{opacity:.45;cursor:not-allowed}
  .btn-primary{background:var(--accent);color:#04121f}
  .btn-accent{background:var(--accent2);color:#1a0b2e}
  .row{display:flex;gap:12px;align-items:center;margin-top:16px}
  .statement{font-size:18px;font-style:italic;border-left:3px solid var(--accent);
    padding:6px 0 6px 16px;color:var(--text)}
  .q{background:var(--panel2);border:1px solid var(--line);border-radius:12px;
    padding:16px 18px;margin-bottom:14px}
  .q .qn{color:var(--muted);font-size:12px;font-weight:700;letter-spacing:.5px}
  .q .qt{font-size:17px;font-weight:600;margin:4px 0 12px}
  .chips{display:flex;flex-wrap:wrap;gap:8px}
  .chip{background:var(--panel);border:1px solid var(--line);border-radius:999px;
    padding:6px 14px;font-size:14px;color:var(--text)}
  /* probability bars */
  .bar-row{display:grid;grid-template-columns:150px 1fr 64px;gap:12px;align-items:center;
    margin-bottom:10px}
  .bar-label{font-size:14px;text-align:right;color:var(--muted);overflow:hidden;
    text-overflow:ellipsis;white-space:nowrap}
  .bar-track{background:var(--panel);border:1px solid var(--line);border-radius:8px;
    height:30px;position:relative;overflow:hidden}
  .bar-fill{height:100%;border-radius:7px;width:0;transition:width .8s cubic-bezier(.2,.8,.2,1)}
  .bar-pct{font-size:15px;font-weight:700;font-variant-numeric:tabular-nums}
  .win .bar-label{color:var(--text)}
  .win .bar-pct{color:var(--good)}
  .winner-badge{display:inline-block;background:rgba(63,185,80,.15);color:var(--good);
    border:1px solid rgba(63,185,80,.4);border-radius:999px;padding:2px 10px;font-size:12px;
    font-weight:700;margin-left:8px}
  .conf{color:var(--muted);font-size:12px;margin-top:6px}
  .loading{color:var(--muted);font-size:14px;display:flex;align-items:center;gap:10px}
  .spin{width:16px;height:16px;border:2px solid var(--line);border-top-color:var(--accent);
    border-radius:50%;animation:sp .8s linear infinite}
  @keyframes sp{to{transform:rotate(360deg)}}
  .err{background:rgba(248,81,73,.12);border:1px solid rgba(248,81,73,.4);color:#ffb3ad;
    border-radius:10px;padding:12px 14px;font-size:14px;margin-top:14px;white-space:pre-wrap}
  .hidden{display:none}
  .divider{height:1px;background:var(--line);margin:8px 0 22px}
</style></head>
<body>
<div class="wrap">
  <h1>Statement → Questions → Probabilities</h1>
  <div class="sub">Type a statement. <kbd>Enter</kbd> generates questions. Press again to score them.</div>

  <!-- STAGE 1 -->
  <div class="stage-tag">Stage 1 · Statement</div>
  <div class="card">
    <textarea id="stmt" placeholder="e.g. I tried to cancel my subscription three times and you just billed me again! Fix this now or I am calling my bank."></textarea>
    <div class="row">
      <button class="btn-primary" id="genBtn">Generate questions</button>
      <span class="hint">or press <kbd>Enter</kbd></span>
    </div>
    <div id="genErr" class="err hidden"></div>
  </div>

  <!-- STAGE 2a: proposed questions -->
  <div id="qBlock" class="hidden">
    <div class="stage-tag">Stage 2 · Proposed questions</div>
    <div class="card">
      <div style="color:var(--muted);font-size:12px;font-weight:700;letter-spacing:.5px;margin-bottom:8px">STATEMENT</div>
      <div class="statement" id="stmtEcho"></div>
      <div class="divider"></div>
      <div id="questions"></div>
      <div class="row">
        <button class="btn-accent" id="decideBtn">Score with classifier</button>
        <span class="hint">or press <kbd>Enter</kbd></span>
      </div>
      <div id="decideErr" class="err hidden"></div>
    </div>
  </div>

  <!-- STAGE 2b: probabilities -->
  <div id="pBlock" class="hidden">
    <div class="stage-tag">Stage 3 · Classifier probabilities</div>
    <div class="card" id="probs"></div>
  </div>

  <div id="loader" class="loading hidden"><div class="spin"></div><span id="loadTxt">Working…</span></div>
</div>

<script>
let questions = [];
let stage = 0; // 0=typing, 1=questions shown, 2=scored

const $ = id => document.getElementById(id);
const stmtEl = $('stmt');

function showLoader(t){ $('loadTxt').textContent=t; $('loader').classList.remove('hidden'); }
function hideLoader(){ $('loader').classList.add('hidden'); }
function setBusy(b){ $('genBtn').disabled=b; $('decideBtn').disabled=b; }

function renderQuestions(){
  $('stmtEcho').textContent = stmtEl.value.trim();
  const box = $('questions'); box.innerHTML='';
  questions.forEach((q,i)=>{
    const el=document.createElement('div'); el.className='q';
    el.innerHTML='<div class="qn">QUESTION '+(i+1)+'</div>'+
                 '<div class="qt"></div>';
    el.querySelector('.qt').textContent=q.question;
    const chips=document.createElement('div'); chips.className='chips';
    q.choices.forEach(c=>{ const s=document.createElement('span'); s.className='chip'; s.textContent=c; chips.appendChild(s); });
    el.appendChild(chips);
    box.appendChild(el);
  });
  $('qBlock').classList.remove('hidden');
}

function barColor(p){ return p>=0.7?'var(--good)':p>=0.4?'var(--warn)':'var(--bad)'; }

function renderProbs(results){
  const box=$('probs'); box.innerHTML='';
  results.forEach((r,i)=>{
    const el=document.createElement('div'); el.className='q';
    let head='<div class="qn">QUESTION '+(i+1)+'</div><div class="qt">'+esc(r.question);
    if(r.top) head+='<span class="winner-badge">→ '+esc(r.top)+'</span>';
    head+='</div>';
    el.innerHTML=head;
    const entries=Object.entries(r.probabilities||{});
    const max=Math.max(...entries.map(e=>e[1]),0.0001);
    entries.sort((a,b)=>b[1]-a[1]);
    entries.forEach(([label,p])=>{
      const win = label===r.top;
      const row=document.createElement('div'); row.className='bar-row'+(win?' win':'');
      row.innerHTML='<div class="bar-label"></div>'+
        '<div class="bar-track"><div class="bar-fill" style="background:'+barColor(p)+'"></div></div>'+
        '<div class="bar-pct"></div>';
      row.querySelector('.bar-label').textContent=label;
      row.querySelector('.bar-pct').textContent=(p*100).toFixed(1)+'%';
      const fill=row.querySelector('.bar-fill');
      requestAnimationFrame(()=>{ fill.style.width=(p/max*100)+'%'; });
      el.appendChild(row);
    });
    if(r.confidence!=null){
      const c=document.createElement('div'); c.className='conf';
      c.textContent='Model confidence: '+(r.confidence*100).toFixed(1)+'%';
      el.appendChild(c);
    }
    box.appendChild(el);
  });
  $('pBlock').classList.remove('hidden');
}
function esc(s){ return String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); }

async function gen(){
  const s=stmtEl.value.trim();
  if(!s) return;
  $('genErr').classList.add('hidden');
  setBusy(true); showLoader('Generating questions with qwen3…');
  try{
    const r=await fetch('/api/generate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({statement:s})});
    const d=await r.json();
    if(!r.ok) throw new Error(d.error||('HTTP '+r.status));
    questions=d.questions; stage=1;
    renderQuestions();
    $('decideBtn').scrollIntoView({behavior:'smooth',block:'center'});
  }catch(e){ $('genErr').textContent=e.message; $('genErr').classList.remove('hidden'); }
  finally{ hideLoader(); setBusy(false); }
}

async function decide(){
  if(!questions.length) return;
  $('decideErr').classList.add('hidden');
  setBusy(true); showLoader('Scoring with classifier…');
  try{
    const r=await fetch('/api/decide',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({statement:stmtEl.value.trim(),questions:questions})});
    const d=await r.json();
    if(!r.ok) throw new Error(d.error||('HTTP '+r.status));
    stage=2;
    renderProbs(d.results);
    $('pBlock').scrollIntoView({behavior:'smooth',block:'start'});
  }catch(e){ $('decideErr').textContent=e.message; $('decideErr').classList.remove('hidden'); }
  finally{ hideLoader(); setBusy(false); }
}

$('genBtn').onclick=gen;
$('decideBtn').onclick=decide;
stmtEl.addEventListener('keydown',e=>{
  if(e.key==='Enter'&&!e.shiftKey){ e.preventDefault(); gen(); }
});
document.addEventListener('keydown',e=>{
  if(e.key==='Enter'&&stage===1&&document.activeElement!==stmtEl){ e.preventDefault(); decide(); }
});

// Remote trigger: poll the server every 200ms for queued commands pushed via
// the CLI/skill (POST /trigger/generate, /trigger/score, or /trigger/reset).
// On a command, run the exact same code path as a manual click.
let polling = false;
let lastPoll = Date.now();            // heartbeat: proves the loop is alive
function doReset(){
  stmtEl.value = '';
  questions = [];
  stage = 0;
  $('questions').innerHTML = '';      // clear question cards
  $('probs').innerHTML = '';          // clear probability bars
  $('qBlock').classList.add('hidden');
  $('pBlock').classList.add('hidden');
  $('genErr').classList.add('hidden');
  $('decideErr').classList.add('hidden');
  hideLoader(); setBusy(false);       // guarantee a clean, non-busy state
}
async function pollTriggers(){
  if(polling) return;                 // don't stack polls while busy
  polling = true;
  try{
    const r = await fetch('/poll');
    const d = await r.json();
    for(const c of (d.commands||[])){
      try{
        if(c.cmd === 'generate'){
          doReset();                   // clear any prior run first
          if(c.statement){ stmtEl.value = c.statement; }
          await gen();                 // await so the guard holds until done
        } else if(c.cmd === 'score'){
          await decide();
        } else if(c.cmd === 'reset'){
          doReset();
        }
      }catch(e){ /* one bad command must not kill the loop */ }
    }
  }catch(e){ /* server briefly unavailable; ignore */ }
  finally{ polling = false; lastPoll = Date.now(); }
}
// Heartbeat / liveness probe: call demoStatus() to confirm the loop is running.
function demoStatus(){
  const ago = Date.now() - lastPoll;
  return { stage: stage, polling: polling, lastPollAgoMs: ago,
           loopAlive: ago < 1500, questions: questions.length };
}
setInterval(pollTriggers, 200);
</script>
</body></html>
"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, HTML, "text/html; charset=utf-8")
        elif self.path == "/health":
            self._send(200, json.dumps({"ok": True}))
        elif self.path == "/poll":
            # Drain all pending commands (the page calls this every 200ms).
            with _CMD_LOCK:
                cmds = list(_CMD_QUEUE)
                _CMD_QUEUE.clear()
            self._send(200, json.dumps({"commands": cmds}))
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw.decode() or "{}")
        except Exception:
            return self._send(400, json.dumps({"error": "invalid JSON"}))

        if self.path == "/api/generate":
            t0 = time.time()
            try:
                qs = generate_questions(payload["statement"])
                self._send(200, json.dumps({"questions": qs, "ms": int((time.time()-t0)*1000)}))
            except Exception as e:
                self._send(500, json.dumps({"error": str(e)}))
        elif self.path == "/api/decide":
            t0 = time.time()
            try:
                res = decide(payload["statement"], payload["questions"])
                self._send(200, json.dumps({"results": res, "ms": int((time.time()-t0)*1000)}))
            except Exception as e:
                self._send(500, json.dumps({"error": str(e)}))
        elif self.path == "/trigger/generate":
            # Queue a "fill the box + generate" command for the page's poller.
            stmt = (payload.get("statement") or "").strip()
            if not stmt:
                return self._send(400, json.dumps({"error": "statement required"}))
            with _CMD_LOCK:
                _CMD_QUEUE.append({"cmd": "generate", "statement": stmt})
            self._send(200, json.dumps({"queued": "generate"}))
        elif self.path == "/trigger/score":
            # Queue a "score" command for the page's poller.
            with _CMD_LOCK:
                _CMD_QUEUE.append({"cmd": "score", "statement": None})
            self._send(200, json.dumps({"queued": "score"}))
        elif self.path == "/trigger/reset":
            # Queue a "reset" command: clear box + hide results, back to stage 0.
            with _CMD_LOCK:
                _CMD_QUEUE.append({"cmd": "reset", "statement": None})
            self._send(200, json.dumps({"queued": "reset"}))
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def log_message(self, *a):
        pass  # quiet


if __name__ == "__main__":
    print(f"Serving on http://localhost:{PORT}")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
