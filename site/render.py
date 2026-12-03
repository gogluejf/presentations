#!/usr/bin/env python3
"""Squid-OS on the Road — static site renderer.

Reads profile/ + talks/*/talk.json and writes a disposable static site to out/.
Never hand-edit out/ — change the source data, re-run this script.

Usage:
    python3 site/render.py            # full render
    python3 site/render.py --check    # report what would render, write nothing
"""
import argparse
import base64
import datetime as dt
import html
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "out"
TODAY = dt.date.today().isoformat()


def esc(s):
    return html.escape(s or "", quote=True)


def data_uri(rel_path: str) -> str:
    """Inline a repo asset as a base64 data URI — the site is fully self-contained, no server, works from file:// anywhere."""
    p = ROOT / rel_path
    if not p.exists():
        print(f"warning: asset missing: {rel_path}", file=sys.stderr)
        return ""
    b64 = base64.b64encode(p.read_bytes()).decode()
    mime = "image/png" if p.suffix == ".png" else "image/jpeg"
    return f"data:{mime};base64,{b64}"


# ── data ────────────────────────────────────────────────────────────────────

def load_profile():
    p = ROOT / "profile" / "profile.json"
    return json.loads(p.read_text()) if p.exists() else {}


def load_projects():
    p = ROOT / "profile" / "projects.json"
    return json.loads(p.read_text()).get("projects", []) if p.exists() else []


def load_events():
    events = []
    for tj_path in sorted((ROOT / "talks").glob("*/talk.json")):
        talk_dir = tj_path.parent
        data = json.loads(tj_path.read_text())
        m = (data.get("meta") or {}).get("marketing") or {}
        msg = m.get("message", "").strip()
        ev = m.get("event") or {}
        date = ev.get("date", "")
        if not msg and not date:
            continue  # no marketing block → not an event page yet
        deck = talk_dir / "deck" / "index.html"
        pdf = talk_dir / "deck" / f"{talk_dir.name}.pdf"
        events.append({
            "id": talk_dir.name,
            "title": data.get("title", talk_dir.name),
            "message": msg,
            "name": ev.get("name", ""),
            "date": date,
            "place": ev.get("place", ""),
            "host": ev.get("host", ""),
            "url": ev.get("url", ""),
            "upcoming": bool(date) and date >= TODAY,
            "has_deck": deck.exists(),
            "has_pdf": pdf.exists(),
            "pdf_name": f"{talk_dir.name}.pdf" if pdf.exists() else "",
            "pdf_path": str(pdf) if pdf.exists() else "",
        })
    events.sort(key=lambda e: e["date"] or "9999", reverse=True)
    return events


# ── TEMP: TechNoël community promo pages ────────────────────────────────────
# Isolated on purpose — delete this whole block when the promo is live/done.
# Banner prefix per community slug (files live in events/technoel/).
TECHNOEL_BANNER_PREFIX = {
    "ai-collective": "AI_Collective_banner",
    "ai-ml-montreal": "AI_ML_Montreal_banner",
    "ai-practitioners": "AI_Practitioners_banner",
    "gen-ai-montreal": "Gen_AI_Montreal_banner",
    "ai-tinkerers": "AI_Tinkerers_banner",
    "girls-geek": "Girl_Geek_banner",
    "ai-salon": "AI_Salon_banner",
    "terra-agentika": "Terra_Agentica_banner",
}
TECHNOEL_DIR = ROOT / "events" / "technoel"


def load_technoel():
    p = TECHNOEL_DIR / "communities.json"
    if not p.exists():
        return None
    return json.loads(p.read_text())
# ── END TEMP ────────────────────────────────────────────────────────────────


# ── css ─────────────────────────────────────────────────────────────────────

