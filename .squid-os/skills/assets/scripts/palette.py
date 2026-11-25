#!/usr/bin/env python3
"""Design-system palette reader — single source of truth for prompt colors.

The palette lives in engine/template-deck/css/style.css.tpl (:root vars).
Prompt templates reference it as {{PALETTE}}; build_prompt.py (or this
script) substitutes the live values so prompts never hardcode stale hexes.

Usage:
  python3 palette.py            # print the {{PALETTE}} block
  python3 palette.py --json     # print as JSON
"""
import argparse, json, re, sys
from pathlib import Path

CSS_TPL = Path(__file__).resolve().parent.parent.parent.parent.parent / "engine" / "template-deck" / "css" / "style.css.tpl"

VARS = ["bg-a-top", "bg-a-bot", "bg-b-top", "bg-b-bot", "bg-c-top", "bg-c-bot",
        "title", "dim", "gold", "orange", "green", "red"]


def get_palette():
    css = CSS_TPL.read_text()
    root = re.search(r":root\s*{([^}]+})", css)
    if not root:
        sys.exit("error: :root block not found in style.css.tpl")
    out = {}
    for name, val in re.findall(r"--([a-z-]+):\s*(#[0-9a-fA-F]{3,8})", root.group(1)):
        out[name] = val.lower()
    missing = [v for v in VARS if v not in out]
    if missing:
        sys.exit(f"error: missing vars in design system: {missing}")
    return out


def palette_block(p=None):
    p = p or get_palette()
    return (f"dark plum background (gradient {p['bg-a-top']} → {p['bg-a-bot']}, "
            f"variants B {p['bg-b-top']} → {p['bg-b-bot']} and C {p['bg-c-top']} → {p['bg-c-bot']}), "
            f"accents in gold ({p['gold']}) and orange ({p['orange']}), "
            f"warm cream highlights/typography ({p['title']}), dimmed elements ({p['dim']})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    p = get_palette()
    print(json.dumps(p, indent=1) if a.json else palette_block(p))
