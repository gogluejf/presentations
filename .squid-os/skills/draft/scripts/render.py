#!/usr/bin/env python3
"""Render a draft.md into a clean HTML overview (one card per beat) and open it.

Usage:
  render.py --talk TALK [--no-open]
"""

import argparse
import html
import re
import subprocess
import sys
from pathlib import Path

ARC_COLORS = {
    "hook": "#e8b93d",
    "problem": "#e05c5c",
    "solution": "#5ca8e0",
    "proof": "#6cc46c",
    "takeaway": "#b07ce8",
}

TYPE_ICONS = {
    "story": "📖",
    "claim": "⚡",
    "question": "❓",
    "personal": "👤",
    "transition": "➡️",
}


def parse_draft(text):
    """Parse draft.md into {title, meta: {field: value}, beats: [...]}."""
    result = {"title": "", "meta": {}, "beats": []}

    # Title
    m = re.search(r"^# (.+)$", text, re.MULTILINE)
    if m:
        result["title"] = m.group(1).strip()

    # Meta section
    meta_match = re.search(r"^## Meta\n(.*?)(^## )", text, re.MULTILINE | re.DOTALL)
    if meta_match:
        for line in meta_match.group(1).split("\n"):
            fm = re.match(r"^- \*\*(.+?):\*\* (.+)$", line.strip())
            if fm:
                key = fm.group(1).strip().lower().replace(" ", "_")
                val = fm.group(2).strip()
                if val and not val.startswith(("What should", "One sentence", "The spine", "customize per")):
                    result["meta"][key] = val

    # Beats
    beat_pattern = re.compile(r"^## Beat (\d+): (.+)$", re.MULTILINE)
    matches = list(beat_pattern.finditer(text))
    for i, m in enumerate(matches):
        n = int(m.group(1))
        title = m.group(2).strip()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        block = text[start:end]

        beat = {"num": n, "title": title, "type": "", "arc": "",
                "visual": [], "demo": [], "notes": [], "info": []}

        tm = re.search(r"^type:\s*(\S+)", block, re.MULTILINE)
        if tm:
            beat["type"] = tm.group(1)
        am = re.search(r"^arc:\s*(\S+)", block, re.MULTILINE)
        if am:
            beat["arc"] = am.group(1)

        for field in ("visual", "demo", "notes", "info"):
            sec = re.search(rf"^{field}:\n((?:\* .+\n?)*)", block, re.MULTILINE)
            if sec:
                items = re.findall(r"^\* (.+)$", sec.group(1), re.MULTILINE)
                beat[field] = [re.sub(r"\s*←.*$", "", x).strip() for x in items]

        result["beats"].append(beat)

    return result