CSS = """
/* event cards: one per row, horizontal, big date on the right */
.event { display: grid; grid-template-columns: 1fr auto; gap: 8px 28px; align-items: center; }
.event > * { grid-column: 1; }
.event .date { grid-column: 2; grid-row: 1 / span 4; font-size: 1.5rem; letter-spacing: 1px; }
@media (max-width: 760px) {
  .event { grid-template-columns: 1fr; }
  .event .date { grid-column: 1; grid-row: auto; order: -1; }
}

/* ── Squid-OS design system (locked from squid-os/website + deck design-system.md) ── */
:root {
  --bg: #352830;
  --bg-deep: #241a20;
  --bg-deeper: #1a1018;
  --surface: #2a1f28;
  --card: #3e2f38;
  --gold: #f0c040;
  --gold-dim: #b8922a;
  --orange: #f08912;
  --orange-soft: #f5a623;
  --text: #f4e8e0;
  --text-dim: #a89aa2;
  --line: rgba(240, 192, 64, 0.14);
  --line-soft: rgba(240, 192, 64, 0.08);
  --radius: 12px;
  --shadow: 0 8px 32px rgba(0, 0, 0, 0.45);
  --font: 'Segoe UI', system-ui, -apple-system, sans-serif;
  --mono: ui-monospace, 'Cascadia Code', 'JetBrains Mono', Menlo, Consolas, monospace;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
html { scroll-behavior: smooth; }
/* keep anchored sections clear of the sticky header when scrolling to them */
section[id], .promo-section { scroll-margin-top: 90px; }
body {
  background: var(--bg); color: var(--text);
  font-family: var(--font); font-size: 17px; line-height: 1.65;
  -webkit-font-smoothing: antialiased; overflow-x: hidden;
}
a { color: var(--gold); text-decoration: none; }
a:hover { color: var(--orange-soft); }
.wrap { width: min(1000px, calc(100vw - 48px)); margin: 0 auto; }

/* header */
.site-header {
  position: sticky; top: 0; z-index: 50;
  background: rgba(42, 31, 40, 0.82);
  backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--line-soft);
}
.site-header .wrap { display: flex; align-items: center; justify-content: space-between; gap: 20px; padding: 14px 0; }
.brand img { height: 34px; width: auto; }
.site-nav { display: flex; align-items: center; gap: 22px; flex-wrap: wrap; }
.site-nav a { color: var(--text-dim); font-size: 0.9rem; font-weight: 600; transition: color 0.2s; }
.site-nav a:hover { color: var(--gold); text-decoration: none; }

/* hero */
.hero { padding: 84px 0 64px; display: grid; grid-template-columns: 150px 1fr; gap: 44px; align-items: center; }
.avatar { width: 150px; height: 150px; border-radius: 50%; object-fit: cover; box-shadow: 0 0 0 3px var(--orange), var(--shadow); }
.kicker {
  font-family: var(--mono); font-size: 0.78rem; font-weight: 600;
  letter-spacing: 2.5px; text-transform: uppercase;
  color: var(--orange-soft); margin-bottom: 12px;
}
h1 { font-size: clamp(2.1rem, 4.6vw, 3rem); font-weight: 700; line-height: 1.15; letter-spacing: -0.5px; color: var(--text); }
.headline { margin-top: 12px; font-size: 1.08rem; color: var(--text-dim); max-width: 48ch; }
.roles { margin-top: 18px; display: flex; flex-wrap: wrap; gap: 10px; }
.roles span {
  font-family: var(--mono); font-size: 0.8rem;
  padding: 7px 16px; border-radius: 999px;
  border: 1px solid var(--line); background: var(--surface); color: var(--text);
}

/* sections */
.section { padding: 72px 0; }
.section.alt { background: var(--bg-deep); }
.section h2 { font-size: clamp(1.7rem, 3.4vw, 2.4rem); color: var(--gold); margin-bottom: 18px; letter-spacing: -0.5px; }
.lead { font-size: 1.08rem; color: var(--text-dim); max-width: 560px; margin-bottom: 18px; }
.prose { max-width: 640px; }
.prose p { color: var(--text-dim); font-size: 1.02rem; margin-bottom: 16px; }
.prose p strong { color: var(--text); }

/* projects */
.cards { display: grid; grid-template-columns: repeat(3, 1fr); gap: 26px; margin-top: 48px; }
.card {
  background: var(--surface); border: 1px solid var(--line-soft);
  border-radius: 16px; overflow: hidden; display: flex; flex-direction: column;
  transition: transform 0.25s, border-color 0.25s; color: inherit; text-decoration: none;
}
.card:hover { transform: translateY(-4px); border-color: var(--line); text-decoration: none; color: inherit; }
.card img { width: 100%; aspect-ratio: 16/10; object-fit: cover; display: block; margin-top: 20px; }
.card .body { padding: 22px 24px 26px; display: flex; flex-direction: column; gap: 10px; flex: 1; }
.card h3 { color: var(--gold); font-size: 1.15rem; }
.card .tag { font-size: 0.88rem; color: var(--orange-soft); font-weight: 600; }
.card p { font-size: 0.92rem; color: var(--text-dim); flex: 1; }
.card a.repo { font-family: var(--mono); font-size: 0.8rem; }

/* events */
.events-label {
  font-family: var(--mono); font-size: 0.78rem; font-weight: 600;
  letter-spacing: 2px; text-transform: uppercase;
  margin: 34px 0 16px;
}
.events-label.up { color: var(--orange-soft); }
.events-label.past { color: var(--text-dim); }
.events { display: grid; grid-template-columns: 1fr; gap: 16px; }
.events-last { padding-bottom: 72px; }
.event {
  display: block; background: var(--surface);
  border: 1px solid var(--line-soft); border-radius: 16px;
  padding: 22px 24px; transition: transform 0.25s, border-color 0.25s;
}
.event:hover { transform: translateY(-4px); border-color: var(--line); text-decoration: none; }
.event .top { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; }
.event h3 { font-size: 1.05rem; color: var(--text); }
.event .date {
  font-family: var(--mono); font-size: 1rem; font-weight: 700;
  color: var(--gold); white-space: nowrap; letter-spacing: 0.5px;
}
.site-nav a.li img { height: 22px; width: 22px; border-radius: 6px; display: block; transition: transform 0.2s; }
.site-nav a.li:hover img { transform: scale(1.1); }
.site-footer .li-sm { height: 16px; width: 16px; vertical-align: -3px; border-radius: 4px; opacity: 0.85; }
.site-footer a:hover .li-sm { opacity: 1; }
.event .ev-name {
  font-family: var(--mono); font-size: 0.72rem; font-weight: 600;
  letter-spacing: 2px; text-transform: uppercase;
  color: var(--orange-soft); margin-bottom: 8px;
}
.event .where { margin-top: 6px; font-size: 0.88rem; color: var(--text-dim); }
.status-badge {
  display: inline-flex; align-items: center; gap: 6px; margin-top: 12px;
  font-family: var(--mono); font-size: 0.7rem; font-weight: 600; letter-spacing: 1px; text-transform: uppercase;
  padding: 4px 11px; border-radius: 999px; line-height: 1;
}
.status-badge svg { flex-shrink: 0; }
.status-badge.confirmed { color: #5fd38a; background: rgba(95,211,138,0.12); border: 1px solid rgba(95,211,138,0.35); }
.status-badge.waiting { color: var(--gold); background: rgba(212,168,67,0.14); border: 1px solid rgba(212,168,67,0.4); }
.event .msg { margin-top: 12px; font-size: 0.9rem; color: var(--text-dim); display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.badge {
  display: inline-block; margin-top: 14px;
  font-family: var(--mono); font-size: 0.68rem; letter-spacing: 1.5px; text-transform: uppercase;
  padding: 4px 12px; border-radius: 999px;
}
.badge.up { background: linear-gradient(135deg, var(--gold), var(--orange)); color: var(--bg-deeper); font-weight: 700; }
.badge.past { border: 1px solid var(--line); color: var(--text-dim); }
.empty { color: var(--text-dim); font-size: 0.95rem; }

/* buttons */
.btn {
  display: inline-block; padding: 12px 28px; border-radius: var(--radius);
  font-size: 0.92rem; font-weight: 700; letter-spacing: 0.4px; cursor: pointer;
  border: 2px solid transparent;
  transition: transform 0.15s, box-shadow 0.15s, background 0.15s, border-color 0.15s;
}
.btn-primary {
  background: linear-gradient(135deg, var(--gold) 0%, var(--orange) 100%);
  color: var(--bg-deeper); box-shadow: 0 4px 18px rgba(240, 137, 18, 0.25);
}
.btn-primary:hover { transform: translateY(-2px); box-shadow: 0 8px 26px rgba(240, 137, 18, 0.4); color: var(--bg-deeper); text-decoration: none; }
.btn-ghost { border-color: var(--gold-dim); color: var(--text); background: transparent; }
.btn-ghost:hover { border-color: var(--gold); background: rgba(240, 192, 64, 0.08); color: var(--text); text-decoration: none; }

/* event page */
.ev-head { padding: 72px 0 40px; }
.ev-head h1 { max-width: 24ch; }
.ev-meta { margin-top: 24px; display: flex; flex-wrap: wrap; gap: 10px; }
.ev-meta .chip {
  display: inline-flex; align-items: center; gap: 8px;
  font-size: 0.9rem; color: var(--text);
  background: var(--surface); border: 1px solid var(--line-soft);
  padding: 8px 16px; border-radius: 999px;
}
.ev-meta .chip .icon { font-size: 1rem; opacity: 0.8; }
.ev-desc { padding: 36px 0 72px; }
.ev-desc .prose p { font-size: 1.12rem; line-height: 1.7; }
.cta-row { margin-top: 32px; display: flex; gap: 14px; flex-wrap: wrap; }
.back { display: inline-block; margin-bottom: 30px; font-size: 0.88rem; color: var(--text-dim); }
.back:hover { color: var(--gold); text-decoration: none; }

/* footer */
.site-footer { background: var(--bg-deeper); border-top: 1px solid var(--line-soft); padding: 44px 0 30px; }
.site-footer .wrap { display: flex; justify-content: space-between; align-items: center; gap: 16px; flex-wrap: wrap; }
.site-footer img { height: 26px; opacity: 0.8; }
.site-footer span { color: var(--text-dim); font-size: 0.85rem; }

/* ── TEMP: TechNoël community promo ─────────────────────────────────────── */
.temp-flag {
  position: fixed; top: 0; left: 0; right: 0; z-index: 99;
  background: var(--orange); color: var(--bg-deeper);
  font-family: var(--mono); font-size: 0.72rem; letter-spacing: 1.5px; text-transform: uppercase;
  text-align: center; padding: 6px 12px; font-weight: 700;
}
.comm-head { padding: 96px 0 40px; }
.comm-head h1 { max-width: 20ch; }
.comm-intro { margin-top: 20px; font-size: 1.12rem; line-height: 1.7; color: var(--text-dim); }
.comm-intro strong { color: var(--text); }
.comm-intro .intro-sign { font-family: var(--mono); font-size: 0.85rem; color: var(--orange-soft); margin-top: 14px; }
.promo-section { margin-top: 56px; padding-top: 40px; border-top: 1px solid var(--line-soft); }
.promo-section:last-of-type { padding-bottom: 72px; }
.promo-section h2 { font-size: 1.5rem; color: var(--gold); margin-bottom: 18px; letter-spacing: -0.3px; }
.promo-lead { font-size: 1.05rem; line-height: 1.7; color: var(--text-dim); max-width: 60ch; margin-bottom: 24px; }
.promo-lead strong { color: var(--text); }
.promo-list { list-style: none; margin: 0 0 24px; padding: 0; display: grid; gap: 14px; max-width: 640px; }
.promo-list li { position: relative; padding-left: 30px; font-size: 1.02rem; line-height: 1.65; color: var(--text-dim); }
.promo-list li::before { content: "→"; position: absolute; left: 0; top: 0; color: var(--orange-soft); font-weight: 700; }
.promo-list li strong { color: var(--text); }
.starter-kit {
  margin-top: 28px; background: var(--surface); border: 1px solid var(--line-soft);
  border-radius: 14px; padding: 20px 24px; max-width: 560px;
}
.starter-kit .sk-label {
  display: block; font-family: var(--mono); font-size: 0.7rem; letter-spacing: 2px;
  text-transform: uppercase; color: var(--orange-soft); margin-bottom: 12px;
}
.starter-kit ol { list-style: none; counter-reset: sk; display: grid; gap: 10px; margin: 0; padding: 0; }
.starter-kit ol li { counter-increment: sk; font-size: 1rem; }
.starter-kit ol li a { color: var(--text); text-decoration: none; display: flex; align-items: baseline; gap: 10px; }
.starter-kit ol li a::before {
  content: counter(sk, decimal-leading-zero); font-family: var(--mono); font-size: 0.78rem;
  color: var(--gold-dim); font-weight: 700;
}
.starter-kit ol li a:hover { color: var(--gold); }
.venue-card {
  background: var(--surface); border: 1px solid var(--line-soft); border-radius: 14px;
  padding: 8px 24px; max-width: 560px; margin-bottom: 24px;
}
.venue-row { display: flex; justify-content: space-between; gap: 16px; padding: 14px 0; border-bottom: 1px solid var(--line-soft); }
.venue-row:last-child { border-bottom: none; }
.venue-row .v-k { font-family: var(--mono); font-size: 0.72rem; letter-spacing: 1.5px; text-transform: uppercase; color: var(--text-dim); padding-top: 3px; }
.venue-row span:last-child { font-size: 1rem; color: var(--text); text-align: right; }
.caption-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; max-width: none; }
@media (max-width: 760px) { .caption-grid { grid-template-columns: 1fr; } }
.caption {
  background: var(--surface); border-left: 3px solid var(--orange);
  border-radius: 0 12px 12px 0; padding: 24px 28px; max-width: none;
}
.caption .cap-lang {
  display: block; font-family: var(--mono); font-size: 0.7rem; letter-spacing: 2px;
  text-transform: uppercase; color: var(--orange-soft); margin-bottom: 12px;
}
.caption a, .promo-list a.inline-link { color: var(--gold); text-decoration: underline; }
.caption a:hover, .promo-list a.inline-link:hover { color: var(--orange-soft); }
.caption-note {
  margin-top: 16px; padding: 12px 14px; background: rgba(255, 183, 3, 0.08);
  border-left: 3px solid var(--gold); border-radius: 0 8px 8px 0;
  font-size: 0.95rem; line-height: 1.6; color: var(--text);
}
.caption p { font-size: 1.08rem; line-height: 1.7; color: var(--text); margin-bottom: 14px; }
.caption p:last-child { margin-bottom: 0; }
.caption .caption-sign { font-family: var(--mono); font-size: 0.85rem; color: var(--orange-soft); margin-top: 18px; }
.banners { margin-top: 40px; display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
.banners.single { grid-template-columns: 1fr; }
.banners-label {
  margin-top: 36px; font-family: var(--mono); font-size: 0.75rem; font-weight: 600;
  letter-spacing: 2px; text-transform: uppercase; color: var(--orange-soft);
}
.banner { display: block; text-decoration: none; cursor: zoom-in; }
.banner img { width: 100%; max-width: 560px; aspect-ratio: 1/1; object-fit: cover; display: block; margin: 0 auto; border-radius: 12px; border: 1px solid var(--line-soft); transition: transform 0.2s, border-color 0.2s; }
/* Meetup-format banners: full width, natural ratio (no crop) */
.banner.wide img { max-width: none; aspect-ratio: 1672/941; object-fit: contain; }

/* lightbox */
.lightbox {
  position: fixed; inset: 0; z-index: 200; display: none;
  background: rgba(10, 6, 10, 0.92); backdrop-filter: blur(6px);
  align-items: center; justify-content: center; padding: 32px; cursor: zoom-out;
}
.lightbox.open { display: flex; }
.lightbox img {
  max-width: 100%; max-height: 100%; border-radius: 12px;
  box-shadow: 0 24px 80px rgba(0,0,0,0.6); cursor: default;
}
.lightbox .lb-close {
  position: absolute; top: 18px; right: 22px; width: 44px; height: 44px;
  border-radius: 50%; border: 1px solid var(--line); background: var(--surface);
  color: var(--text); font-size: 1.4rem; line-height: 1; cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  transition: border-color 0.2s, color 0.2s;
}
.lightbox .lb-close:hover { border-color: var(--gold); color: var(--gold); }
.lightbox .lb-bar {
  position: absolute; bottom: 22px; left: 50%; transform: translateX(-50%);
  display: flex; gap: 12px; align-items: center;
}
.lightbox .lb-bar a {
  font-family: var(--mono); font-size: 0.78rem; letter-spacing: 1.5px; text-transform: uppercase;
  color: var(--text); background: var(--surface); border: 1px solid var(--line);
  padding: 10px 18px; border-radius: 999px; text-decoration: none;
}
.lightbox .lb-bar a:hover { border-color: var(--gold); color: var(--gold); }
.banner:hover img { transform: scale(1.015); border-color: var(--line); }
.banner .cap {
  margin-top: 10px; font-family: var(--mono); font-size: 0.72rem;
  letter-spacing: 1.5px; text-transform: uppercase; color: var(--text-dim);
}
@media (max-width: 760px) { .banners { grid-template-columns: 1fr; } }
.other-communities { list-style: none; padding: 0; margin: 8px 0 0; display: flex; flex-wrap: wrap; gap: 10px; }
.other-communities li { font-size: 0.9rem; }
.other-communities a { color: var(--text); text-decoration: none; border-bottom: 1px dashed var(--line); transition: color 0.2s, border-color 0.2s; }
.other-communities a:hover { color: var(--gold); border-color: var(--gold); }
.other-communities .other-contact { color: var(--text-dim); font-size: 0.82rem; }
.other-heading { margin-top: 40px; }
/* ── END TEMP ───────────────────────────────────────────────────────────── */

@media (max-width: 760px) {
  .hero { grid-template-columns: 1fr; gap: 28px; }
  .cards, .events { grid-template-columns: 1fr; }
}
"""

