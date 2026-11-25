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
  padding-bottom: 130px;
}}

/* Top progress bar */
.top-bar {{
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  height: 6px;
  background: rgba(255,255,255,0.06);
  z-index: 200;
}}
.top-bar-fill {{
  height: 100%;
  width: 0%;
  background: var(--green);
  transition: width 0.2s linear, background-color 0.5s;
}}
.top-bar-label {{
  position: fixed;
  top: 8px;
  right: 16px;
  font-size: 11px;
  font-weight: 700;
  color: var(--dim);
  z-index: 200;
}}

/* Header */
.header {{
  margin-bottom: 20px;
  padding-bottom: 16px;
  border-bottom: 2px solid rgba(240,192,64,0.2);
}}
.slide-num {{
  display: inline-block;
  background: var(--orange);
  color: #fff;
  font-weight: 800;
  font-size: 13px;
  padding: 3px 12px;
  border-radius: 6px;
  margin-bottom: 10px;
  letter-spacing: 0.5px;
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

/* Bottom bar */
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
  margin-bottom: 12px;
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
.nav-btn {{
  display: flex;
  align-items: center;
  gap: 8px;
  background: rgba(255,255,255,0.06);
  border: 1px solid rgba(255,255,255,0.1);
  border-radius: 10px;
  padding: 10px 20px;
  color: var(--title);
  font-size: 15px;
  font-weight: 700;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
}}
.nav-btn:active {{
  background: rgba(255,255,255,0.12);
  transform: scale(0.97);
}}
.nav-btn svg {{
  width: 20px;
  height: 20px;
  fill: none;
  stroke: var(--title);
  stroke-width: 2.5;
  stroke-linecap: round;
  stroke-linejoin: round;
}}
.slide-indicator {{
  font-size: 14px;
  font-weight: 700;
  color: var(--dim);
}}
.slide-timer {{
  font-size: 14px;
  font-weight: 700;
  margin-left: 8px;
  color: var(--green);
}}

/* Voice button — sponge-style gold outline avatar, bottom-right above the
   nav bar. Hold to talk: touchstart → /voice/start, touchend → /voice/stop. */
.voice-fab {{
  position: fixed;
  left: 50%;
  transform: translateX(-50%);
  bottom: calc(96px + env(safe-area-inset-bottom, 0px));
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
  bottom: calc(111px + env(safe-area-inset-bottom, 0px));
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
</style>
</head>
<body>
<!-- Top presentation progress bar -->
<div class="top-bar"><div class="top-bar-fill" id="top-fill"></div></div>
<div class="top-bar-label" id="top-label"></div>

<div class="header">
  <div class="slide-num" id="snum">—</div>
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

<button class="step-btn prev" id="step-prev" onclick="step(-1)" aria-label="Previous reveal step" title="Previous reveal step">
  <svg viewBox="0 0 24 24"><path d="M15 18l-6-6 6-6"/></svg>
</button>
<button class="step-btn next" id="step-next" onclick="step(1)" aria-label="Next reveal step" title="Next reveal step">
  <svg viewBox="0 0 24 24"><path d="M9 18l6-6-6-6"/></svg>
</button>
<!-- Voice FAB — hold to talk (sponge-style gold outline avatar) -->
<button class="voice-fab" id="voice-btn" aria-label="Hold to talk">
  <img src="images/squid-mark.png" alt="squid">
</button>

<!-- Bottom bar -->
<div class="bottom-bar">
  <div class="timer-track"><div class="timer-fill" id="timer-fill"></div></div>
  <div class="nav-row">
    <button class="nav-btn" id="btn-prev" onclick="nav(-1)">
      <svg viewBox="0 0 24 24"><path d="M15 18l-6-6 6-6"/></svg>
      Prev
    </button>
    <span class="slide-indicator" id="indicator">—</span>
    <span class="slide-timer" id="slide-timer"></span>
    <button class="nav-btn" id="btn-next" onclick="nav(1)">
      Next
      <svg viewBox="0 0 24 24"><path d="M9 18l6-6-6-6"/></svg>
    </button>
  </div>
</div>

<script>
const SLIDES = {slides_json};
const TOTAL_SLIDES = {total_slides};
const DURATION_SEC = {duration_sec};
let lastPos = -1;
let slideSince = null;   // epoch seconds when we arrived on current slide
let presStart = null;    // epoch seconds of first slide change

function render(n, since, start) {{
  const s = SLIDES[n - 1];
  if (!s) return;
  document.getElementById("snum").textContent = "SLIDE " + n;
  document.getElementById("stitle").textContent = s.title;
  document.getElementById("indicator").textContent = n + " / " + TOTAL_SLIDES;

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

// Basic haptic feedback, matching Petal Panic's touch fallback.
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

// Reveal steps use a separate API; the deck applies native Reveal next/prev.
async function step(dir) {{
  buzz(15);
  try {{
    const r = await fetch("/reveal", {{ method: "POST",
      headers: {{ "Content-Type": "application/json" }},
      body: JSON.stringify({{dir}}) }});
    if (!r.ok) console.error("Reveal command failed:", r.status);
  }} catch (e) {{ console.error("Reveal command failed:", e); }}
}}

// Navigation
async function nav(dir) {{
  buzz(15);
  try {{
    await fetch(dir === 1 ? "/next" : "/prev", {{ method: "POST" }});
  }} catch (e) {{ console.error("Slide navigation failed:", e); }}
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

// Bars update every 200ms
function updateBars() {{
  const now = Date.now() / 1000;
  const curSlide = lastPos;

  // --- Top bar: presentation progress ---
  const topFill = document.getElementById("top-fill");
  const topLabel = document.getElementById("top-label");
  if (presStart) {{
    const elapsed = now - presStart;
    const pct = Math.min((elapsed / DURATION_SEC) * 100, 100);
    topFill.style.width = pct + "%";

    // Smooth pace check: fraction of current slide used
    const remainingTime = Math.max(DURATION_SEC - elapsed, 1);
    const remainingSlides = Math.max(TOTAL_SLIDES - curSlide, 1);
    const budget = remainingTime / remainingSlides;
    const timeOnSlide = slideSince ? (now - slideSince) : 0;
    const slideFraction = Math.min(timeOnSlide / budget, 1);
    const expectedProgress = (curSlide - 1 + slideFraction) / TOTAL_SLIDES;
    const actualProgress = elapsed / DURATION_SEC;
    const behind = actualProgress - expectedProgress;

    if (behind > 0.15) {{
      topFill.style.background = "var(--red)";
    }} else if (behind > 0.05) {{
      topFill.style.background = "#e8b93d";
    }} else {{
      topFill.style.background = "var(--green)";
    }}

    const elapsedMin = Math.floor(elapsed / 60);
    const elapsedSec = Math.floor(elapsed % 60);
    const totalMin = Math.floor(DURATION_SEC / 60);
    topLabel.textContent = `${{elapsedMin}}:${{String(elapsedSec).padStart(2,'0')}} / ${{totalMin}}:00`;
  }} else {{
    topFill.style.width = "0%";
    topLabel.textContent = "";
  }}

  // --- Bottom bar: per-slide dynamic budget ---
  const botFill = document.getElementById("timer-fill");
  const timerEl = document.getElementById("slide-timer");
  if (presStart && slideSince) {{
    const elapsed = now - presStart;
    const remainingTime = Math.max(DURATION_SEC - elapsed, 1);
    const remainingSlides = Math.max(TOTAL_SLIDES - curSlide, 1);
    const budget = remainingTime / remainingSlides;
    const timeOnSlide = now - slideSince;
    const pct = Math.min((timeOnSlide / budget) * 100, 100);
    botFill.style.width = pct + "%";

    timerEl.textContent = Math.floor(timeOnSlide) + "s / " + Math.round(budget) + "s";

    if (timeOnSlide > budget * 0.85) {{
      botFill.style.background = "var(--red)";
      timerEl.style.color = "var(--red)";
    }} else if (timeOnSlide > budget * 0.7) {{
      botFill.style.background = "#e8b93d";
      timerEl.style.color = "#e8b93d";
    }} else {{
      botFill.style.background = "var(--green)";
      timerEl.style.color = "var(--green)";
    }}
  }} else {{
    botFill.style.width = "0%";
    timerEl.textContent = "";
  }}
}}
setInterval(updateBars, 200);

// Keyboard navigation: left/right arrows
document.addEventListener("keydown", function(e) {{
  if (e.key === "ArrowRight") nav(1);
  if (e.key === "ArrowLeft") nav(-1);
}});

// Poll server
async function poll() {{
  try {{
    const r = await fetch("/pos");
    const d = await r.json();
    if (d.slide && d.slide !== lastPos) {{
      const previous = lastPos;
      lastPos = d.slide;
      render(lastPos, d.since, d.start);
      // Haptic confirmation only for whole-slide changes, not reveal steps.
      if (previous > 0) {{
        console.log("companion: slide changed", previous, "→", d.slide);
        buzz([25,40,25]);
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
