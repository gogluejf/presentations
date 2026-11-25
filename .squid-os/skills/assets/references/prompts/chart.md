# Prompt style: CHARTS (single, punchy)

Use for: ONE conceptual chart/visual where gen-AI efficiency beats hand-SVG.
For charts with real numbers the audience will scrutinize → use `svg` or
`screenshot` instead (gen AI hallucinates data).

## Template

```
Create a presentation slide image (16:9 landscape) containing a single
<CHART TYPE: bar chart / line chart / comparison diagram / ...>.

Data (render EXACTLY these values, nothing else):
- <label>: <value>
- <label>: <value>
- ...

Style: use the attached image as a STRICT VISUAL STYLE REFERENCE — not a
content reference. Clean, minimalist, semi-flat vector rendering. Crisp
contours, thin outlines, subtle dimensional shading. Minimal glow — no bloom,
no neon effects, no excessive reflections. Clean, modern, minimal chrome: no
glossy 3D, no metallic effects, no decorative ribbons, no heavy borders, no
gridline clutter, no legend boxes unless needed. Do NOT reproduce the
reference's content.

Theme & colors: exact palette from the design system — {{PALETTE}}.
Bars/lines in gold and orange; the emphasized element in gold, the rest in
orange or dim. Labels in cream, readable at slide scale.

Composition: <what gets visual emphasis — e.g. "the local bar dwarfs the
cloud bar">. Leave margin for the slide title above.

Labels: only the labels listed in Data. No other text, no titles inside the
image (the slide provides the title).

Background: fully transparent PNG background with a real alpha channel — ALWAYS.
```

## Placeholders (substitute before sending — never send raw)
- `{{PALETTE}}` → run `python3 <skill-folder>/scripts/palette.py` (live values from the design system)

## Rules
- Output is ALWAYS a transparent PNG — verify the alpha channel after download (pixel check); if GPT baked a background, re-ask or apply bg-match
- State every value explicitly — never "show that local is faster"
- Emphasis = the claim: which element wins gets gold
- If the chart has >5 data points or needs axes with units → it's probably an
  svg/screenshot job, not a gen-AI job
- Verify the rendered numbers against the prompt after download — if they
  drifted, regenerate; never ship a chart whose numbers you didn't check