HEAD = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wdth,wght@12..96,75..100,300..800&family=IBM+Plex+Mono:wght@500&display=swap" rel="stylesheet">
<style>{css}</style>
</head>
<body>
"""


def page(title, body):
    lightbox = """
<div class="lightbox" id="lightbox">
  <button class="lb-close" aria-label="Close">&times;</button>
  <img src="" alt="">
  <div class="lb-bar"><a href="#" download>Download ↓</a></div>
</div>
<script>
(function () {
  var lb = document.getElementById('lightbox');
  var img = lb.querySelector('img');
  var dl = lb.querySelector('.lb-bar a');
  function open(src) {
    img.src = src; dl.href = src;
    lb.classList.add('open');
    document.body.style.overflow = 'hidden';
  }
  function close() {
    lb.classList.remove('open');
    document.body.style.overflow = '';
    img.src = '';
  }
  document.querySelectorAll('a.banner').forEach(function (a) {
    a.addEventListener('click', function (e) {
      e.preventDefault();
      open(a.href);
    });
  });
  lb.addEventListener('click', function (e) { if (e.target === lb) close(); });
  lb.querySelector('.lb-close').addEventListener('click', close);
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') close(); });
})();
</script>
"""
    return HEAD.format(title=esc(title), css=CSS) + body + lightbox + "\n</body>\n</html>\n"


# ── home ────────────────────────────────────────────────────────────────────

def fmt_date(iso):
    if not iso:
        return ""
    try:
        return dt.date.fromisoformat(iso).strftime("%b %d, %Y")
    except ValueError:
        return iso


def event_card(e):
    badge = '<span class="badge up">Upcoming</span>' if e["upcoming"] else ""
    where = " · ".join(x for x in [e["place"], e["host"]] if x)
    ev_name = f'<div class="ev-name">{esc(e["name"])}</div>' if e["name"] else ""
    return f"""<a class="event" href="events/{e["id"]}.html">
  {ev_name}
  <div class="top"><h3>{esc(e["title"])}</h3><span class="date">{esc(fmt_date(e["date"]))}</span></div>
  <div class="where">{esc(where)}</div>
  <div class="msg">{esc(e["message"])}</div>
  {badge}
