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
body {{ padding: 16px; padding-bottom: env(safe-area-inset-bottom, 16px); }}

.slide-num {{
  display: inline-block;
  background: var(--orange);
  color: #fff;
  font-weight: 700;
  font-size: 14px;
  padding: 2px 10px;
  border-radius: 4px;
  margin-bottom: 8px;
}}
.slide-title {{
  font-size: 22px;
  font-weight: 700;
  color: var(--title);
  margin-bottom: 16px;
  line-height: 1.3;
}}

.card {{
  background: rgba(255,255,255,0.04);
  border: 1px solid rgba(255,255,255,0.08);
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 14px;
}}
.card-label {{
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 1.5px;
  color: var(--dim);
  margin-bottom: 10px;
}}
.card.notes .card-label {{ color: var(--gold); }}
.card.demos .card-label {{ color: var(--orange); }}

.note-item {{
  font-size: 17px;
  line-height: 1.5;
  padding: 4px 0;
  color: var(--title);
}}
.note-item::before {{
  content: "•";
  color: var(--gold);
  margin-right: 8px;
}}

.demo-block {{
  margin-bottom: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid rgba(255,255,255,0.06);
}}
.demo-block:last-child {{ border-bottom: none; margin-bottom: 0; padding-bottom: 0; }}
.demo-name {{
  font-size: 16px;
  font-weight: 700;
  color: var(--orange);
  margin-bottom: 6px;
}}
.demo-prompt {{
  font-size: 15px;
  line-height: 1.4;
  color: var(--dim);
  padding: 3px 0;
}}
.demo-prompt::before {{
  content: attr(data-n)".";
  color: var(--orange);
  font-weight: 700;
  margin-right: 6px;
}}

.no-demo {{
  font-size: 15px;
  color: var(--dim);
  font-style: italic;
}}

#status {{
  position: fixed;
  bottom: 12px;
  right: 16px;
  font-size: 11px;
  color: var(--dim);
  opacity: 0.6;
}}
</style>
</head>
<body>
<div id="app">
  <div class="slide-num" id="snum">—</div>
  <div class="slide-title" id="stitle">Loading…</div>
  <div class="card notes" id="notes-card" style="display:none">
    <div class="card-label">Notes</div>
    <div id="notes-list"></div>
  </div>
  <div class="card demos" id="demos-card" style="display:none">
    <div class="card-label">Demos</div>
    <div id="demos-list"></div>
  </div>
</div>
<div id="status">companion</div>

<script>
const SLIDES = {slides_json};
let lastPos = -1;

function render(n) {{
  const s = SLIDES[n - 1];
  if (!s) return;
  document.getElementById("snum").textContent = n;
  document.getElementById("stitle").textContent = s.title;

  // Notes
  const notesCard = document.getElementById("notes-card");
  const notesList = document.getElementById("notes-list");
  if (s.notes && s.notes.length) {{
    notesCard.style.display = "";
    notesList.innerHTML = s.notes.map(x => `<div class="note-item">${{x}}</div>`).join("");
  }} else {{
    notesCard.style.display = "none";
  }}

  // Demos
  const demosCard = document.getElementById("demos-card");
  const demosList = document.getElementById("demos-list");
  if (s.demos && s.demos.length) {{
    demosCard.style.display = "";
    demosList.innerHTML = s.demos.map(d => {{
      const prompts = d.prompts.map((p, i) =>
        `<div class="demo-prompt" data-n="${{i+1}}">${{p}}</div>`
      ).join("");
      return `<div class="demo-block"><div class="demo-name">${{d.name}}</div>${{prompts}}</div>`;
    }}).join("");
  }} else {{
    demosCard.style.display = "";
    demosList.innerHTML = `<div class="no-demo">No demo here — just talk</div>`;
  }}
}}

async function poll() {{
  try {{
    const r = await fetch("/pos");
    const d = await r.json();
    if (d.slide && d.slide !== lastPos) {{
      lastPos = d.slide;
      render(lastPos);
    }}
  }} catch(e) {{}}
  setTimeout(poll, 500);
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
