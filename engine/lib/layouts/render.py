#!/usr/bin/env python3
"""Layout renderers for the deck builder.

Each file renders one layout:  render(slide, talk_data) -> str (one <section>).
Shared helpers live in _common.py.

Geometry follows the template design language (1920x1080 canvas):
  - L1-style titles: absolute top-left (top:76px left:96px)
  - centered layouts: dead-center flex body
  - columns: left-aligned content (matches deck .l3 CSS)
Reveals use Reveal.js fragments; a print/static fallback shows everything.
"""
import re
from pathlib import Path
import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import esc, markers, footer, notes_block


def _img(path, data=None):
    """Resolve asset reference to a filename for deck/images/.
    
    - Short ID (e.g. 'squid-logo') → look up in registry → return basename
    - Full path (e.g. 'assets/images/squid-logo.png') → return basename
    - Already a filename (e.g. 'squid-logo.png') → return as-is
    """
    if not path:
        return ""
    # If it's an asset ID (no slash), look up in registry
    if "/" not in path and data and "assets" in data:
        asset = data["assets"].get(path)
        if asset:
            return Path(asset["file"]).name
    # If it's a path, just return the basename
    if "/" in path:
        return Path(path).name
    # Fallback: assume it's already a filename
    return path


# ---------------------------------------------------------------- title
def render_title(slide, data):
    c = slide["content"]
    body = f'      <div class="slide-body center-body">\n        <h2 class="big">{markers(c["title"])}</h2>\n      </div>\n'
    return (f'    <section id="s{slide["id"]}">\n{body}'
            f'{footer(slide, data)}\n{notes_block(slide)}    </section>')


# ---------------------------------------------------------------- bio
def render_bio(slide, data):
    c = slide["content"]
    items = "\n".join(f"            <li>{markers(i)}</li>" for i in c.get("items", []))
    img = c.get("image")
    qr = c.get("qr")
    media = ""
    if img or qr:
        parts = []
        if img:
            parts.append(f'          <img class="avatar" src="images/{_img(img, data)}" alt="">')
        if qr:
            parts.append(f'          <div class="qr-box"><img src="images/{_img(qr, data)}" alt=""><span class="s2-name">{esc(c.get("name",""))}</span></div>')
        media = (f'        <div class="col media-col">\n'
                 f'          <div class="s2-media">\n' + "\n".join(parts) + "\n          </div>\n        </div>\n")
    body = (f'      <div class="cols bio-cols">\n'
            f'        <div class="col list-col">\n          <ul>\n{items}\n          </ul>\n        </div>\n'
            f'{media}      </div>\n')
    t = slide.get("title", "")
    head = f'      <h2 class="tl-title">{markers(t)}</h2>\n' if t else ""
    return (f'    <section id="s{slide["id"]}">\n{head}{body}'
            f'{footer(slide, data)}\n{notes_block(slide)}    </section>')


# --------------------------------------------------------- single-image
def render_single_image(slide, data):
    c = slide["content"]
    reveal = ' fragment' if c.get("reveal") == "step" else ""
    body = f'      <div class="slide-body">\n        <img class="content{reveal}" src="images/{_img(c["image"], data)}" alt="">\n      </div>\n'
    t = slide.get("title", "")
    head = f'      <h2 class="tl-title">{markers(t)}</h2>\n' if t else ""
    return (f'    <section id="s{slide["id"]}">\n{head}{body}'
            f'{footer(slide, data)}\n{notes_block(slide)}    </section>')