</a>"""


def render_home(profile, projects, events):
    upcoming = [e for e in events if e["upcoming"]]
    past = [e for e in events if not e["upcoming"]]
    roles = "".join(f"<span>{esc(r)}</span>" for r in profile.get("role_lines", []))
    proj_cards = ""
    for p in projects:
        repo_url = p.get("repo", "")
        repo_label = f'<span class="repo">{esc(repo_url.replace("https://github.com/", "github.com/"))}</span>' if repo_url else ""
        proj_img = data_uri(p["image"])
        card_inner = f"""  <img src="{proj_img}" alt="{esc(p["name"])}">
  <div class="body">
    <h3>{esc(p["name"])}</h3>
    <div class="tag">{esc(p.get("tagline",""))}</div>
    <p>{esc(p.get("description",""))}</p>
    {repo_label}
  </div>
"""
        if repo_url:
            proj_cards += f'<a class="card" href="{esc(repo_url)}" target="_blank" rel="noopener">\n{card_inner}</a>\n'
        else:
            proj_cards += f'<div class="card">\n{card_inner}</div>\n'
    bio_paras = "".join(f"<p>{esc(para.strip())}</p>" for para in profile.get("bio_long", "").split("\n\n") if para.strip())
    logo_data = data_uri("profile/assets/squid-logo.png")
    avatar_data = data_uri("profile/assets/jf-avatar-crop.png")
    mark_data = data_uri("profile/assets/squid-mark.png")
    li_data = data_uri("profile/assets/linkedin.png")
    body = f"""
<header class="site-header">
  <div class="wrap">
    <a class="brand" href="index.html"><img src="{logo_data}" alt="Squid-OS"></a>
    <nav class="site-nav"><a href="#building">Building</a><a href="#road">On the road</a><a class="li" href="{esc(profile.get("linkedin","#"))}" target="_blank" rel="noopener" aria-label="LinkedIn"><img src="{li_data}" alt="LinkedIn"></a></nav>
  </div>
</header>

<div class="wrap">
  <div class="hero">
    <img class="avatar" src="{avatar_data}" alt="{esc(profile.get("name",""))}">
    <div>
      <div class="kicker">Squid-OS on the Road</div>
      <h1>{esc(profile.get("name",""))}</h1>
      <div class="headline">{esc(profile.get("headline",""))}</div>
      <div class="roles">{roles}</div>
    </div>
  </div>
</div>

<section class="section alt" id="story">
  <div class="wrap">
    <h2>The turn</h2>
    <div class="prose">{bio_paras}</div>
  </div>
</section>

<section class="section" id="building">
  <div class="wrap">
    <h2>Current projects</h2>
    <div class="cards">{proj_cards}</div>
  </div>
</section>

