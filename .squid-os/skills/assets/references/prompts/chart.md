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

Style: match the attached reference images — same rendering and mood as the
deck. Clean, modern, minimal chrome: no 3D, no gridline clutter, no legend
boxes unless needed.

Theme & colors: dark plum background (#2a1f28 family). Bars/lines in gold
(#f0c040) and orange (#f08912); the emphasized element in gold, the rest in
orange or dim (#a89aa2). Labels in cream (#f4e8e0), readable at slide scale.

Composition: <what gets visual emphasis — e.g. "the local bar dwarfs the
cloud bar">. Leave margin for the slide title above.

Labels: only the labels listed in Data. No other text, no titles inside the
image (the slide provides the title).

Background: <dark plum theme OR fully transparent alpha — pick one>.
```

## Rules
- State every value explicitly — never "show that local is faster"
- Emphasis = the claim: which element wins gets gold
- If the chart has >5 data points or needs axes with units → it's probably an
  svg/screenshot job, not a gen-AI job
- Verify the rendered numbers against the prompt after download — if they
  drifted, regenerate; never ship a chart whose numbers you didn't check
