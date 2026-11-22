#!/usr/bin/env python3
"""Shared helpers for layout renderers (engine/lib/layouts/*.py).

Each renderer module exposes:  render(slide, talk_data) -> str (one <section>)
"""
import html as _html
import re


def esc(text):
    return _html.escape(str(text), quote=False)


def markers(text):
    """Convert talk text markers to deck HTML spans.

    Unified syntax: [word|color] for all colors (gold, orange, dim, green, red).
    Order: [word|color] first (payload may contain backticks), then `code`.
    """
    t = esc(text)
    # [word|color] — unified color syntax
    t = re.sub(r'\[([^\]]+)\|(\w+)\]', r'<span class="\2">\1</span>', t)

    # `code` inline (hljs class stops highlight.js from rewriting the span inside)
    t = re.sub(r'`([^`]+)`', r'<code class="hljs">\1</code>', t)
    return t


def section_open(slide, cls=""):
    sid = slide["id"]
    bg = slide.get("bg")
    classes = " ".join(c for c in [cls, f"bg-{bg.lower()}" if bg else None] if c)
    return f'    <section id="s{sid}"{f" class={chr(34)}{classes}{chr(34)}" if classes else ""}>'


def footer(slide, data, play=None):
    n = len(data["slides"])
    i = next(k for k, s in enumerate(data["slides"]) if s["id"] == slide["id"]) + 1
    # Play icon (▶) marks demo slides — matches the original deck exactly.
    if play is None:
        play = bool(slide.get("demos"))
    play_html = '<span class="play">▶</span>' if play else ""
    return (f'      <div class="slide-footer">{play_html}'
            f'<img class="mark" src="images/squid-mark.png" alt="">'
            f'<span class="num">{i:02d}</span></div>')


def notes_block(slide):
    notes = slide.get("notes") or []
    if not notes:
        return ""
    lis = "\n".join(f"          <li>{esc(n)}</li>" for n in notes)
    return f'''      <aside class="notes">
      <ul>
{lis}
      </ul>
    </aside>
'''


def title_tag(slide, cls=""):
    t = slide.get("title")
    if not t:
        return ""
    c = f' class="{cls}"' if cls else ""
    return f"      <h2{c}>{markers(t)}</h2>\n"