<section class="section alt" id="road">
  <div class="wrap">
    <h2>On the road</h2>
    <div class="events-label up">Upcoming</div>
    <div class="events">{''.join(event_card(e) for e in upcoming) if upcoming else '<div class="empty">Nothing scheduled yet.</div>'}</div>
    <div class="events-label past">Past</div>
    <div class="events">{''.join(event_card(e) for e in past) if past else '<div class="empty">No past events yet.</div>'}</div>
  </div>
</section>

<footer class="site-footer">
  <div class="wrap">
    <span>{esc(profile.get("name",""))} · {esc(profile.get("location",""))} · <a href="{esc(profile.get("linkedin","#"))}" target="_blank" rel="noopener"><img class="li-sm" src="{li_data}" alt="LinkedIn"></a></span>
    <img src="{mark_data}" alt="">
  </div>
</footer>
"""
    return page("Squid-OS on the Road — " + profile.get("name", "JF René"), body)


# ── event page ──────────────────────────────────────────────────────────────

def render_event(e, profile):
    chips = ""
    if e["date"]:
        chips += f'<span class="chip"><span class="icon">📅</span>{esc(fmt_date(e["date"]))}</span>'
    if e["place"]:
        chips += f'<span class="chip"><span class="icon">📍</span>{esc(e["place"])}</span>'
    if e["host"]:
        chips += f'<span class="chip"><span class="icon">🎤</span>{esc(e["host"])}</span>'
    if e["upcoming"]:
        cta = f'<a class="btn btn-primary" href="{esc(e["url"])}" target="_blank" rel="noopener">Reserve a seat →</a>' if e["url"] else ""
    else:
        buttons = []
        if e["url"]:
            buttons.append(f'<a class="btn btn-ghost" href="{esc(e["url"])}" target="_blank" rel="noopener">Event page ↗</a>')
        if e["has_deck"]:
            buttons.append(f'<a class="btn btn-ghost" href="../talks/{e["id"]}/deck/index.html" target="_blank" rel="noopener">View in browser ↗</a>')
        if e["has_pdf"]:
            buttons.append(f'<a class="btn btn-primary" href="../talks/{e["id"]}/deck/{esc(e["pdf_name"])}">Download PDF ↓</a>')
        cta = " ".join(buttons)
    badge = "Upcoming" if e["upcoming"] else "Past"
    logo_data = data_uri("profile/assets/squid-logo.png")
    mark_data = data_uri("profile/assets/squid-mark.png")
    li_data = data_uri("profile/assets/linkedin.png")
    body = f"""
<header class="site-header">
  <div class="wrap">
    <a class="brand" href="../index.html"><img src="{logo_data}" alt="Squid-OS"></a>
    <nav class="site-nav"><a href="../index.html">← All events</a><a class="li" href="{esc(profile.get("linkedin","#"))}" target="_blank" rel="noopener" aria-label="LinkedIn"><img src="{li_data}" alt="LinkedIn"></a></nav>
  </div>
</header>

<div class="wrap">
  <div class="ev-head">
    <div class="kicker">{esc(badge)} · {esc(e["name"] or "Talk")}</div>
    <h1>{esc(e["title"])}</h1>
    <div class="ev-meta">{chips}</div>
  </div>
  <div class="ev-desc">
    <div class="prose"><p>{esc(e["message"])}</p></div>
    <div class="cta-row">{cta}</div>
  </div>
</div>

<footer class="site-footer">
  <div class="wrap">
    <span>Squid-OS on the Road</span>
    <img src="{mark_data}" alt="">
  </div>
</footer>
"""
    return page(f'{e["name"] or e["title"]} — Squid-OS on the Road', body)


# ── TEMP: TechNoël community promo pages ───────────────────────────────────
def _banner_block(prefix, kind="social"):
    """Return HTML for a community's banners of a given kind.

    kind="social"  -> {prefix}_{lang}.png (1254x1254 social creative)
    kind="meetup"  -> {prefix}_meetup_{lang}.png (Meetup-format event page banner)
    """
    blocks = []
    items = []
    if kind == "social":
        files = [f"{prefix}_{lang}.png" for lang in ("en", "fr")]
        size_cap = "1254×1254"
    else:
        files = [f"{prefix}_meetup_{lang}.png" for lang in ("en", "fr")]
        size_cap = "Meetup format"
    for f in files:
        if (TECHNOEL_DIR / f).exists():
            rel = str((TECHNOEL_DIR / f).relative_to(ROOT))
            out_rel = f"assets/{f}"
            cap = "English" if f.endswith("_en.png") else "Français"
            wide = ' wide' if kind == "meetup" else ''
            blocks.append(
                f'<a class="banner{wide}" href="{out_rel}">'
                f'<img src="{data_uri(rel)}" alt="{esc(cap)}">'
                f'<div class="cap">{esc(cap)} · {size_cap} · click to view</div></a>'
            )
    single = ' single' if len(blocks) <= 1 else ''
    return f'<div class="banners{single}">{"".join(blocks)}</div>'


def render_technoel_index(data):
    ev = data.get("event", {})
    comms = data.get("communities", [])
    desc_paras = "".join(f"<p>{esc(p)}</p>" for p in data.get("description", []))
    logo_data = data_uri("profile/assets/squid-logo.png")
    mark_data = data_uri("profile/assets/squid-mark.png")
    cards = ""
    for c in comms:
        waiting = c.get("status") == "waiting"
        if waiting:
            badge = (
                '<span class="status-badge waiting" title="Waiting for response">'
                '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>'
                'Waiting for response</span>'
            )
        else:
            badge = (
                '<span class="status-badge confirmed" title="Confirmed">'
                '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>'
                'Confirmed</span>'
            )
        cards += f"""<a class="event" href="{c['slug']}.html">
  <div class="top"><h3>{esc(c['name'])}</h3><span class="date">{esc(c.get('contact',''))}</span></div>
  {badge}
  <div class="where">Marketing material</div>
</a>"""
    body = f"""

<header class="site-header">
  <div class="wrap">
    <a class="brand" href="../index.html"><img src="{logo_data}" alt="Squid-OS"></a>
    <nav class="site-nav"><a href="../index.html">← Home</a></nav>
  </div>
</header>

<div class="wrap">
  <div class="ev-head">
    <div class="kicker">Tech Noël · Community partners</div>
    <h1>TechNoël</h1>
    <div class="comm-intro">{desc_paras}</div>
  </div>
  <div class="events-label up">Communities</div>
  <div class="events" style="margin-bottom:72px">{cards}</div>
</div>

<footer class="site-footer">
  <div class="wrap">
    <span>Squid-OS on the Road</span>
    <img src="{mark_data}" alt="">
  </div>
