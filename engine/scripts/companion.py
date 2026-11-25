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
body {{
  padding: 20px 16px;
  padding-bottom: env(safe-area-inset-bottom, 20px);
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

/* Status dot */
#status {{
  position: fixed;
  bottom: 14px;
  right: 16px;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--green);
  opacity: 0.7;
}}
#status.offline {{ background: var(--red); }}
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
<div id="status"></div>

<script>
const SLIDES = {slides_json};
let lastPos = -1;

function render(n) {{
  const s = SLIDES[n - 1];
  if (!s) return;
  document.getElementById("snum").textContent = "SLIDE " + n;
  document.getElementById("stitle").textContent = s.title;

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

async function poll() {{
  try {{
    const r = await fetch("/pos");
    const d = await r.json();
    document.getElementById("status").classList.remove("offline");
    if (d.slide && d.slide !== lastPos) {{
      lastPos = d.slide;
      render(lastPos);
    }}
  }} catch(e) {{
    document.getElementById("status").classList.add("offline");
  }}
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