def render_html(data):
    e = html.escape
    css = """
    * { margin: 0; padding: 0; box-sizing: border-box; }
    body {
      font-family: -apple-system, 'Segoe UI', Roboto, sans-serif;
      background: #0f1117; color: #e4e6eb;
      padding: 40px; min-height: 100vh;
    }
    .header { max-width: 1200px; margin: 0 auto 32px; }
    .header h1 { font-size: 28px; font-weight: 700; margin-bottom: 20px; color: #fff; }
    .meta-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 12px; }
    .meta-item {
      background: #1a1d27; border-radius: 10px; padding: 14px 16px;
      border-left: 3px solid #4a5568;
    }
    .meta-item .label { font-size: 11px; text-transform: uppercase; letter-spacing: 1px; color: #8b93a7; margin-bottom: 4px; }
    .meta-item .value { font-size: 14px; line-height: 1.5; color: #d1d5db; }
    .meta-item.core { border-left-color: #e8b93d; }
    .meta-item.core .value { color: #f0d78c; font-style: italic; }

    .cards { max-width: 1200px; margin: 0 auto; display: flex; flex-direction: column; gap: 16px; }
    .card {
      background: #1a1d27; border-radius: 12px; padding: 20px 24px;
      border-top: 3px solid var(--arc, #4a5568);
      position: relative;
    }
    .card-head { display: flex; align-items: baseline; gap: 12px; margin-bottom: 12px; flex-wrap: wrap; }
    .card-num {
      font-size: 13px; font-weight: 700; color: #0f1117;
      background: var(--arc, #4a5568); border-radius: 6px;
      padding: 2px 9px; min-width: 26px; text-align: center;
    }
    .card-title { font-size: 19px; font-weight: 600; color: #fff; flex: 1; }
    .badges { display: flex; gap: 6px; }
    .badge {
      font-size: 11px; padding: 2px 9px; border-radius: 20px;
      background: #2a2e3d; color: #a8b0c3;
    }
    .badge.arc { background: var(--arc, #4a5568); color: #0f1117; font-weight: 600; }

    .sections { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 14px; }
    .section { }
    .section-label {
      font-size: 10px; text-transform: uppercase; letter-spacing: 1.2px;
      color: #6b7280; margin-bottom: 6px; font-weight: 600;
    }
    .section ul { list-style: none; }
    .section li {
      font-size: 13.5px; line-height: 1.55; color: #c3c8d4;
      padding: 3px 0 3px 16px; position: relative;
    }
    .section li::before { content: "·"; position: absolute; left: 2px; color: var(--arc, #4a5568); font-weight: 700; }
    .section.demo li { color: #7ec8e8; }
    .section.visual li { color: #a8d8a8; }
    .section.info li { color: #8b93a7; font-style: italic; }
    .empty { color: #4a5060; font-size: 13px; font-style: italic; }
    """

    parts = ["<!DOCTYPE html><html><head><meta charset='utf-8'>",
             f"<title>{e(data['title'])}</title>",
             f"<style>{css}</style></head><body>"]

    # Header
    parts.append(f"<div class='header'><h1>{e(data['title'])}</h1>")
    if data["meta"]:
        parts.append("<div class='meta-grid'>")
        label_map = {"audience": "Audience", "goal": "Goal", "core_message": "Core Message",
                     "demo_strategy": "Demo Strategy", "story_arc": "Story Arc"}
        for key, val in data["meta"].items():
            cls = "meta-item core" if key == "core_message" else "meta-item"
            label = label_map.get(key, key.replace("_", " ").title())
            parts.append(f"<div class='{cls}'><div class='label'>{e(label)}</div>"
                         f"<div class='value'>{e(val)}</div></div>")
        parts.append("</div>")
    parts.append("</div>")

    # Cards
    parts.append("<div class='cards'>")
    for b in data["beats"]:
        arc = b["arc"] if b["arc"] in ARC_COLORS else ""
        color = ARC_COLORS.get(arc, "#4a5568")
        icon = TYPE_ICONS.get(b["type"], "")
        parts.append(f"<div class='card' style='--arc:{color}'>")
        parts.append("<div class='card-head'>")
        parts.append(f"<span class='card-num'>{b['num']}</span>")
        parts.append(f"<span class='card-title'>{e(b['title'])}</span>")
        parts.append("<div class='badges'>")
        if b["type"]:
            parts.append(f"<span class='badge'>{icon} {e(b['type'])}</span>")
        if arc:
            parts.append(f"<span class='badge arc'>{e(arc)}</span>")
        parts.append("</div></div>")

        parts.append("<div class='sections'>")
        for field, cls in (("notes", ""), ("demo", "demo"), ("visual", "visual"), ("info", "info")):
            items = b[field]
            parts.append(f"<div class='section {cls}'>")
            parts.append(f"<div class='section-label'>{field}</div>")
            if items:
                parts.append("<ul>" + "".join(f"<li>{e(x)}</li>" for x in items) + "</ul>")
            else:
                parts.append("<div class='empty'>—</div>")
            parts.append("</div>")
        parts.append("</div></div>")
    parts.append("</div></body></html>")
    return "".join(parts)


def cmd_render(args):
    talk_dir = Path(args.talk)
    draft_path = talk_dir / "draft.md"
    if not draft_path.exists():
        print(f"error: no draft at {draft_path}", file=sys.stderr)
        sys.exit(1)

    data = parse_draft(draft_path.read_text())
    out = talk_dir / "draft.html"
    out.write_text(render_html(data))
    print(f"Rendered {out} ({len(data['beats'])} beats)")

    if not args.no_open:
        try:
            subprocess.Popen(["firefox", str(out)])
        except FileNotFoundError:
            print("warning: firefox not found, skipping open", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description="Render draft.md to HTML overview")
    parser.add_argument("--talk", required=True, help="Path to talk directory")
    parser.add_argument("--no-open", action="store_true", help="Don't open in browser")
    args = parser.parse_args()
    cmd_render(args)


if __name__ == "__main__":
    main()
