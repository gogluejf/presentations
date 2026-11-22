#!/usr/bin/env python3
"""Deck builder skill CLI — build the Reveal.js deck from talk.json.

Usage:
  build.py build [--slide N]    Build whole deck or single slide
  build.py validate             Validate talk.json + markers + asset refs
  build.py preview              Build + open in browser
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent.parent / "engine" / "lib"))
import talk_json as tj

ENGINE_DIR = Path(__file__).resolve().parent.parent.parent.parent.parent / "engine"
TEMPLATE_DIR = ENGINE_DIR / "template-deck"
LAYOUTS_DIR = Path(__file__).resolve().parent.parent.parent.parent.parent / "engine" / "lib" / "layouts"


def cmd_build(args):
    data = tj.load(args.talk)
    talk_dir = Path(args.talk)
    deck_dir = talk_dir / "deck"
    deck_dir.mkdir(exist_ok=True)

    if args.slide:
        # Single slide build (for iteration)
        slide = tj.get_slide(data, args.slide)
        html = _render_slide(slide, data)
        out = deck_dir / f"slide-{slide['id']}.html"
        out.write_text(html)
        print(f"Built slide {slide['id']} → {out}")
    else:
        # Full deck build
        header = _get_header(data)
        footer = _get_footer()
        slides_html = []
        for slide in data["slides"]:
            slides_html.append(_render_slide(slide, data))
        full = header + "\n".join(slides_html) + footer
        (deck_dir / "index.html").write_text(full)
        # Copy assets + generate CSS
        _copy_assets(talk_dir, deck_dir, data)
        _write_css(talk_dir, deck_dir, data)
        print(f"Built deck → {deck_dir / 'index.html'} ({len(data['slides'])} slides)")


def cmd_validate(args):
    data = tj.load(args.talk)  # validates schema
    # Check markers
    marker_errors = tj.check_all_markers(data)
    if marker_errors:
        for sid, errs in marker_errors.items():
            for e in errs:
                print(f"  Slide {sid}: {e}", file=sys.stderr)
        sys.exit(1)
    # Check asset refs exist
    talk_dir = Path(args.talk)
    missing = []
    for s in data["slides"]:
        for a in s.get("assets", []):
            if not (talk_dir / "assets" / a).exists():
                missing.append(f"  slide {s['id']}: {a}")
    if missing:
        print("Missing assets:", file=sys.stderr)
        print("\n".join(missing), file=sys.stderr)
        sys.exit(1)
    print(f"✓ Valid: {len(data['slides'])} slides, markers OK, assets OK")


def cmd_preview(args):
    cmd_build(args)
    port = 8470
    talk_name = Path(args.talk).name
    serve_script = ENGINE_DIR / "scripts" / "serve-talk.sh"
    subprocess.run(["bash", str(serve_script), talk_name, str(port)])
    subprocess.run(["chromium", f"--app=http://localhost:{port}"])
    print(f"Preview at http://localhost:{port}")


def _render_slide(slide, talk_data):
    """Render one slide to HTML using its layout renderer."""
    import importlib.util
    renderer_path = LAYOUTS_DIR / "render.py"
    spec = importlib.util.spec_from_file_location("layout_render", renderer_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    fn = getattr(mod, f"render_{slide['layout'].replace('-', '_')}", None)
    if fn:
        return fn(slide, talk_data)
    # Fallback: minimal section (layout has no renderer yet)
    title = slide.get("title", "")
    return f'    <section id="s{slide["id"]}">\n      <h2>{title}</h2>\n    </section>'


def _get_header(data):
    """Generate the HTML head + Reveal.js init."""
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>{data["title"]} Presentation</title>
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/reveal.js@5/dist/reveal.css">
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/hakimel/reveal.js@master/dist/theme/black.css">
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/atom-one-dark.min.css">
  <link rel="stylesheet" href="css/style.css">
</head>
<body>
<div class="reveal">
  <div class="slides">
'''


def _get_footer():
    return '''  </div>
</div>
<script src="https://cdn.jsdelivr.net/npm/reveal.js@5/dist/reveal.js"></script>
<script src="https://cdn.jsdelivr.net/npm/reveal.js@5/plugin/notes/notes.js?v=2"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/highlight.min.js"></script>
<script>
  Reveal.initialize({
    width: 1920, height: 1080, margin: 0,
    hash: true, transition: 'none',
    controls: false, progress: false, center: false,
    plugins: [ RevealNotes ]
  });
  window.addEventListener('load', function () {
    // Skip code-steps slides: their chunks carry marker spans + fragment
    // structure that highlight.js would destroy (same rule as the original deck).
    document.querySelectorAll('pre code').forEach(function (block) {
      if (block.closest('.code-slide')) return;
      hljs.highlightElement(block);
    });
  });
  // Live-run nav channel: poll /nav every 500ms; on a command, jump and ack.
  // Also reports the current slide to /pos so the server always knows where we are.
  (function () {
    function reportPos() {
      var i = Reveal.getIndices();
      fetch('/pos', { method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ slide: i.h + 1 })
      }).catch(function () {});
    }
    setInterval(function () {
      fetch('/nav')
        .then(function (r) { return r.json(); })
        .then(function (cmd) {
          if (cmd && cmd.slide != null) {
            Reveal.slide(cmd.slide - 1);
            fetch('/nav/ack', { method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ id: cmd.id })
            }).catch(function () {});
          }
        })
        .catch(function () {});
    }, 500);
    Reveal.on('slideschanged', reportPos);
    window.addEventListener('load', reportPos);
  })();
</script>
</body>
</html>
'''


def _copy_assets(talk_dir, deck_dir, data=None):
    """Copy assets into deck/images/ based on registry or folder contents."""
    images_dir = deck_dir / "images"
    images_dir.mkdir(exist_ok=True)
    import shutil
    
    # If we have a registry, copy only registered assets
    if data and "assets" in data:
        for asset_id, asset in data["assets"].items():
            src = talk_dir / asset["file"]
            if src.exists():
                dest = images_dir / Path(asset["file"]).name
                shutil.copy2(src, dest)
            else:
                print(f"  warning: asset '{asset_id}' not found at {src}")
        return
    
    # Fallback: copy everything from assets folder
    assets_dir = talk_dir / "assets"
    if not assets_dir.exists():
        return
    for f in assets_dir.rglob("*"):
        if f.is_file():
            dest = images_dir / f.name
            shutil.copy2(f, dest)


def _emit_style_overrides(data):
    """Emit per-slide CSS overrides from talk.json data (generic engine).

    Each slide may carry `style_overrides`: {selector_suffix: {prop: value}}.
    The selector is scoped to the slide: `#s{id} {suffix}`. This keeps build.py
    fully generic — per-talk tuning lives in data, not hardcoded here.
    """
    lines = []
    for s in data["slides"]:
        ov = s.get("style_overrides")
        if not ov:
            continue
        sid = f"#s{s['id']}"
        for suffix, props in ov.items():
            sel = f"{sid} {suffix}" if suffix else sid
            decls = "; ".join(f"{k}: {v}" for k, v in props.items())
            lines.append(f"{sel} {{ {decls} }}")
    if not lines:
        return ""
    return "\n/* ---------- per-slide overrides (from talk.json style_overrides) ---------- */\n" + "\n".join(lines) + "\n"


def _write_css(talk_dir, deck_dir, data=None):
    """Generate deck/css/style.css: template base + generated layout rules
    + per-slide overrides from talk.json."""
    css_tpl = (ENGINE_DIR / "template-deck" / "css" / "style.css.tpl").read_text()
    # keep everything up to the per-slide tweaks section
    cut = css_tpl.find("/* ---------- per-slide tweaks ----------")
    base = css_tpl[:cut] if cut > 0 else css_tpl
    generated = '''
/* ---------- generated layout rules (from talk.json renderers) ---------- */
/* Title placement: centered on every slide (design decision 2026-11-21) */
section > h2.tl-title { position: absolute; top: 76px; left: 0; right: 0; margin: 0 auto; max-width: 85%; z-index: 5; text-align: center; }
/* Rows/code-steps slides: title top-left, matching original (#s34 > h2 { top:76px; left:96px }) */
.rows-slide > h2.tl-title, .code-slide > h2.tl-title { left: 96px; right: auto; max-width: 80%; margin: 0; text-align: left; }
.center-title { position: absolute; top: 76px; left: 0; right: 0; text-align: center; margin: 0; z-index: 5; }
.big { font-size: 64px; text-align: center; margin: 0; }
.center-body { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; }

/* single-image body: centered image below the title */
section .slide-body { position: absolute; inset: 173px 96px 97px 96px; display: flex; align-items: center; justify-content: center; }
section .slide-body img.content { max-height: 100%; max-width: 100%; object-fit: contain; }

/* Bio retains its original flex layout. Column slides use shared grid rows. */
.cols { position: absolute; left: 154px; right: 154px; top: 0; bottom: 0; display: flex; align-items: center; gap: 80px; }
.cols .col { flex: 1; display: flex; flex-direction: column; align-items: flex-start; }
/* Each column spans the SAME three parent rows. Independent grids do not align. */
.reveal .column-grid { top: 173px; bottom: 97px; left: 50%; transform: translateX(-50%); display: grid; grid-template-rows: auto auto auto; align-content: center; align-items: stretch; column-gap: 80px; row-gap: 0; }
.reveal .column-grid > .col { display: grid; grid-row: 1 / span 3; grid-template-rows: subgrid; min-width: 0; align-items: stretch; text-align: var(--col-align, left); }
.reveal .column-grid:not([style*="--cols-width:auto"]) { width: var(--cols-width, 100%); max-width: 100%; }
.reveal .column-grid[style*="--cols-width:auto"] { width: fit-content; max-width: 100%; }
.reveal .column-grid .col-title { margin: 0; padding: 0; text-align: inherit; }
.reveal .column-grid .col-title:not(:empty) { padding-bottom: 12px; }
.reveal .column-grid .col-content { display: flex; flex-direction: column; align-items: var(--col-items, flex-start); justify-content: flex-start; min-width: 0; min-height: 0; text-align: inherit; }
.reveal .column-grid .col-subzone { margin: 0; text-align: inherit; }
.reveal .column-grid .col-subzone:not(:empty) { padding-top: 16px; }
.reveal .column-grid .kicker, .reveal .column-grid .col-sub, .reveal .column-grid .col-para { text-align: inherit; margin: 0; }
.reveal .column-grid .col-content > img { display: block; width: auto; height: auto; max-width: 100%; max-height: 540px; margin: 0; object-fit: contain; flex-shrink: 0; }
.cols .col ul { list-style: disc; margin: 0; padding-left: 1.2em; text-align: inherit; }
.reveal .column-grid .col-content[style*="center"] ul, .reveal .column-grid .col[style*="--col-align:center"] ul { padding-left: 0; list-style-position: inside; }
.cols .col li { font-size: 30px; line-height: 1.5; margin-bottom: 0.5em; }
.cols .col li::marker { color: var(--orange); }
.cols .col img { max-height: 100%; max-width: 100%; object-fit: contain; }
.cols .kicker { font-family: ui-monospace, monospace; font-size: 22px; font-weight: 600; text-transform: uppercase; letter-spacing: 2px; color: var(--orange); display: block; }
.cols .col-sub { font-size: 26px; color: var(--dim); margin: 0; text-align: center; }
.cols .col-para { font-size: 30px; line-height: 1.5; margin: 0; text-align: left; max-width: 90%; }
.cols .col-specs { list-style: none; margin: 0.8em 0 0; padding: 0; }
.cols .col-specs li { font-size: 26px; line-height: 1.5; margin-bottom: 0.35em; }
.cols .col-code { margin: 0; width: 100%; max-height: 100%; overflow: hidden; font-size: 20px; line-height: 1.45; white-space: pre-wrap; background: rgba(0,0,0,0.35); border: 1px solid rgba(168,154,162,0.2); border-radius: 8px; padding: 20px 24px; box-shadow: none; align-self: stretch; }
.cols .col-code code { background: none; font-size: inherit; font-family: ui-monospace, monospace; color: var(--title); }

/* bio: list left, media right */
.bio-cols { align-items: center; }
.bio-cols .list-col ul { text-align: left; }
.bio-cols .list-col ul { font-size: 32px; }
.bio-cols .media-col { align-items: center; }
.s2-media { display: flex; gap: 48px; align-items: center; }
.avatar { height: 40vh; border-radius: 50%; object-fit: cover; }
.qr-box { display: flex; flex-direction: column; align-items: center; gap: 12px; }
.qr-box img { height: 24vh; border-radius: 8px; }
.s2-name { font-size: 28px; font-weight: 600; color: var(--title); }

/* section breaks (title-rows): dead-center stacked */
.break-body { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; }
.break-body span { font-size: 67px; font-weight: 700; line-height: 1.35; text-align: center; display: block; }

/* full-screen */
section img.full { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
section .overlay { position: absolute; inset: 0; background: linear-gradient(180deg, transparent 55%, rgba(20, 12, 18, 0.82) 100%); }
.fs-title { position: absolute; left: 96px; bottom: 130px; margin: 0; max-width: 85%; z-index: 5; text-align: left; }

/* code-steps: single panel matching original s14 geometry */
.code-body { position: absolute; left: 96px; right: 96px; top: 145px; height: 815px; display: flex; align-items: center; justify-content: center; }
.code-body pre { margin: 0; width: 100%; height: 100%; overflow: hidden; box-sizing: border-box; padding: 20px 44px; background: #1a1218; border-radius: 8px; display: flex; align-items: center; box-shadow: none; border: none; }
.code-body pre code { background: none; font-family: ui-monospace, "Cascadia Mono", monospace; font-size: 26px; line-height: 1.25; color: var(--title); white-space: pre-wrap; margin: 0 auto; max-height: none; overflow-y: auto; overflow-x: hidden; display: flex; flex-direction: column; justify-content: center; }
.code-body .fragment { display: block; }
.code-body .cs-block + .cs-block { margin-top: 0.3em; }
.code-body b { color: var(--gold); font-weight: 600; }
/* Code panel: plain block flow (no flex collapse), like the original deck */
.code-body pre { display: block; }
.code-body pre code { display: block; height: 100%; max-height: none !important; }
/* Marker color spans must survive inside code/rows panels (beat hljs token colors) */
.code-body .dim, .rows-slide .dim { color: var(--dim) !important; }
.code-body .gold, .rows-slide .gold { color: var(--gold) !important; }
.code-body .orange, .rows-slide .orange { color: var(--orange) !important; }
.code-body .green, .rows-slide .green { color: var(--green) !important; }
.code-body .red, .rows-slide .red { color: var(--red) !important; }
.code-body code.hljs, .rows-slide code.hljs { background: none; font-size: inherit; }

/* row-groups: simple consistent padding model.
   <container pt> <row-group pb> <item pb>
   - container: padding-top/bottom for the frame
   - each row-group: padding-bottom = space between groups
   - each item (row-line): padding-bottom = space within group
   No flex gap, no :last-child hacks, no heights. */
.reveal .rows-body { position: absolute; left: 96px; right: 96px; top: 80px; bottom: 60px; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; }
.reveal .row-group { display: block; padding-bottom: 48px; }
.reveal .row-group:last-child { padding-bottom: 0; }
.reveal .row-line { margin: 0 auto; padding-bottom: 16px; max-width: 100%; width: max-content; font-size: 40px; line-height: normal; white-space: nowrap; text-align: center; }
.reveal .row-line code { font-family: ui-monospace, monospace; font-size: inherit; background: none; padding: 0; color: var(--title); }
.reveal .row-line .dim { font-family: ui-monospace, monospace; font-size: inherit; color: var(--dim); }
.reveal .row-title { font-weight: 700; }

/* cover: small logo centered, title below — matches original s1 exactly */
.cover-body { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 40px; }
.cover-logo { max-height: 260px !important; max-width: none !important; width: auto !important; height: auto !important; object-fit: contain; }
.cover-title { font-size: 44px; font-weight: 400; text-align: center; margin: 0; color: var(--title); }
.cover-subtext { font-size: 24px; color: var(--dim); text-align: center; margin: 0; }

/* custom */
.custom-body { position: absolute; inset: 173px 96px 97px 96px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 0.4em; }
.custom-line { font-size: 44px; font-weight: 700; margin: 0.3em 0; text-align: center; }
.qr-row { display: flex; gap: 64px; align-items: center; }
.qr-item { display: flex; flex-direction: column; align-items: center; gap: 16px; }
.qr-item img { height: 30vh; border-radius: 10px; }
.qr-item span { font-size: 28px; color: var(--title); }
.open-logo { max-width: 40vw; max-height: 30vh; object-fit: contain; margin-bottom: 48px; }
.open-headline { font-size: 56px; text-align: center; margin: 0; max-width: 85%; }

/* Reveal fragments: rely on Reveal.js to add .visible.
   For static/print fallback, force-show if JS never ran. */
'''
    (deck_dir / "css").mkdir(exist_ok=True)
    overrides = _emit_style_overrides(data) if data else ""
    (deck_dir / "css" / "style.css").write_text(base + generated + overrides)


def main():
    parser = argparse.ArgumentParser(description="Deck builder CLI")
    parser.add_argument("--talk", required=True)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("build")
    p.add_argument("--slide", type=int, default=None)

    sub.add_parser("validate")
    sub.add_parser("preview")

    args = parser.parse_args()
    {"build": cmd_build, "validate": cmd_validate, "preview": cmd_preview}[args.cmd](args)


if __name__ == "__main__":
    main()
