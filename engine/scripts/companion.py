#!/usr/bin/env python3
"""Companion page generator — creates a mobile-friendly speaker companion HTML.

Usage: python3 companion.py <talk-dir> <output-path>
Reads talk.json and generates a self-contained HTML file that polls /pos
and displays notes + demos as readable cards, plus two timer bars:
  - Top bar: presentation progress (elapsed / duration)
  - Bottom bar: per-slide budget (dynamic: remaining_time / remaining_slides)
"""
import json
import os
import sys


def generate(talk_dir: str, output_path: str):
    talk_json = os.path.join(talk_dir, "talk.json")
    with open(talk_json) as f:
        talk = json.load(f)

    duration_min = talk.get("duration", 30)
    slides_data = []
    for i, s in enumerate(talk["slides"], 1):
        slides_data.append({
            "n": i,
            "title": s.get("title", f"Slide {i}"),
            "notes": s.get("notes", []),
            "demos": [
                {"name": d["name"], "prompts": d.get("prompts", [])}
                for d in s.get("demos", [])
            ],
        })

    slides_json = json.dumps(slides_data)
    total_slides = len(slides_data)
    duration_sec = duration_min * 60

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no">
<title>Companion</title>
<style>
:root {{
  --bg-a-top: #231924;
  --bg-a-bot: #251b26;
  --bg-b-top: #1e1420;
  --bg-b-bot: #231924;
  --title: #f4e8e0;
  --dim: #a89aa2;
  --gold: #f0c040;
  --orange: #f08912;
  --green: #40d880;
  --red: #e04050;
}}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
html, body {{
  background: linear-gradient(180deg, var(--bg-a-top), var(--bg-a-bot));
  color: var(--title);
  font-family: "Segoe UI", "Inter", "Cantarell", system-ui, sans-serif;
  min-height: 100vh;
  -webkit-font-smoothing: antialiased;
}}
body {{
  padding: 20px 16px;
  padding-top: 14px;
  padding-bottom: 110px;
}}

/* Top bars — stacked: presentation progress over slide budget */
.top-bars {{
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  z-index: 200;
}}
.bar-row {{
  height: 6px;
  background: rgba(255,255,255,0.06);
}}
.bar-fill {{
  height: 100%;
  width: 0%;
  background: var(--green);
  transition: width 0.2s linear, background-color 0.5s;
}}

