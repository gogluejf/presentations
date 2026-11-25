#!/usr/bin/env python3
"""Companion page generator — creates a mobile-friendly speaker companion HTML.

Usage: python3 companion.py <talk-dir> <output-path>
Reads talk.json and generates a self-contained HTML file that polls /pos
and displays notes + demos as readable cards.
"""
import json
import os
import sys


def generate(talk_dir: str, output_path: str):
    talk_json = os.path.join(talk_dir, "talk.json")
    with open(talk_json) as f:
        talk = json.load(f)

    duration_min = talk.get("duration", 20)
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
  padding-bottom: 130px;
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

/* Note cards — one per note */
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

/* Demo cards — one per demo */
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

/* No demo state */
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

</style>
</head>
<body>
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
let lastPos = -1;
let slideStart = Date.now();

function render(n, since) {{
  const s = SLIDES[n - 1];
  if (!s) return;
  document.getElementById("snum").textContent = "SLIDE " + n;
  document.getElementById("stitle").textContent = s.title;
  document.getElementById("indicator").textContent = n + " / " + SLIDES.length;

  // Reset timer from server timestamp
  if (since) {{
    slideStart = since * 1000;
  }} else {{
    slideStart = Date.now();
  }}
  updateTimer();

  // Notes — one card each
  const notesSection = document.getElementById("notes-section");
  const notesList = document.getElementById("notes-list");
  if (s.notes && s.notes.length) {{
    notesSection.style.display = "";
    notesList.innerHTML = s.notes.map(x => `<div class="note-card">${{x}}</div>`).join("");
  }} else {{
    notesSection.style.display = "none";
  }}

  // Demos — one card each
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

// Navigation via /next and /prev endpoints
async function nav(dir) {{
  const endpoint = dir === 1 ? "/next" : "/prev";
  await fetch(endpoint, {{ method: "POST" }});
}}

// Timer bar — green → yellow (60s) → red (90s)
function updateTimer() {{
  const elapsed = (Date.now() - slideStart) / 1000;
  const pct = Math.min((elapsed / 90) * 100, 100);
  const fill = document.getElementById("timer-fill");
  fill.style.width = pct + "%";
  const timerEl = document.getElementById("slide-timer");
  timerEl.textContent = Math.floor(elapsed) + "s";
  if (elapsed >= 75) {{
    fill.style.background = "var(--red)";
    timerEl.style.color = "var(--red)";
  }} else if (elapsed >= 45) {{
    fill.style.background = "#e8b93d";
    timerEl.style.color = "#e8b93d";
  }} else {{
    fill.style.background = "var(--green)";
    timerEl.style.color = "var(--green)";
  }}
}}
setInterval(updateTimer, 200);

async function poll() {{
  try {{
    const r = await fetch("/pos");
    const d = await r.json();
    if (d.slide) {{
      if (d.slide !== lastPos) {{
        lastPos = d.slide;
        render(lastPos, d.since);
      }}
    }}
  }} catch(e) {{}}
  setTimeout(poll, 200);
}}
// Also grab initial position immediately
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