</footer>
"""
    return page("Tech Noël — Communities", body)


def render_technoel_community(data, comm):
    ev = data.get("event", {})
    prefix = TECHNOEL_BANNER_PREFIX.get(comm["slug"], "")
    name = esc(comm["name"])
    # first name of the contact for a personal greeting
    contact = comm.get("contact", "")
    first_name = esc(contact.split()[0]) if contact else "there"
    tickets_en = ev.get("tickets_en", "")
    tickets_fr = ev.get("tickets_fr", "")
    caption_en = "".join(f"<p>{esc(p.format(community=name))}</p>" for p in data.get("caption_en", []))
    caption_fr = "".join(f"<p>{esc(p.format(community=name))}</p>" for p in data.get("caption_fr", []))
    audience = esc(data.get("audience", ""))
    venue_name = esc(ev.get("venue_name", ""))
    venue_addr = esc(ev.get("venue_address", ""))
    capacity = ev.get("capacity", "")
    price_reg = esc(ev.get("price_regular", ""))
    price_stu = esc(ev.get("price_student", ""))
    date_fmt = esc(fmt_date(ev.get("date", "")))
    # community + partner network links (Luma / Meetup) if provided
    net_links = ""
    if comm.get("luma_url"):
        net_links += f'<a class="btn btn-ghost" href="{esc(comm["luma_url"])}" target="_blank" rel="noopener">Your Luma ↗</a> '
    if comm.get("meetup_url"):
        net_links += f'<a class="btn btn-ghost" href="{esc(comm["meetup_url"])}" target="_blank" rel="noopener">Your Meetup ↗</a>'
    logo_data = data_uri("profile/assets/squid-logo.png")
    mark_data = data_uri("profile/assets/squid-mark.png")
    linkedin_url = load_profile().get("linkedin", "#")
    # other participating communities (everyone except this one, and only confirmed) for the link block
    others = [c for c in data.get("communities", []) if c["slug"] != comm["slug"] and c.get("status") != "waiting"]
    other_items = "".join(
        f'<li><a href="{esc(c["slug"])}.html">{esc(c["name"])}</a>'
        + (f' <span class="other-contact">· {esc(c["contact"])}</span>' if c.get("contact") else "")
        + '</li>'
        for c in others
    )
    other_block = f"""
    <h2 class="other-heading">Also participating</h2>
    <p class="promo-lead">Tag or link the other communities joining the night so your post reaches their members too.</p>
    <ul class="other-communities">{other_items}</ul>
    """
    body = f"""

<header class="site-header">
  <div class="wrap">
    <a class="brand" href="../index.html"><img src="{logo_data}" alt="Squid-OS"></a>
    
  </div>
</header>

<div class="wrap">
  <div class="comm-head">
    <div class="kicker">Tech Noël · Partner kit</div>
    <h1>Hey {first_name}!</h1>
    <div class="comm-intro">
      <p>Thank you for having <strong>{name}</strong> join the Tech Noël event.<br>Here's everything you need to promote the night on your own channels.</p>
      <p class="intro-sign">— JF</p>
    </div>
    <div class="starter-kit">
      <span class="sk-label">Starter kit</span>
      <ol>
        <li><a href="#share">Share on social</a></li>
        <li><a href="#caption">Suggested social caption</a></li>
        <li><a href="#luma">Create the event on your Luma / Meetup</a></li>
        <li><a href="#tickets">Tickets &amp; venue info</a></li>
      </ol>
    </div>
  </div>

  <section class="promo-section" id="share">
    <h2>Share on social</h2>
    <p class="promo-lead">Post the creative on <strong>LinkedIn, Instagram, Facebook</strong>, and anywhere else your community gathers. Each banner is <strong>1254 × 1254 px</strong> — the standard LinkedIn post size, so it drops straight into a feed. Click any banner to download the full-resolution file.</p>
    <ul class="promo-list">
      <li><strong>Suggestion:</strong> post on your community page and on your <strong>personal LinkedIn</strong>. Two posts, twice the reach.</li>
    </ul>
    <div class="banners-label">Social networks</div>
    {_banner_block(prefix, "social")}
    <div class="banners-label">Event page (Meetup format)</div>
    {_banner_block(prefix, "meetup")}
    {other_block}
  </section>

  <section class="promo-section" id="caption">
    <h2>Suggested social caption</h2>
    <div class="caption-grid">
      <blockquote class="caption">
        <span class="cap-lang">English</span>
        {caption_en}
        <p class="caption-note">Seats are limited.<br>Visit <a href="{esc(tickets_en)}" target="_blank" rel="noopener">{esc(tickets_en)}</a> to reserve your spot.</p>
        <p class="caption-sign">— {name} is proud to be part of the night. 🎄</p>
      </blockquote>
      <blockquote class="caption">
        <span class="cap-lang">Français</span>
        {caption_fr}
        <p class="caption-note">Places limitées.<br>Visitez <a href="{esc(tickets_fr)}" target="_blank" rel="noopener">{esc(tickets_fr)}</a> pour réserver votre place.</p>
        <p class="caption-sign">— {name} est fier de faire partie de cette soirée. 🎄</p>
      </blockquote>
    </div>
  </section>

  <section class="promo-section" id="luma">
    <h2>Create the event on your Luma / Meetup</h2>
    <p class="promo-lead">List Tech Noël on your own <strong>Luma</strong> or <strong>Meetup</strong> page so your members can find it where they already look. A few things to include:</p>
    <ul class="promo-list">
      <li><strong>Use the banner</strong> from above as the event image — it's sized for social and reads well in a feed.</li>
      <li><strong>Link the official ticket page</strong> in your description: <a class="inline-link" href="{esc(tickets_en)}" target="_blank" rel="noopener">{esc(tickets_en)}</a>. People must <strong>buy a ticket</strong> to reserve their spot. Subscribing to the Meetup/Luma event alone does not count. Every dollar goes to the Centraide donation.</li>
      <li><strong>Mention it's limited to {capacity} seats</strong> — space at {venue_name} is capped, so early sign-ups fill up fast.</li>
      <li><strong>Copy the suggested caption</strong> from above so the message stays consistent across all partners.</li>
    </ul>
    <div class="cta-row">
      <a class="btn btn-primary" href="{esc(tickets_en)}" target="_blank" rel="noopener">Official tickets →</a>
      {net_links}
    </div>
  </section>

  <section class="promo-section" id="tickets">
    <h2>Tickets &amp; venue info</h2>
    <p class="promo-lead">All proceeds go to the Centraide donation, and seating is capped at <strong>{capacity} guests</strong> — encourage your community to grab a spot early.</p>
    <div class="venue-card">
      <div class="venue-row"><span class="v-k">Date</span><span>{date_fmt}</span></div>
      <div class="venue-row"><span class="v-k">Venue</span><span>{venue_name}</span></div>
      <div class="venue-row"><span class="v-k">Address</span><span>{venue_addr}</span></div>
      <div class="venue-row"><span class="v-k">Capacity</span><span>{capacity} guests</span></div>
      <div class="venue-row"><span class="v-k">Regular</span><span>{price_reg}</span></div>
      <div class="venue-row"><span class="v-k">Student</span><span>{price_stu}</span></div>
    </div>
    <div class="cta-row">
      <a class="btn btn-primary" href="{esc(tickets_en)}" target="_blank" rel="noopener">Tickets — English →</a>
      <a class="btn btn-primary" href="{esc(tickets_fr)}" target="_blank" rel="noopener">Billets — Français →</a>
    </div>
  </section>

  <section class="promo-section" id="volunteer">
    <h2>Volunteer</h2>
    <p class="promo-lead">We're also looking for volunteers to help on the night of the event. If any member of your community is willing to lend a hand, ask them to reach out to me directly on LinkedIn.</p>
    <div class="cta-row">
      <a class="btn btn-ghost" href="{esc(linkedin_url)}" target="_blank" rel="noopener">Contact me on LinkedIn →</a>
    </div>
  </section>