# ------------------------------------------------------------- columns
def render_columns(slide, data):
    """
    Shared grid rows: every column uses the same title/content/subtitle tracks.
    content.width controls the centered container width (default 100%).
      .col-title   (kicker; empty slot keeps rows aligned when a col lacks one)
      .col-content (zone, top-aligned across columns = matches tallest)
      .col-sub     (subtitle; bottom-aligned so it sits under the zone)
    .cols is vertically centered on the page as a whole."""
    c = slide["content"]
    cols_html = []
    step = c.get("reveal") == "step"
    for ci, col in enumerate(c["columns"]):
        w = col.get("weight")
        style = f' style="grid-column:{ci + 1}; --col-align:{col.get("align", "left")}; --col-items:{"center" if col.get("align") == "center" else "flex-start"};"'
        frag = ' fragment' if (step and ci > 0) else ""
        ct = col["content"]
        ctype = ct.get("type", "list")
        # ---- title zone (always emitted; empty span keeps the grid row)
        title = f'          <span class="kicker">{markers(col["title"])}</span>\n' if col.get("title") else ""
        # ---- subtitle zone (only image subtext lives here)
        sub = ""
        if ctype == "image" and ct.get("subtext"):
            sub = f'          <p class="col-sub">{markers(ct["subtext"])}</p>\n'
        # ---- content zone
        if ctype == "code":
            # verbatim code panel (e.g. s36 agent YAML)
            lang = ct.get("language", "text")
            text = esc(ct["text"])
            block = f'          <pre class="col-code"><code class="language-{lang}">{text}</code></pre>'
        elif ctype == "paragraph":
            # flowing paragraph, no bullets (e.g. s27 description)
            block = f'          <p class="col-para">{markers(ct["text"])}</p>'
        elif ctype == "image":
            img = _img(ct["image"], data)
            parts = [f'          <img src="images/{img}" alt="">']
            if ct.get("items"):
                lis = "\n".join(f'            <li>{markers(i)}</li>' for i in ct["items"])
                parts.append(f'          <ul class="col-specs">\n{lis}\n          </ul>')
            block = "\n".join(parts)
        else:  # list
            lis = "\n".join(f"            <li>{markers(i)}</li>" for i in ct["items"])
            block = f'          <ul>\n{lis}\n          </ul>'
        cols_html.append(
            f'        <div class="col{frag}"{style}>\n'
            f'          <div class="col-title">{title}</div>\n'
            f'          <div class="col-content">{block}\n          </div>\n'
            f'          <div class="col-subzone">{sub}</div>\n'
            f'        </div>')
    tracks = " ".join(f"minmax(0, {col.get('weight', 1)}fr)" for col in c["columns"])
    width = c.get("width", "66%")
    body = f'      <div class="cols column-grid" style="grid-template-columns:{tracks}; width:{width}; max-width:100%; margin-inline:auto;">\n' + "\n".join(cols_html) + '\n      </div>\n'
    t = slide.get("title", "")
    head = f'      <h2 class="tl-title">{markers(t)}</h2>\n' if t else ""
    return (f'    <section id="s{slide["id"]}">\n{head}{body}'
            f'{footer(slide, data)}\n{notes_block(slide)}    </section>')


# ---------------------------------------------------------- title-rows
def render_title_rows(slide, data):
    c = slide["content"]
    rows = c["rows"]
    step = c.get("reveal") == "step"
    lines = []
    for k, r in enumerate(rows):
        if step and k > 0:
            lines.append(f'        <span class="fragment gold">{markers(r)}</span>')
        else:
            lines.append(f'        <span class="auto-fade">{markers(r)}</span>')
    inner = "\n".join(lines)
    body = f'      <div class="slide-body break-body">\n        {inner}\n      </div>\n'
    return (f'    <section id="s{slide["id"]}">\n{body}'
            f'{footer(slide, data)}\n{notes_block(slide)}    </section>')


# ----------------------------------------------------------- full-screen
def render_full_screen(slide, data):
    c = slide["content"]
    t = slide.get("title", "")
    head = f'      <h2 class="fs-title">{markers(t)}</h2>\n' if t else ""
    body = (f'      <img class="full" src="images/{_img(c["image"], data)}" alt="">\n'
            f'      <div class="overlay"></div>\n')
    return (f'    <section id="s{slide["id"]}">\n{body}{head}'
            f'{footer(slide, data)}\n{notes_block(slide)}    </section>')


# ------------------------------------------------------------ code-steps
def render_code_steps(slide, data):
    """One code panel; each chunk is a fragment <span> revealed in sequence.

    A chunk may start with a '## header' line — rendered bold, followed by its
    bullet lines, so related lines stay grouped (matches original s32).
    """
    c = slide["content"]
    chunks = c["chunks"]
    multi = len(chunks) > 1
    parts = []
    for ch in chunks:
        lines = ch.split("\n")
        # split off a leading markdown header if present
        inner_lines = lines
        header = None
        if lines and lines[0].startswith("## "):
            header = lines[0][3:].strip()
            inner_lines = lines[1:]
        body_html = "<br>".join(markers(l) for l in inner_lines if l != "")
        if header:
            content = f'<b>{esc(header)}</b><br>{body_html}'
        else:
            content = body_html
        if multi:
            parts.append(f'<span class="fragment cs-block">{content}</span>')
        else:
            parts.append(content)
    # Single \n between chunks: with white-space:pre-wrap a blank line would
    # double the gap (original deck uses single newlines + margin).
    inner = "\n".join(parts)
    lang = c.get("language", "text")
    body = f'      <div class="slide-body code-body">\n        <pre><code class="language-{lang}">{inner}</code></pre>\n      </div>\n'
    t = slide.get("title", "")
    head = f'      <h2 class="tl-title">{markers(t)}</h2>\n' if t else ""
    return (f'    <section class="code-slide" id="s{slide["id"]}">\n{head}{body}'
            f'{footer(slide, data)}\n{notes_block(slide)}    </section>')


