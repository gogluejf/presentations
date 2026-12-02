#!/usr/bin/env python3
"""export-pdf.py — export a built Reveal.js deck to a PDF, one fully-rendered slide per page.

Deterministic: same deck/HTML + same chromium version → same PDF.
Usage:
  python3 export-pdf.py --talk talks/<name> [--out <path.pdf>] [--dpi 150] [--budget 8000]

Steps:
  1. Read talks/<name>/deck/index.html (must exist — run build.py first).
  2. Inline local CSS + images as data URIs (fully offline render).
  3. Strip `fragment` classes so every element renders in full (no reveal animation).
  4. Strip the notes plugin + remote-state sync script.
  5. Screenshot each slide (#s1..#sN) with headless Chromium at 1920x1080.
  6. Stitch PNGs into a landscape PDF via ImageMagick `convert`.

Dependencies: chromium (or chromium-browser) binary, python3, ImageMagick convert.
"""
import argparse, base64, os, re, subprocess, sys, time, tempfile

CHROME_CANDIDATES = [
    os.path.expanduser("~/.cache/ms-playwright/chromium-1217/chrome-linux64/chrome"),
    "/usr/bin/chromium-browser",
    "/snap/bin/chromium",
    "chromium",
    "google-chrome",
]

def find_chrome():
    for c in CHROME_CANDIDATES:
        p = subprocess.run(["which", c], capture_output=True, text=True)
        if p.returncode == 0 and p.stdout.strip():
            return p.stdout.strip()
        if os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    return None

def find_convert():
    p = subprocess.run(["which", "convert"], capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else None

def prepare_html(deck_dir, out_path):
    """Read deck/index.html, inline local assets, strip fragments + server code."""
    with open(os.path.join(deck_dir, "index.html"), "r", encoding="utf-8") as f:
        html = f.read()

    # Inline local CSS
    css_path = os.path.join(deck_dir, "css", "style.css")
    if os.path.isfile(css_path):
        with open(css_path, "r", encoding="utf-8") as f:
            css = f.read()
        html = html.replace('<link rel="stylesheet" href="css/style.css">', f"<style>{css}</style>")

    # Inline local images as data URIs
    def inline_img(m):
        src = m.group(1)
        p = os.path.join(deck_dir, src)
        if os.path.isfile(p):
            with open(p, "rb") as f:
                data = base64.b64encode(f.read()).decode()
            return f'src="data:image/png;base64,{data}"'
        return m.group(0)
    html = re.sub(r'src="(images/[^"]+)"', inline_img, html)

    # Strip notes plugin + remote-state sync script (needs a server)
    html = re.sub(
        r'<script src="https://cdn\.jsdelivr\.net/npm/reveal\.js@5/plugin/notes/notes\.js[^"]*"></script>',
        "", html)
    html = html.replace("plugins: [ RevealNotes ]", "plugins: []")
    html = re.sub(r"\(function \(\) \{\s*var seq = null.*?\) \(\);\s*\n", "", html, flags=re.S)

    # Strip the 'fragment' class from every element so everything renders in full.
    # Reveal.js hides .fragment by default; without the class it's always visible.
    html = re.sub(r'\bclass="([^"]*?)\bfragment\b([^"]*)"', lambda m: f'class="{m.group(1)}{m.group(2)}"', html)
    html = re.sub(r'\bclass="fragment"', 'class=""', html)

    # Safety net: force any leftover fragment to be visible
    html += """
    <style>
      .reveal .fragment { opacity: 1 !important; transform: none !important; }
      .auto-fade { opacity: 1 !important; transform: none !important; }
    </style>
    """

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    return html

def count_slides(html):
    return len(re.findall(r"<section[^>]*\bid=\"s\d+\"", html))

def capture_slides(html_path, chrome, n, out_dir):
    """Screenshot each slide via headless Chromium. Returns list of PNG paths."""
    slides = []
    for i in range(1, n + 1):
        shot = os.path.join(out_dir, f"slide_{i:03d}.png")
        r = subprocess.run(
            [chrome, "--headless=new", "--no-sandbox", "--disable-dev-shm-usage",
             "--window-size=1920,1080",
             "--virtual-time-budget=8000",
             f"--screenshot={shot}",
             f"file://{html_path}#s{i}"],
            capture_output=True, text=True, timeout=120)
        if r.returncode != 0 or not os.path.isfile(shot) or os.path.getsize(shot) == 0:
            print(f"ERROR: failed to capture slide {i}: {r.stderr.strip()[-300:]}", file=sys.stderr)
            sys.exit(1)
        slides.append(shot)
        print(f"  slide {i}/{n} ✓ ({os.path.getsize(shot)/1024:.0f} KB)")
    return slides

def main():
    ap = argparse.ArgumentParser(description="Export a Reveal.js deck to PDF (one slide per page, full render).")
    ap.add_argument("--talk", required=True, help="Talk path, e.g. talks/terra-agentica")
    ap.add_argument("--out", default=None, help="Output PDF path (default: <talk>/deck/<name>.pdf)")
    ap.add_argument("--dpi", type=int, default=150, help="PDF DPI (default 150)")
    args = ap.parse_args()

    # Resolve repo root: <root>/.squid-os/skills/deck-builder/scripts/export-pdf.py
    # -> repo root is four levels up from the scripts dir.
    skill_folder = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(skill_folder))))
    talk_dir = os.path.abspath(os.path.join(repo_root, args.talk))
    deck_dir = os.path.join(talk_dir, "deck")
    if not os.path.isfile(os.path.join(deck_dir, "index.html")):
        print(f"ERROR: {deck_dir}/index.html not found. Run build.py first.", file=sys.stderr)
        sys.exit(1)

    chrome = find_chrome()
    convert = find_convert()
    if not chrome:
        print("ERROR: no chromium binary found.", file=sys.stderr)
        sys.exit(1)
    if not convert:
        print("ERROR: ImageMagick 'convert' not found.", file=sys.stderr)
        sys.exit(1)

    out = args.out or os.path.join(deck_dir, os.path.basename(args.talk) + ".pdf")
    print(f"Talk: {args.talk}")
    print(f"Output: {out}")

    # 1. Prepare offline HTML
    with tempfile.TemporaryDirectory() as tmp:
        html_path = os.path.join(tmp, "deck_export.html")
        html = prepare_html(deck_dir, html_path)
        n = count_slides(html)
        print(f"Slides: {n}")

        # 2. Capture each slide
        shot_dir = os.path.join(tmp, "slides")
        os.makedirs(shot_dir)
        slides = capture_slides(html_path, chrome, n, shot_dir)

        # 3. Stitch PDF
        cmd = ["convert", "-density", str(args.dpi), "-background", "black"] + slides + [out]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            print(f"ERROR: convert failed: {r.stderr.strip()[-500:]}", file=sys.stderr)
            sys.exit(1)

    size_mb = os.path.getsize(out) / 1024 / 1024
    print(f"\n✅ {out} ({n} pages, {size_mb:.1f} MB)")

if __name__ == "__main__":
    main()