</div>

<footer class="site-footer">
  <div class="wrap">
    <span>Squid-OS on the Road</span>
    <img src="{mark_data}" alt="">
  </div>
</footer>
"""
    return page(f'Tech Noël — {comm["name"]}', body)
# ── END TEMP ────────────────────────────────────────────────────────────────


# ── main ────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="report only, write nothing")
    args = ap.parse_args()

    profile = load_profile()
    projects = load_projects()
    events = load_events()

    print(f"profile: {profile.get('name','?')} · {len(projects)} projects · {len(events)} events")
    for e in events:
        flag = "UPCOMING" if e["upcoming"] else "past    "
        extras = []
        if e["has_pdf"]:
            extras.append("pdf")
        if e["url"]:
            extras.append("url")
        print(f"  [{flag}] {e['date'] or '????-??-??'}  {e['id']:22s} {' '.join(extras)}")

    if args.check:
        return

    OUT.mkdir(exist_ok=True)
    (OUT / "events").mkdir(exist_ok=True)
    (OUT / "index.html").write_text(render_home(profile, projects, events))
    print(f"wrote {OUT/'index.html'}")
    for e in events:
        p = OUT / "events" / f"{e['id']}.html"
        p.write_text(render_event(e, profile))
        print(f"wrote {p.relative_to(ROOT)}")
        # copy the whole deck (html + css + images) into out/ so the event page's
        # relative links resolve for both "View in browser" and "Download PDF"
        if e["has_deck"] or e["has_pdf"]:
            deck_src = ROOT / "talks" / e["id"] / "deck"
            deck_out = OUT / "talks" / e["id"] / "deck"
            shutil.copytree(deck_src, deck_out, dirs_exist_ok=True)

    # ── TEMP: TechNoël community promo pages ────────────────────────────────
    technoel = load_technoel()
    if technoel:
        tdir = OUT / "technoel"
        tdir.mkdir(exist_ok=True)
        # copy banner assets so the download links resolve at full res
        assets_dir = tdir / "assets"
        assets_dir.mkdir(exist_ok=True)
        for png in TECHNOEL_DIR.glob("*.png"):
            shutil.copy2(png, assets_dir / png.name)
        (tdir / "index.html").write_text(render_technoel_index(technoel))
        print(f"wrote {tdir/'index.html'}")
        for c in technoel.get("communities", []):
            cp = tdir / f"{c['slug']}.html"
            cp.write_text(render_technoel_community(technoel, c))
            print(f"wrote {cp.relative_to(ROOT)}")
    # ── END TEMP ────────────────────────────────────────────────────────────


if __name__ == "__main__":
    sys.exit(main())
def render_technoel_community(data, comm):
    ev = data.get("event", {})
    prefix = TECHNOEL_BANNER_PREFIX.get(comm["slug"], "")
    name = esc(comm["name"])
    # first name of the contact for a personal greeting
    contact = comm.get("contact", "")
    first_name = esc(contact.split()[0]) if contact else "there"
    tickets_en = ev.get("tickets_en", "")
    tickets_fr = ev.get("tickets_fr", "")
    caption_en = "".join(f"<p>{esc(p.format(community=name))}</p>" for p in data.get("caption_en", []))
    caption_fr = "".join(f"<p>{esc(p.format(community=name))}</p>" for p in data.get("caption_fr", []))
    audience = esc(data.get("audience", ""))
    venue_name = esc(ev.get("venue_name", ""))
    venue_addr = esc(ev.get("venue_address", ""))
    capacity = ev.get("capacity", "")
    price_reg = esc(ev.get("price_regular", ""))
    price_stu = esc(ev.get("price_student", ""))
    date_fmt = esc(fmt_date(ev.get("date", "")))
    # community + partner network links (Luma / Meetup) if provided
    net_links = ""
    if comm.get("luma_url"):
        net_links += f'<a class="btn btn-ghost" href="{esc(comm["luma_url"])}" target="_blank" rel="noopener">Your Luma ↗</a> '
    if comm.get("meetup_url"):
        net_links += f'<a class="btn btn-ghost" href="{esc(comm["meetup_url"])}" target="_blank" rel="noopener">Your Meetup ↗</a>'
    logo_data = data_uri("profile/assets/squid-logo.png")
    mark_data = data_uri("profile/assets/squid-mark.png")
    linkedin_url = load_profile().get("linkedin", "#")
    body = f"""

<header class="site-header">
  <div class="wrap">
    <a class="brand" href="../index.html"><img src="{logo_data}" alt="Squid-OS"></a>
    
  </div>
</header>