# ------------------------------------------------------------- row-groups
def render_row_groups(slide, data):
    """Centered stacked rows. Each GROUP is one reveal step: all its lines are
    wrapped in a single <span class="fragment"> so they appear together."""
    c = slide["content"]
    step = c.get("reveal") == "step"
    out = []
    groups = c["groups"]
    for gi, g in enumerate(groups):
        lines_html = []
        for ln in g["lines"]:
            style = ln["style"]
            if style == "title":
                # <p>, NOT <h2> — avoids Reveal's heading rules (line-height,
                # margin, max-width) so titles share the exact box model of
                # every other row line. Sizing comes from .row-title CSS only.
                lines_html.append(f'          <p class="row-line row-title">{markers(ln["text"])}</p>')
            elif style == "code":
                lines_html.append(f'          <p class="row-line row-code">{markers(ln["text"])}</p>')
            elif style == "subtle":
                lines_html.append(f'          <p class="row-line row-subtle">{markers(ln["text"])}</p>')
            elif style == "bigtitle":
                lines_html.append(f'          <p class="row-line row-bigtitle">{markers(ln["text"])}</p>')
            else:
                lines_html.append(f'          <p class="row-line row-text">{markers(ln["text"])}</p>')
        inner = "\n".join(lines_html)
        # Every group gets .row-group (tight 8px internal spacing);
        # groups after the first are also fragments (one reveal step each).
        if step and gi > 0:
            out.append(f'        <span class="fragment row-group">\n{inner}\n        </span>')
        else:
            out.append(f'        <span class="row-group">\n{inner}\n        </span>')
    body = f'      <div class="slide-body rows-body">\n' + "\n".join(out) + '\n      </div>\n'
    t = slide.get("title", "")
    head = f'      <h2 class="tl-title">{markers(t)}</h2>\n' if t else ""
    return (f'    <section class="rows-slide" id="s{slide["id"]}">\n{head}{body}'
            f'{footer(slide, data)}\n{notes_block(slide)}    </section>')



# ---------------------------------------------------------------- cover
def render_cover(slide, data):
    """Cover/title slide: optional logo image + title + optional subtext, centered."""
    c = slide["content"]
    parts = []
    if c.get("image"):
        img = _img(c["image"], data)
        parts.append(f'        <img class="cover-logo" src="images/{img}" alt="">')
    if c.get("title", "").strip():
        parts.append(f'        <h2 class="cover-title">{markers(c["title"])}</h2>')
    if c.get("subtext"):
        parts.append(f'        <p class="cover-subtext">{markers(c["subtext"])}</p>')
    body = f'      <div class="slide-body cover-body">\n' + "\n".join(parts) + '\n      </div>\n'
    return (f'    <section id="s{slide["id"]}">\n{body}'
            f'{footer(slide, data)}\n{notes_block(slide)}    </section>')

# --------------------------------------------------------------- custom
def render_custom(slide, data):
    """Freeform: emit whatever structured content exists + ai_notes hint."""
    c = slide["content"]
    parts = []
    if "lines" in c:
        rows = []
        for k, ln in enumerate(c["lines"]):
            frag = " fragment" if k > 0 else ""
            rows.append(f'        <p class="custom-line{frag}">{markers(ln["text"])}</p>')
        parts.append('\n'.join(rows))
    if "qrs" in c:
        items = []
        for q in c["qrs"]:
            items.append(f'          <div class="qr-item"><img src="images/{_img(q["image"])}" alt="{esc(q.get("label",""))}"><span>{markers(q.get("label",""))}</span></div>')
        parts.append('        <div class="qr-row">\n' + "\n".join(items) + '\n        </div>')
    if "logo" in c or "headline" in c:
        logo = f'        <img class="open-logo" src="images/{_img(c["logo"])}" alt="">\n' if c.get("logo") else ""
        head = f'        <h2 class="open-headline">{markers(c["headline"])}</h2>\n' if c.get("headline") else ""
        parts.append(logo + head)
    body = f'      <div class="slide-body custom-body">\n' + "\n".join(parts) + '\n      </div>\n' if parts else ""
    t = None if "headline" in c else slide.get("title", "")
    head = f'      <h2 class="tl-title">{markers(t)}</h2>\n' if t else ""
    ai = slide.get("ai_notes")
    ai_comment = f'\n    <!-- AI NOTES: {esc(ai)} -->\n' if ai else ""
    return (f'    <section id="s{slide["id"]}">{ai_comment}{head}{body}'
            f'{footer(slide, data)}\n{notes_block(slide)}    </section>')