/* Header */
.header {{
  margin-bottom: 20px;
  padding-top: 12px;
  padding-bottom: 16px;
  border-bottom: 2px solid rgba(240,192,64,0.2);
}}
.status-row {{
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  gap: 8px;
  text-align: center;
  margin-bottom: 12px;
}}
.status-cell {{
  background: rgba(255,255,255,0.04);
  border-radius: 8px;
  padding: 8px 4px;
}}
.status-cell.good {{ background: rgba(64, 216, 128, 0.10); }}
.status-cell.warn {{ background: rgba(232, 185, 61, 0.12); }}
.status-cell.bad  {{ background: rgba(224, 64, 80, 0.14); }}
.status-value {{
  display: block;
  font-size: 17px;
  font-weight: 800;
  color: var(--title);
  line-height: 1.2;
}}
.status-value.good {{ color: var(--green); }}
.status-value.warn {{ color: #e8b93d; }}
.status-value.bad {{ color: var(--red); }}
.status-key {{
  display: block;
  font-size: 9px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 1.5px;
  color: var(--dim);
  margin-top: 2px;
}}
.slide-title {{
  font-size: 24px;
  font-weight: 800;
  color: var(--title);
  line-height: 1.3;
}}

/* Section labels */
.section-label {{
  font-size: 11px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 2px;
  margin-bottom: 10px;
  margin-top: 20px;
}}
.section-label.notes {{ color: var(--gold); }}
.section-label.demos {{ color: var(--orange); }}

/* Note cards */
.note-card {{
  background: rgba(240,192,64,0.06);
  border-left: 4px solid var(--gold);
  border-radius: 0 10px 10px 0;
  padding: 14px 16px;
  margin-bottom: 10px;
  font-size: 17px;
  line-height: 1.5;
  color: var(--title);
}}

/* Demo cards */
.demo-card {{
  background: rgba(240,137,18,0.06);
  border-left: 4px solid var(--orange);
  border-radius: 0 10px 10px 0;
  padding: 14px 16px;
  margin-bottom: 12px;
}}
.demo-name {{
  font-size: 17px;
  font-weight: 800;
  color: var(--orange);
  margin-bottom: 8px;
}}
.demo-prompt {{
  font-size: 15px;
  line-height: 1.5;
  color: var(--dim);
  padding: 4px 0;
  padding-left: 20px;
  position: relative;
}}
.demo-prompt::before {{
  content: attr(data-n) ".";
  position: absolute;
  left: 0;
  top: 4px;
  color: var(--dim);
  font-size: 14px;
  font-weight: 400;
}}

.no-demo {{
  font-size: 16px;
  color: var(--dim);
  font-style: italic;
  padding: 12px 16px;
  background: rgba(255,255,255,0.03);
  border-radius: 10px;
  margin-bottom: 10px;
}}

/* Bottom bar — slide budget timer */
.bottom-bar {{
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  background: rgba(30,20,32,0.95);
  border-top: 1px solid rgba(255,255,255,0.08);
  padding: 12px 16px;
  padding-bottom: calc(env(safe-area-inset-bottom, 0px) + 10px);
  z-index: 100;
}}
.timer-track {{
  width: 100%;
  height: 6px;
  background: rgba(255,255,255,0.08);
  border-radius: 3px;
  margin-bottom: 10px;
  overflow: hidden;
}}
.timer-fill {{
  height: 100%;
  width: 0%;
  border-radius: 3px;
  background: var(--green);
  transition: width 0.2s linear, background-color 0.5s;
}}
.nav-row {{
  display: flex;
  justify-content: space-between;
  align-items: center;
}}
.slide-indicator {{
  font-size: 14px;
  font-weight: 700;
  color: var(--dim);
}}
.slide-timer {{
  font-size: 14px;
  font-weight: 700;
  color: var(--green);
}}

/* Voice button — sponge-style gold outline avatar, bottom-right above the
   nav bar. Hold to talk: touchstart → /voice/start, touchend → /voice/stop. */
.voice-fab {{
  position: fixed;
  left: 50%;
  transform: translateX(-50%);
  bottom: calc(72px + env(safe-area-inset-bottom, 0px));
  width: 76px;
  height: 76px;
  border-radius: 50%;
  background: rgba(23,24,31,0.97);
  border: 2.5px solid var(--gold);
  box-shadow: 0 0 0 4px rgba(240,192,64,0.12), 0 4px 18px rgba(0,0,0,0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 110;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
  touch-action: none;
  user-select: none;
  transition: transform 0.1s, box-shadow 0.2s, border-color 0.2s;
}}
.voice-fab img {{
  width: 48px;
  height: 48px;
  object-fit: contain;
  pointer-events: none;
}}
.voice-fab.recording {{
  transform: translateX(-50%) scale(1.06);
}}
.voice-fab.recording {{
  border-color: var(--orange);
  box-shadow: 0 0 0 6px rgba(240,137,18,0.25), 0 0 24px rgba(240,137,18,0.5);
  animation: voice-pulse 1.2s ease-in-out infinite;
}}
@keyframes voice-pulse {{
  0%, 100% {{ box-shadow: 0 0 0 6px rgba(240,137,18,0.25), 0 0 24px rgba(240,137,18,0.5); }}
  50% {{ box-shadow: 0 0 0 10px rgba(240,137,18,0.35), 0 0 34px rgba(240,137,18,0.7); }}
}}
/* Reveal arrows flank the voice button; slide Prev/Next remain separate. */
.step-btn {{
  position: fixed;
  bottom: calc(86px + env(safe-area-inset-bottom, 0px));
  width: 46px; height: 46px; border-radius: 50%;
  background: rgba(23,24,31,0.97);
  border: 1.5px solid rgba(240,192,64,0.55);
  color: var(--gold); display: flex;
  align-items: center; justify-content: center;
  z-index: 110; cursor: pointer; touch-action: manipulation;
  -webkit-tap-highlight-color: transparent;
  user-select: none;
  box-shadow: 0 0 0 3px rgba(240,192,64,0.1), 0 4px 14px rgba(0,0,0,0.45);
  transition: transform 0.1s ease, box-shadow 0.18s ease, background 0.18s ease;
}}
.step-btn:active {{
  background: rgba(240,192,64,0.18);
  transform: scale(0.95);
  box-shadow: 0 0 0 5px rgba(240,192,64,0.22), 0 0 18px rgba(240,192,64,0.45);
}}
.step-btn svg {{ width: 20px; height: 20px; fill: none;
  stroke: currentColor; stroke-width: 2.5; stroke-linecap: round; stroke-linejoin: round; }}
.step-btn.prev {{ left: calc(50% - 104px); }}
.step-btn.next {{ left: calc(50% + 58px); }}
/* Slide-skip buttons (<< / >>) flank the step buttons on the outer edges. */
.skip-btn {{
  position: fixed;
  bottom: calc(86px + env(safe-area-inset-bottom, 0px));
  width: 42px; height: 42px; border-radius: 50%;
  background: rgba(23,24,31,0.97);
  border: 1.5px solid rgba(168,154,162,0.5);
  color: var(--dim); display: flex;
  align-items: center; justify-content: center;
  z-index: 110; cursor: pointer; touch-action: manipulation;
  -webkit-tap-highlight-color: transparent;
  user-select: none;
  box-shadow: 0 0 0 3px rgba(168,154,162,0.08), 0 4px 14px rgba(0,0,0,0.45);
  transition: transform 0.1s ease, box-shadow 0.18s ease, background 0.18s ease;
}}
.skip-btn:active {{
  background: rgba(168,154,162,0.18);
  transform: scale(0.95);
  box-shadow: 0 0 0 5px rgba(168,154,162,0.2), 0 0 18px rgba(168,154,162,0.4);
}}
.skip-btn svg {{ width: 20px; height: 20px; fill: none;
  stroke: currentColor; stroke-width: 2.5; stroke-linecap: round; stroke-linejoin: round; }}
.skip-btn.prev {{ left: calc(50% - 168px); }}
.skip-btn.next {{ left: calc(50% + 126px); }}
</style>
</head>
<body>
<!-- Top bars: presentation progress over slide budget -->
<div class="top-bars">
  <div class="bar-row"><div class="bar-fill" id="pres-fill"></div></div>
  <div class="bar-row"><div class="bar-fill" id="slide-fill"></div></div>
</div>

<div class="header">
  <div class="status-row">
    <div class="status-cell">
      <span class="status-value" id="c-slide">—/—</span>
      <span class="status-key">Slide</span>
    </div>
    <div class="status-cell">
      <span class="status-value" id="c-slide-sec"></span>
      <span class="status-key">Slide time</span>
    </div>
    <div class="status-cell">
      <span class="status-value" id="c-total"></span>
      <span class="status-key">Total</span>
    </div>
  </div>
  <div class="slide-title" id="stitle">Loading…</div>
</div>
<div id="notes-section" style="display:none">
  <div class="section-label notes">Notes</div>
  <div id="notes-list"></div>
</div>
<div id="demos-section">
  <div class="section-label demos">Demos</div>
  <div id="demos-list"></div>
</div>

<button class="skip-btn prev" id="skip-prev" onclick="skipSlide(-1)" aria-label="Previous slide" title="Previous slide (skip fragments)">
  <svg viewBox="0 0 24 24"><path d="M18 18l-6-6 6-6"/><path d="M12 18l-6-6 6-6"/></svg>
</button>
<button class="step-btn prev" id="step-prev" onclick="step(-1)" aria-label="Previous step" title="Previous step">
  <svg viewBox="0 0 24 24"><path d="M15 18l-6-6 6-6"/></svg>
</button>
<button class="step-btn next" id="step-next" onclick="step(1)" aria-label="Next step" title="Next step">
  <svg viewBox="0 0 24 24"><path d="M9 18l6-6-6-6"/></svg>
</button>
<button class="skip-btn next" id="skip-next" onclick="skipSlide(1)" aria-label="Next slide" title="Next slide (skip fragments)">
  <svg viewBox="0 0 24 24"><path d="M6 18l6-6-6-6"/><path d="M12 18l6-6-6-6"/></svg>
</button>
<!-- Voice FAB — hold to talk (sponge-style gold outline avatar) -->
<button class="voice-fab" id="voice-btn" aria-label="Hold to talk">
  <img src="images/squid-mark.png" alt="squid">
</button>

<!-- Bottom bar — slide budget timer -->
<div class="bottom-bar">
  <div class="timer-track"><div class="timer-fill" id="timer-fill"></div></div>
  <div class="nav-row">
    <span class="slide-indicator" id="indicator">—</span>
    <span class="slide-timer" id="slide-timer"></span>
  </div>
</div>

<script>
const SLIDES = {slides_json};
const TOTAL_SLIDES = {total_slides};
const DURATION_SEC = {duration_sec};
let lastPos = -1;
let slideSince = null;   // epoch seconds when we arrived on current slide
let presStart = null;    // epoch seconds of first slide change

function fmtClock(sec) {{
  sec = Math.max(0, Math.floor(sec));
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return m + ":" + String(s).padStart(2, "0");
}}

function render(n, since, start) {{
  const s = SLIDES[n - 1];
  if (!s) return;
  document.getElementById("stitle").textContent = s.title;
  document.getElementById("indicator").textContent = n + " / " + TOTAL_SLIDES;
  document.getElementById("c-slide").textContent = n;

  slideSince = since ? since : Date.now() / 1000;
  presStart = start ? start : null;
  updateBars();

  // Notes
  const notesSection = document.getElementById("notes-section");
  const notesList = document.getElementById("notes-list");
  if (s.notes && s.notes.length) {{
    notesSection.style.display = "";
    notesList.innerHTML = s.notes.map(x => `<div class="note-card">${{x}}</div>`).join("");
  }} else {{
    notesSection.style.display = "none";
  }}

  // Demos
  const demosList = document.getElementById("demos-list");
  if (s.demos && s.demos.length) {{
    demosList.innerHTML = s.demos.map(d => {{
      const prompts = d.prompts.map((p, i) =>
        `<div class="demo-prompt" data-n="${{i+1}}">${{p}}</div>`
      ).join("");
      return `<div class="demo-card"><div class="demo-name">${{d.name}}</div>${{prompts}}</div>`;
    }}).join("");
  }} else {{
    demosList.innerHTML = `<div class="no-demo">No demo here — just talk</div>`;
  }}
}}

// Basic haptic feedback.
let _vibrateWarned = false;
function buzz(pattern) {{
  if (!navigator.vibrate) {{
    if (!_vibrateWarned) {{
      _vibrateWarned = true;
      console.warn("companion: vibration not available in this browser/context");
    }}
    return;
  }}
  try {{ navigator.vibrate(pattern); }} catch {{}}
}}

// One nav verb for everything: POST /step {dir}. The server advances one
// fragment and falls through to the next/prev slide at the edges. We then
// poll /state until actual == target (confirmed) and reflect that on the
// button: pending → ok (green) or fail (red). Buzz only on confirmation.
let _navBusy = false;
async function step(dir) {{
  if (_navBusy) return;
  _navBusy = true;
  buzz(15);  // immediate touch feedback on press
  try {{
    const r = await fetch("/step", {{ method: "POST",
      headers: {{ "Content-Type": "application/json" }},
      body: JSON.stringify({{dir}}) }});
    if (!r.ok) throw new Error("HTTP " + r.status);
    // No buzz here: the single ack buzz fires in poll() when the slide
    // actually changes. Buzzing both would double-vibrate on every press.
    const deadline = Date.now() + 1500;
    while (Date.now() < deadline) {{
      await new Promise(res => setTimeout(res, 150));
      const sr = await fetch("/state");
      const d = await sr.json();
      if (d.confirmed && d.actual && d.actual.slide === d.target.slide
          && d.actual.frag === d.target.frag) {{
        return;
      }}
    }}
    console.warn("step not confirmed within 1.5s");
  }} catch (e) {{
    console.error("Step failed:", e);
  }} finally {{
    _navBusy = false;
  }}
}}

// Whole-slide skip: jump to current slide ±1 at frag 0 via /go. Reads the
// live actual position first so it's immune to manual navigation in between.
async function skipSlide(dir) {{
  if (_navBusy) return;
  _navBusy = true;
  buzz(15);
  try {{
    const sr = await fetch("/state");
    const st = await sr.json();
    const cur = (st.actual || {{}}).slide || 1;
    const total = st.total || TOTAL_SLIDES;
    const target = cur + dir;
    if (target < 1 || target > total) return;  // at an edge — do nothing
    const r = await fetch("/go", {{ method: "POST",
      headers: {{ "Content-Type": "application/json" }},
      body: JSON.stringify({{ slide: target, frag: 0 }}) }});
    if (!r.ok) throw new Error("HTTP " + r.status);
    const deadline = Date.now() + 1500;
    while (Date.now() < deadline) {{
      await new Promise(res => setTimeout(res, 150));
      const pr = await fetch("/state");
      const d = await pr.json();
      if (d.confirmed && d.actual && d.actual.slide === d.target.slide
          && d.actual.frag === d.target.frag) {{
        return;
      }}
    }}
    console.warn("skip not confirmed within 1.5s");
  }} catch (e) {{
    console.error("Skip failed:", e);
  }} finally {{
    _navBusy = false;
  }}
}}

// Voice — hold to talk. touchstart → /voice/start, touchend/cancel →
// /voice/stop. Mouse fallback for desktop testing. The button shows a
// pulsing orange ring while recording (polled from /voice/status).
(function() {{
  const btn = document.getElementById("voice-btn");
  let holding = false;

  async function voiceCmd(action) {{
    try {{
      await fetch("/voice/" + action, {{ method: "POST" }});
    }} catch(e) {{}}
  }}
  function down(e) {{
    e.preventDefault();
    if (holding) return;
    holding = true;
    buzz(20);
    btn.classList.add("recording");
    voiceCmd("start");
  }}
  function up(e) {{
    e.preventDefault();
    if (!holding) return;
    holding = false;
    buzz([20,40,20]);
    btn.classList.remove("recording");
    voiceCmd("stop");
  }}
  btn.addEventListener("touchstart", down, {{ passive: false }});
  btn.addEventListener("touchend", up, {{ passive: false }});
  btn.addEventListener("touchcancel", up, {{ passive: false }});
  btn.addEventListener("mousedown", down);
  window.addEventListener("mouseup", up);

  // Keep the visual honest: if the gateway says we're recording (e.g. after
  // a page reload mid-capture), mirror it.
  setInterval(async () => {{
    try {{
      const r = await fetch("/voice/status");
      const d = await r.json();
      const rec = d.state === "recording" || d.state === "starting";
      btn.classList.toggle("recording", rec || holding);
    }} catch(e) {{}}
  }}, 800);
}})();

// Bars + status cells update every 200ms.
// Top bar 1: presentation progress (elapsed / duration), pace-colored.
// Top bar 2: per-slide dynamic budget (time on slide vs remaining/remaining).
function updateBars() {{
  const now = Date.now() / 1000;
  const curSlide = lastPos > 0 ? lastPos : 1;

  const presFill = document.getElementById("pres-fill");
  const slideFill = document.getElementById("slide-fill");
  const cSlideSec = document.getElementById("c-slide-sec");
  const cTotal = document.getElementById("c-total");

  if (presStart) {{
    const elapsed = now - presStart;
    const remainingTime = Math.max(DURATION_SEC - elapsed, 1);
    const remainingSlides = Math.max(TOTAL_SLIDES - curSlide, 1);
    const budget = remainingTime / remainingSlides;
    const timeOnSlide = slideSince ? (now - slideSince) : 0;

    // --- Presentation bar ---
    const pct = Math.min((elapsed / DURATION_SEC) * 100, 100);
    presFill.style.width = pct + "%";

    // Pace check: where we are vs where the linear plan says we should be.
    const slideFraction = Math.min(timeOnSlide / budget, 1);
    const expectedProgress = (curSlide - 1 + slideFraction) / TOTAL_SLIDES;
    const actualProgress = elapsed / DURATION_SEC;
    const behind = actualProgress - expectedProgress;

    let color = "var(--green)";
    if (behind > 0.15) color = "var(--red)";
    else if (behind > 0.05) color = "#e8b93d";
    presFill.style.background = color;
    cTotal.className = "status-value" + (color === "var(--red)" ? " bad" : color === "#e8b93d" ? " warn" : " good");
    cTotal.closest(".status-cell").className = "status-cell " + (color === "var(--red)" ? "bad" : color === "#e8b93d" ? "warn" : "good");
    cTotal.textContent = fmtClock(elapsed);

    // --- Bottom slide budget bar ---
    const botFill = document.getElementById("timer-fill");
    const timerEl = document.getElementById("slide-timer");
    const spct = Math.min((timeOnSlide / budget) * 100, 100);
    botFill.style.width = spct + "%";
    let scolor = "var(--green)";
    if (timeOnSlide > budget * 0.85) scolor = "var(--red)";
    else if (timeOnSlide > budget * 0.7) scolor = "#e8b93d";
    botFill.style.background = scolor;
    timerEl.style.color = scolor;
    cSlideSec.className = "status-value" + (scolor === "var(--red)" ? " bad" : scolor === "#e8b93d" ? " warn" : " good");
    cSlideSec.closest(".status-cell").className = "status-cell " + (scolor === "var(--red)" ? "bad" : scolor === "#e8b93d" ? "warn" : "good");
    cSlideSec.textContent = Math.floor(timeOnSlide) + "s";
    timerEl.textContent = Math.floor(timeOnSlide) + "s / ~" + Math.round(budget) + "s";
  }} else {{
    presFill.style.width = "0%";
    slideFill.style.width = "0%";
    [cTotal, cSlideSec].forEach(el => el.closest(".status-cell").className = "status-cell good");
    document.getElementById("timer-fill").style.width = "0%";
    cSlideSec.className = "status-value";
    cTotal.className = "status-value";
    [cTotal, cSlideSec].forEach(el => el.closest(".status-cell").className = "status-cell");
    document.getElementById("slide-timer").style.color = "";
    cSlideSec.textContent = "";
    cTotal.textContent = "0:00";
    document.getElementById("slide-timer").textContent = "";
  }}
}}
setInterval(updateBars, 200);

// Keyboard navigation: arrows = step, Shift+arrows = skip whole slide
document.addEventListener("keydown", function(e) {{
  if (e.key === "ArrowRight") {{ e.shiftKey ? skipSlide(1) : step(1); }}
  if (e.key === "ArrowLeft")  {{ e.shiftKey ? skipSlide(-1) : step(-1); }}
}});

// Poll server — /state is the single source of truth.
async function poll() {{
  try {{
    const r = await fetch("/state", {{cache: "no-store"}});
    const d = await r.json();
    const a = d.actual || {{}};
    // Reset can change timestamps without changing the slide number.
    slideSince = d.since || Date.now() / 1000;
    presStart = d.start || null;
    updateBars();
    if (a.slide && a.slide !== lastPos) {{
      const previous = lastPos;
      lastPos = a.slide;
      render(lastPos, d.since, d.start);
      if (previous > 0) {{
        console.log("companion: slide changed", previous, "→", a.slide);
        buzz([25, 40, 25]);  // the single ack — covers press AND manual moves
      }}
    }}
  }} catch(e) {{}}
  setTimeout(poll, 200);
}}
poll();
</script>
</body>
</html>"""

    with open(output_path, "w") as f:
        f.write(html)
    print(f"companion written to {output_path}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(f"usage: {sys.argv[0]} <talk-dir> <output-path>")
        sys.exit(1)
    generate(sys.argv[1], sys.argv[2])