<div class="wrap">
  <div class="comm-head">
    <div class="kicker">Tech Noël · Partner kit</div>
    <h1>Hey {first_name}!</h1>
    <div class="comm-intro">
      <p>Thank you for having <strong>{name}</strong> join the Tech Noël event.<br>Here's everything you need to promote the night on your own channels.</p>
      <p class="intro-sign">— JF</p>
    </div>
    <div class="starter-kit">
      <span class="sk-label">Starter kit</span>
      <ol>
        <li><a href="#share">Share on social</a></li>
        <li><a href="#caption">Suggested social caption</a></li>
        <li><a href="#luma">Create the event on your Luma / Meetup</a></li>
        <li><a href="#tickets">Tickets &amp; venue info</a></li>
      </ol>
    </div>
  </div>

  <section class="promo-section" id="share">
    <h2>Share on social</h2>
    <p class="promo-lead">Post the creative on <strong>LinkedIn, Instagram, Facebook</strong>, and anywhere else your community gathers. Each banner is <strong>1254 × 1254 px</strong> — the standard LinkedIn post size, so it drops straight into a feed. Click any banner to download the full-resolution file.</p>
    <ul class="promo-list">
      <li><strong>Suggestion:</strong> post on your community page and on your <strong>personal LinkedIn</strong>. Two posts, twice the reach.</li>
    </ul>
    <div class="banners-label">Social networks</div>
    {_banner_block(prefix, "social")}
    <div class="banners-label">Event page (Meetup format)</div>
    {_banner_block(prefix, "meetup")}
  </section>

  <section class="promo-section" id="caption">
    <h2>Suggested social caption</h2>
    <div class="caption-grid">
      <blockquote class="caption">
        <span class="cap-lang">English</span>
        {caption_en}
        <p class="caption-note">Seats are limited.<br>Visit <a href="{esc(tickets_en)}" target="_blank" rel="noopener">{esc(tickets_en)}</a> to reserve your spot.</p>
        <p class="caption-sign">— {name} is proud to be part of the night. 🎄</p>
      </blockquote>
      <blockquote class="caption">
        <span class="cap-lang">Français</span>
        {caption_fr}
        <p class="caption-note">Places limitées.<br>Visitez <a href="{esc(tickets_fr)}" target="_blank" rel="noopener">{esc(tickets_fr)}</a> pour réserver votre place.</p>
        <p class="caption-sign">— {name} est fier de faire partie de cette soirée. 🎄</p>
      </blockquote>
    </div>
  </section>

  <section class="promo-section" id="luma">
    <h2>Create the event on your Luma / Meetup</h2>
    <p class="promo-lead">List Tech Noël on your own <strong>Luma</strong> or <strong>Meetup</strong> page so your members can find it where they already look. A few things to include:</p>
    <ul class="promo-list">
      <li><strong>Use the banner</strong> from above as the event image — it's sized for social and reads well in a feed.</li>
      <li><strong>Link the official ticket page</strong> in your description: <a class="inline-link" href="{esc(tickets_en)}" target="_blank" rel="noopener">{esc(tickets_en)}</a>. People must <strong>buy a ticket</strong> to reserve their spot. Subscribing to the Meetup/Luma event alone does not count. Every dollar goes to the Centraide donation.</li>
      <li><strong>Mention it's limited to {capacity} seats</strong> — space at {venue_name} is capped, so early sign-ups fill up fast.</li>
      <li><strong>Copy the suggested caption</strong> from above so the message stays consistent across all partners.</li>
    </ul>
    <div class="cta-row">
      <a class="btn btn-primary" href="{esc(tickets_en)}" target="_blank" rel="noopener">Official tickets →</a>
      {net_links}
    </div>
  </section>

  <section class="promo-section" id="tickets">
    <h2>Tickets &amp; venue info</h2>
    <p class="promo-lead">All proceeds go to the Centraide donation, and seating is capped at <strong>{capacity} guests</strong> — encourage your community to grab a spot early.</p>
    <div class="venue-card">
      <div class="venue-row"><span class="v-k">Date</span><span>{date_fmt}</span></div>
      <div class="venue-row"><span class="v-k">Venue</span><span>{venue_name}</span></div>
      <div class="venue-row"><span class="v-k">Address</span><span>{venue_addr}</span></div>
      <div class="venue-row"><span class="v-k">Capacity</span><span>{capacity} guests</span></div>
      <div class="venue-row"><span class="v-k">Regular</span><span>{price_reg}</span></div>
      <div class="venue-row"><span class="v-k">Student</span><span>{price_stu}</span></div>
    </div>
    <div class="cta-row">
      <a class="btn btn-primary" href="{esc(tickets_en)}" target="_blank" rel="noopener">Tickets — English →</a>
      <a class="btn btn-primary" href="{esc(tickets_fr)}" target="_blank" rel="noopener">Billets — Français →</a>
    </div>
  </section>

  <section class="promo-section" id="volunteer">
    <h2>Volunteer</h2>
    <p class="promo-lead">We're also looking for volunteers to help on the night of the event. If any member of your community is willing to lend a hand, ask them to reach out to me directly on LinkedIn.</p>
    <div class="cta-row">
      <a class="btn btn-ghost" href="{esc(linkedin_url)}" target="_blank" rel="noopener">Contact me on LinkedIn →</a>
    </div>
  </section>
</div>

<footer class="site-footer">
  <div class="wrap">
    <span>Squid-OS on the Road</span>
    <img src="{mark_data}" alt="">
  </div>
</footer>
"""
    return page(f'Tech Noël — {comm["name"]}', body)
# ── END TEMP ────────────────────────────────────────────────────────────────


# ── main ────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="report only, write nothing")
    args = ap.parse_args()

    profile = load_profile()
    projects = load_projects()
    events = load_events()

    print(f"profile: {profile.get('name','?')} · {len(projects)} projects · {len(events)} events")
    for e in events:
        flag = "UPCOMING" if e["upcoming"] else "past    "
        extras = []
        if e["has_pdf"]:
            extras.append("pdf")
        if e["url"]:
            extras.append("url")
        print(f"  [{flag}] {e['date'] or '????-??-??'}  {e['id']:22s} {' '.join(extras)}")

    if args.check:
        return

    OUT.mkdir(exist_ok=True)
    (OUT / "events").mkdir(exist_ok=True)
    (OUT / "index.html").write_text(render_home(profile, projects, events))
    print(f"wrote {OUT/'index.html'}")
    for e in events:
        p = OUT / "events" / f"{e['id']}.html"
        p.write_text(render_event(e, profile))
        print(f"wrote {p.relative_to(ROOT)}")
        # copy the whole deck (html + css + images) into out/ so the event page's
        # relative links resolve for both "View in browser" and "Download PDF"
        if e["has_deck"] or e["has_pdf"]:
            deck_src = ROOT / "talks" / e["id"] / "deck"
            deck_out = OUT / "talks" / e["id"] / "deck"
            shutil.copytree(deck_src, deck_out, dirs_exist_ok=True)

    # ── TEMP: TechNoël community promo pages ────────────────────────────────
    technoel = load_technoel()
    if technoel:
        tdir = OUT / "technoel"
        tdir.mkdir(exist_ok=True)
        # copy banner assets so the download links resolve at full res
        assets_dir = tdir / "assets"
        assets_dir.mkdir(exist_ok=True)
        for png in TECHNOEL_DIR.glob("*.png"):
            shutil.copy2(png, assets_dir / png.name)
        (tdir / "index.html").write_text(render_technoel_index(technoel))
        print(f"wrote {tdir/'index.html'}")
        for c in technoel.get("communities", []):
            cp = tdir / f"{c['slug']}.html"
            cp.write_text(render_technoel_community(technoel, c))
            print(f"wrote {cp.relative_to(ROOT)}")
    # ── END TEMP ────────────────────────────────────────────────────────────


if __name__ == "__main__":
    sys.exit(main())
