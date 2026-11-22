# Screenshot backend: rich HTML → stunning PNG

This backend exists for one reason: **HTML/CSS can produce graphics no other
backend matches** — glassmorphism, glow, gradients, depth, motion-blur echoes,
precision data-viz. When a slide needs a VISUAL SHOWSTOPPER that must be
deterministic (real data, exact composition), this is the tool. SVG is for
diagrams; this is for art-grade graphics with engineering precision.

## 1. Design before markup

Before writing a line of HTML, decide (and say it to the user):
- **The one thing the eye hits first** — every stunning graphic has a single
  focal moment. Everything else supports it at lower contrast.
- **The emotion** — power? elegance? danger? The palette emphasis follows:
  gold = prestige/point, orange = energy/human, red = warning/cost, green =
  success, dim = the old world being replaced.
- **Scale drama** — slides are viewed from 3 meters. Use SIZE contrast boldly:
  a 120px number next to 24px labels. Whitespace is luxury — don't fill it.

## 2. The visual toolkit (this is why we're here)

Lean on what HTML does better than any image model:

- **Depth & glow** — `box-shadow` stacks (multiple, colored, large radii) for
  neon glow; radial-gradient backdrops; subtle `backdrop-filter: blur()` glass
  panels over gradient fields
- **Gradient craft** — multi-stop linear/radial gradients from the design
  system palette (gold→orange is THE brand move); gradient text via
  `background-clip: text`; conic gradients for rings/dials
- **Precision data-viz** — bars/lines/rings as divs or inline SVG with EXACT
  values; animated-feel compositions (motion streaks, echo trails via
  repeated low-opacity copies); counters at hero scale
- **Texture & atmosphere** — noise via tiny inline SVG `feTurbulence`,
  vignette overlays (`radial-gradient(transparent, rgba(0,0,0,.5))`),
  grid/blueprint backgrounds at low opacity
- **Typography as graphic** — massive mono numbers, letter-spaced kickers,
  outlined text (`-webkit-text-stroke`) for ghost layers behind heroes
- **Composition** — rule-of-thirds placement, diagonal energy lines, framed
  negative space around the hero element

Constraints that keep it ON-BRAND and slide-ready:
- Palette discipline: cream/gold/orange/green/red/dim + the plum bg family.
  Glow/shadow may lighten/darken these — never introduce new hues
- Fonts: system sans (Segoe UI/Inter stack) + ui-monospace. No webfonts
  (must render from disk, offline)
- Fixed canvas: `body { width:1920px; height:1080px; margin:0; overflow:hidden }`
  — or the sub-region size the slide slot needs. The screenshot IS the crop
- Real data hardcoded in markup — deterministic by design, no fetching
- NO slide chrome: no title, no footer, no slide number — the slide carries
  words; this carries the picture
- Background: theme plum (bg=theme) OR `background:transparent` (bg=alpha)

Save the widget under the talk: `talks/<name>/assets/widgets/<asset-id>.html`
— it's an editable source; iterate on the HTML and re-shoot, never raster-edit.

## 3. Render + capture

```bash
chromium-browser --headless=new --no-sandbox --disable-gpu \
  --window-size=1920,1080 --hide-scrollbars \
  --virtual-time-budget=5000 \
  --screenshot=<talk>/assets/images/<asset-id>.png \
  file://$PWD/talks/<name>/assets/widgets/<asset-id>.html
```
- `--virtual-time-budget=5000` lets fonts/gradients settle
- Alpha: add `--default-background-color=00000000`
- Widget needs live state/interaction → capture the real window via @skill:os-vision

## 4. Verify like a director, not a compiler

1. inspect_media the PNG at full size — then ask the hard questions:
   - What do I see in the first 0.5 seconds? Is it THE thing?
   - Would this stop someone mid-conference-hall? If it looks like a default
     dashboard, it isn't done — push the glow/scale/contrast further
   - Data exact? Labels readable at 3m? Anything clipped at the edge?
   - On-brand? Any hue that doesn't belong?
2. Iterate in the HTML until yes — this is where the iteration loop pays off
   (2 minutes of CSS tweaks vs a whole regeneration)
3. @tool:open for the user — their "holy shit" or "meh" is the real acceptance test
4. Gradient-seamless question (skip if alpha) — see generate.md

## When NOT to use this

- Simple bar/line/pie <5 points → hand SVG (editable, sharper, faster)
- Conceptual/metaphorical art → ai-image
- Clickable during the talk → that's a LIVE demo (demos skill), not an asset
