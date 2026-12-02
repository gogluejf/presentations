#!/usr/bin/env python3
"""Render 12 speaker banners (6 speakers × en/fr) for the Cakemail AI Summit.

Reads banner.json (event + speakers, each with en/fr name/role/title/description),
writes one HTML per speaker/language into out/, then screenshots each to PNG
with headless chromium at 1200×1200.

Usage:
    python3 render_banners.py            # all 12
    python3 render_banners.py --html-only
    python3 render_banners.py catherine-thibault jean-francois-rene   # subset by id
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "banners"
CHROMIUM = "chromium-browser"

TEMPLATE = """<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<title>{name} — {event_title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wdth,wght@12..96,75..100,300..800&family=IBM+Plex+Mono:wght@500&display=swap" rel="stylesheet">
<style>
  :root {{
    --plum-deep: #24002A;
    --plum: #69006E;
    --orange: #FF7B14;
    --lilac: #F5ECF6;
    --lilac-ink: #C9A9CE;
    --ink: #2A0030;
    --display: "Bricolage Grotesque", system-ui, sans-serif;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ background: #1a1a1a; display: flex; justify-content: center; align-items: center; min-height: 100vh; font-family: var(--display); -webkit-font-smoothing: antialiased; }}
  .card {{
    width: 1200px; height: 1200px;
    background: var(--plum-deep); color: var(--lilac);
    position: relative; overflow: hidden;
    display: grid; grid-template-rows: auto 1fr auto;
  }}
  .card::before {{
    content: ""; position: absolute; inset: 0;
    background:
      radial-gradient(ellipse 90% 70% at 75% 0%, rgba(105, 0, 110, .6), transparent 65%),
      radial-gradient(ellipse 70% 50% at 0% 100%, rgba(255, 123, 20, .14), transparent 60%);
    pointer-events: none;
  }}
  /* ---------- Hero ---------- */
  .hero {{ position: relative; padding: 48px 64px 0; }}
  .kicker {{
    position: absolute; top: 48px; right: 64px;
    font-family: "IBM Plex Mono", monospace; font-weight: 500;
    font-size: 20px; letter-spacing: .14em; text-transform: uppercase;
    color: var(--orange); line-height: 1.9;
    text-align: right; white-space: nowrap;
  }}
  h1 {{
    font-size: 84px; font-weight: 800; font-stretch: 75%;
    line-height: .9; letter-spacing: -.02em; color: var(--lilac);
    white-space: nowrap;
  }}
  h1 small {{
    display: block; margin-top: .4em;
    font-size: 34px; font-weight: 400; font-stretch: 100%; letter-spacing: 0;
    line-height: 1.2; color: var(--lilac-ink);
  }}
  .when {{
    margin-top: 40px;
    display: flex; flex-wrap: wrap; align-items: baseline; gap: 14px 38px;
    border-left: 3px solid var(--orange);
    padding-left: 26px;
  }}
  .when .date {{ font-size: 34px; font-weight: 700; line-height: 1.1; color: var(--orange); }}
  .when .time, .when .where {{ font-size: 25px; color: var(--lilac-ink); }}
  /* ---------- Speaker ---------- */
  .talk {{
    position: relative;
    margin: 40px 0 0;
    background: var(--lilac); color: var(--ink);
    padding: 56px 72px;
    display: grid; grid-template-columns: 210px 1fr; gap: 48px; align-items: center;
  }}
  .photo {{
    width: 210px; height: 210px; aspect-ratio: 1; object-fit: cover;
    border-radius: 50%; background: rgba(42, 0, 48, .08);
    box-shadow: 0 0 0 5px var(--orange);
  }}
  .talk .name {{ font-size: 38px; font-weight: 700; line-height: 1.05; letter-spacing: -.01em; }}
  .talk .role {{ margin-top: 8px; font-size: 21px; color: var(--plum); font-weight: 500; }}
  .talk .title {{
    margin-top: 18px; padding-left: 16px; border-left: 4px solid var(--orange);
    font-size: 36px; font-weight: 650; line-height: 1.15; letter-spacing: -.005em;
  }}
  .talk .desc {{ margin-top: 16px; font-size: 30px; line-height: 1.5; max-width: 46ch; color: rgba(42, 0, 48, .8); }}
  /* ---------- CTA ---------- */
  .cta {{
    position: relative;
    background: var(--orange); color: var(--plum-deep);
    padding: 28px 64px;
    display: flex; align-items: center; justify-content: space-between; gap: 40px;
  }}
  .cta .addr {{ font-family: "IBM Plex Mono", monospace; font-size: 34px; font-weight: 500; line-height: 1.4; }}
  .cta .btn {{
    background: var(--plum-deep); color: #fff; white-space: nowrap;
    padding: 24px 40px; font-size: 24px;
    border-radius: 14px; text-decoration: none;
    font-family: var(--display); font-weight: 700; letter-spacing: .01em;
  }}
</style>
</head>
<body>
<div class="card">
  <div class="hero">
    <p class="kicker">Cakemail<br>Yapla<br>Montréal</p>
    <h1>{event_title}<small>{tagline}</small></h1>
    <div class="when">
      <span class="date">{date}</span>
      <span class="time">{time}</span>
      <span class="where">{where}</span>
    </div>
  </div>
  <div class="talk">
    <img class="photo" src="file://{HERE}/{photo}" alt="{name}">
    <div>
      <p class="name">{name}</p>
      <p class="role">{role}</p>
      <p class="title">{title}</p>
      {desc_block}
    </div>
  </div>
  <div class="cta">
    <span class="addr">{url}</span>
    <a class="btn" href="https://{url}/">{cta}</a>
  </div>
</div>
</body>
</html>
"""


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build_html(event: dict, sp: dict, lang: str) -> str:
    d = sp[lang]
    e = event
    desc_block = f'<p class="desc">{esc(d["description"])}</p>' if d.get("description") else ""
    return TEMPLATE.format(
        HERE=str(HERE),
        lang=f"{lang}-CA" if lang == "fr" else "en",
        event_title=esc(e[f"title_{lang}"]),
        tagline=esc(e[f"tagline_{lang}"]),
        date=esc(e[f"date_{lang}"]),
        time=esc(e[f"time_{lang}"]),
        where=esc(e[f"where_{lang}"]),
        url=e["url"],
        cta=esc(e[f"cta_{lang}"]),
        photo=sp["photo"],
        name=esc(d["name"]),
        role=esc(d["role"]),
        title=esc(d["title"]),
        desc_block=desc_block,
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--html-only", action="store_true", help="skip PNG rendering")
    ap.add_argument("ids", nargs="*", help="speaker ids to render (default: all)")
    args = ap.parse_args()

    data = json.loads((HERE / "banner.json").read_text())
    event = data["event"]
    speakers = data["speakers"]
    if args.ids:
        speakers = [s for s in speakers if s["id"] in args.ids]
        missing = set(args.ids) - {s["id"] for s in speakers}
        if missing:
            print(f"unknown speaker id(s): {', '.join(sorted(missing))}", file=sys.stderr)
            return 1

    OUT.mkdir(exist_ok=True)
    jobs = []
    for sp in speakers:
        for lang in ("en", "fr"):
            html_path = OUT / f"{sp['id']}_{lang}.html"
            png_path = OUT / f"{sp['id']}_{lang}.png"
            html_path.write_text(build_html(event, sp, lang))
            jobs.append((html_path, png_path))
            print(f"wrote {html_path.relative_to(HERE)}")

    if args.html_only:
        return 0

    failed = 0
    for html_path, png_path in jobs:
        r = subprocess.run(
            [CHROMIUM, "--headless", "--no-sandbox", "--disable-gpu",
             "--hide-scrollbars", "--window-size=1200,1200",
             f"--screenshot={png_path}", f"file://{html_path}"],
            capture_output=True, text=True,
        )
        ok = png_path.exists() and png_path.stat().st_size > 0
        status = "ok " if ok else "FAIL"
        print(f"[{status}] {png_path.name}")
        if not ok:
            failed += 1
            print(r.stderr[-500:], file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
