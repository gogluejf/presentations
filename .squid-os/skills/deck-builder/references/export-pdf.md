# export-pdf.py — Reference

Export a built deck to a PDF: one fully-rendered slide per page, landscape 1920×1080.

## Usage

```bash
python3 <skill-folder>/scripts/export-pdf.py --talk talks/<name>
# options
#   --out <path.pdf>   output PDF (default: talks/<name>/deck/<name>.pdf)
#   --dpi <n>          PDF density, default 150
```

## What it does

1. Reads `talks/<name>/deck/index.html` (must exist — run `build.py` first).
2. Inlines local CSS + images as data URIs → fully offline render (no network).
3. Strips the `fragment` class from every element → each page shows the slide
   as if every keyboard advance had happened (full render, no partials).
4. Strips the notes plugin and the remote-state sync script (needs the talk server).
5. Screenshots `#s1`…`#sN` with headless Chromium at 1920×1080, `--virtual-time-budget=8000`.
6. Stitches the PNGs into a landscape PDF via ImageMagick `convert`.

## Requirements

- `build.py` has been run (deck exists).
- Chromium binary: `~/.cache/ms-playwright/chromium-1217/chrome-linux64/chrome`,
  or `/usr/bin/chromium-browser`, or `/snap/bin/chromium` (found in this order).
- ImageMagick `convert` on PATH.
- Python 3, stdlib only.

## Timing

~1.5–3 s per slide → a 15-slide deck runs in roughly 30 s end to end.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `index.html not found` | Run `build.py --talk talks/<name> build` first. |
| `no chromium binary found` | Install via `npx playwright install chromium` or system chromium. |
| Slide image is blank / small | Increase `--virtual-time-budget` (e.g. 15000); check the HTML loads (open the temp export in a browser). |
| `convert` fails on large PNGs | Use `magick` (ImageMagick 7) or reduce `--dpi`. |
| Fonts look different than in the browser | Same as the render; the deck uses system fonts. No fix needed. |

## Notes

- The exported PDF is a **static snapshot** — fragments are merged into one page,
  not split across pages. If you need one page per fragment step, that's a
  different (heavier) mode; not supported yet.
- The PDF is disposable output — regenerate it whenever the deck is rebuilt.
  Do not hand-edit the PDF or store it in the deck/ folder for long.
