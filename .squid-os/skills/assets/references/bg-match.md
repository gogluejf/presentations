# bg-match: recolor an image's background to the exact slide background

*2026-11-24*

**Goal:** take a generated/provided raster that has a *baked-in* solid background
(e.g. dark plum) and replace that background with the **exact slide background
gradient**, so the image edge is mathematically invisible — no fade, no padding,
no size change. Content (subject, text, glow) stays 100% original-colored.

Use this instead of `gradient-seamless.md` when the image already sits on a
background close to the deck's palette and you want a pixel-exact seam rather
than an elliptical fade.

## When to use / skip

| Image type | Action |
|---|---|
| Baked-in solid/gradient background (most ai-image art) | **apply bg-match** |
| Transparent / alpha PNG (logos, marks, cut-out icons) | **SKIP** — transparency already blends; recoloring would paint over the alpha |

## How it works (v2 — the version that works)

1. **Build the slide gradient** — vertical gradient from `--top` to `--bot`
   (the deck's bg variant), sampled per-row so each pixel gets the exact color
   the slide has at that height.
2. **Soft distance mask** — per pixel, max-channel distance from the gradient
   color at that position:
   - `dist <= lo` (default 25) → pure background → replace with gradient
   - `dist >= hi` (default 60) → pure content → keep original
   - between → linear blend
3. **Feather** — light Gaussian blur (default 3px) on the mask boundary so the
   seam dissolves over a few pixels.
4. **Composite** — `Image.composite(original, gradient, mask)`.

### Why v2 over v1/v3
- **v1** (flat single-color bg): tinted bright content that was close to the bg
  color → text/glow got a gradient wash.
- **v3** (border-ring bg estimation): modeled the source vignette but introduced
  patchy artifacts and flattened the radial glow.
- **v2** (position-matched gradient + soft ramp): cleanest — content stays
  original, background is an exact match, seam is smooth.

## Usage

```bash
python3 <skill-folder>/scripts/bg_match.py INPUT OUTPUT \
  --top "#231924" --bot "#251b26" [--lo 25] [--hi 60] [--feather 3]
```

- `--top` / `--bot`: the slide bg gradient colors. Read them from
  `talks/<name>/deck/css/style.css` (`--bg-a-top`, `--bg-a-bot`, etc.) for the
  variant the slide uses (A/B/C). Default A: `#231924` → `#251b26`.
- `--lo` / `--hi`: the distance ramp. Raise `--lo` if background isn't being
  replaced enough; raise `--hi` if content edges are getting eaten.
- `--feather`: seam smoothness. Keep small (2–4); large values bleed into content.

## Tuning per image

- Text/glow getting a slight wash → raise `--hi` (wider "keep as content" band).
- Visible rectangular edge remaining → lower `--lo` (more counts as background).
- Halo around the subject → lower `--feather`.

## Verify (non-negotiable)

After every run: `inspect_media` the output. Check:
- Subject/text/glow are crisp and original-colored (no wash)
- Background is one smooth gradient, no hard rectangular edge or color seam
- No halo or smearing at the boundary

If any check fails, tune the params and re-run — do not ship unvalidated.

## Dependencies

PIL only (`from PIL import Image, ImageFilter`). No numpy required.
