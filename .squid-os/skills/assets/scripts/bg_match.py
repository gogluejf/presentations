#!/usr/bin/env python3
"""bg-match v2: replace an image's baked-in background with the exact slide
gradient. Content (text, icons, subject, glow) stays 100% original.

  - Per-pixel distance from the position-matched slide gradient.
  - dist <= lo  -> background (replace with gradient)
  - dist >= hi  -> content (keep original)
  - between     -> linear blend
  - light Gaussian feather on the mask boundary for a smooth seam.

Usage:
  python3 bg_match.py INPUT OUTPUT --top "#231924" --bot "#251b26" [--lo 25] [--hi 60] [--feather 3]
"""
import argparse
from PIL import Image, ImageFilter


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--top", required=True)
    ap.add_argument("--bot", required=True)
    ap.add_argument("--lo", type=float, default=25)
    ap.add_argument("--hi", type=float, default=60)
    ap.add_argument("--feather", type=float, default=3)
    a = ap.parse_args()

    img = Image.open(a.input).convert("RGB")
    w, h = img.size
    top = hex2rgb(a.top)
    bot = hex2rgb(a.bot)
    ramp = a.hi - a.lo

    # Vertical slide gradient.
    grad = Image.new("RGB", (w, h))
    gp = grad.load()
    for y in range(h):
        t = y / max(1, h - 1)
        r = int(top[0] + (bot[0] - top[0]) * t)
        g = int(top[1] + (bot[1] - top[1]) * t)
        b = int(top[2] + (bot[2] - top[2]) * t)
        for x in range(w):
            gp[x, y] = (r, g, b)

    ip = img.load()
    mask = Image.new("L", (w, h))
    mp = mask.load()
    for y in range(h):
        t = y / max(1, h - 1)
        gr = int(top[0] + (bot[0] - top[0]) * t)
        gg = int(top[1] + (bot[1] - top[1]) * t)
        gb = int(top[2] + (bot[2] - top[2]) * t)
        for x in range(w):
            pr, pg, pb = ip[x, y]
            dist = max(abs(pr - gr), abs(pg - gg), abs(pb - gb))
            if dist <= a.lo:
                v = 0
            elif dist >= a.hi:
                v = 255
            else:
                v = int((dist - a.lo) / ramp * 255)
            mp[x, y] = v

    if a.feather > 0:
        mask = mask.filter(ImageFilter.GaussianBlur(radius=a.feather))

    out = Image.composite(img, grad, mask)
    out.save(a.output)
    print(f"saved {a.output} ({w}x{h}) lo={a.lo} hi={a.hi} feather={a.feather}")


if __name__ == "__main__":
    main()
