# Reveal.js Deck — Layout & Responsiveness Knowledge

Lessons from building the GenAI Mirego deck (`deck/`). These are the rules that
actually make slides look right and stay right across screen sizes.

## 1. The #1 rule: size in px on a fixed canvas, NOT vw/vh

Reveal.js renders each slide on a **fixed 1920×1080 canvas** and then scales that
whole canvas to fit the viewport. So:

- ✅ Size every offset/padding/gap/font in **px relative to 1920×1080**.
  The browser scales the entire slide uniformly → proportions are identical on a
  phone or a 4K wall.
- ❌ **Never use `vw`/`vh` for layout.** They track the *viewport*, not the slide.
  On a window wider than 16:9 (or a huge monitor) everything blows up and drifts
  off-center. This was the exact bug: `gap: 8vw`, `left: 8vw`, etc. made slide 2
  fall apart on a wide screen.

Quick conversion cheat-sheet (1920×1080 canvas):
| unit | ≈ px |
|------|------|
| 5vw  | 96   |
| 8vw  | 154  |
| 7vh  | 76   |
| 9vh  | 97   |
| 16vh | 173  |
| 55vh | 594  |
| 30vh | 324  |

Force the canvas height (Reveal v5 + `center:false` leaves sections at height:0):
```css
.reveal .slides > section { height: 1080px; box-sizing: border-box; }
```

## 2. Equal horizontal rhythm for two-column slides

For a left-text / right-media slide you want **three equal whitespace zones**:
before col 1 · between cols · after col 2.

What works (slide 2 pattern):
```css
.cols { position:absolute; left:154px; right:154px; top:0; bottom:0;
        display:flex; align-items:center; }
.col  { flex:none; }                       /* size to content, don't stretch */
.col:first-child { align-items:flex-start; padding-left:154px; }
.col:last-child  { align-items:center;     padding-right:154px; }
.cols { justify-content:space-between; gap:0; }
```
- `flex:none` is critical — with `flex:1` the columns stretch to equal width but
  the content only fills part of it, leaving a dead zone in the middle.
- Outer margins come from col padding; the middle gap falls out of the remaining
  space via `space-between`.

### Gotcha: media cluster wider than one third
If avatar+QR (or any media group) is **wider than 1/3 of the canvas**, it overflows
the right edge and eats the middle gap. Fix: shrink the media (e.g. avatar
`height: 30vh`) so the whole cluster fits within one third, *then* the equal-thirds
padding holds. Measure first:
```js
// natural cluster width = avatar.w + gap + qr.w ; compare to innerWidth/3
```

## 3. Vertical centering needs BOTH axes

Content sits off-center until you set:
- container: `align-items: center` (centers columns against each other), **and**
- each column: `display:flex; flex-direction:column; justify-content:center`
  (centers content inside its own column).

Also use `top:0; bottom:0` on the column container. Pinning `top:20vh/bottom:12vh`
pushes the block down and makes it look bottom-heavy.

## 4. Cover/title slide: dead-center logo

For a single centered logo (slide 1), the body must span the full slide so the logo
centers on the true midpoint:
```css
#s1 .slide-body { inset: 0; }          /* NOT inset: 20vh … 12vh (asymmetric!) */
#s1 img.content { max-height: 324px; }
```
Asymmetric `inset` (bigger top than bottom) shifts the logo below center — verify
with `(imgTop+imgBottom)/2 - (secTop+secBottom)/2 == 0`.

## 5. Keep the CSS DRY — one source of truth per selector

The original file had **duplicate, conflicting rules** (e.g. `.l3 .cols` defined
three times with different gaps; `.l1 .slide-body` twice). Later rules silently
override earlier ones, so "the CSS says X" wasn't what rendered. When fixing:
- grep the selector first: `grep -n 'l3 .cols' style.css`
- collapse to a single block per selector.
- Prefer scoped `#sN` overrides for per-slide tweaks over piling global rules.

## 6. Text blocks in a column: left-align, don't center

A text block (agenda, notes) inside a column should be **left-aligned** and pinned
to the left edge of its zone — not center-aligned floating in the middle. Centered
text has ragged edges that read as "off" next to a left-aligned bullet list.
```css
#sN .col:last-child { align-items: flex-start; }   /* pin block to zone's left */
#sN .col:last-child p { text-align: left; margin: 0; }
```
Both columns then read as clean left-aligned blocks sitting in their own thirds.

## 7. Verify by measuring, not guessing

Don't eyeball screenshots alone — pull real geometry via CDP:
```js
const s = document.querySelector('.slides section.present');
const ul = s.querySelector('ul').getBoundingClientRect();
const av = s.querySelector('.avatar').getBoundingClientRect();
const qr = s.querySelectorAll('.col')[1].querySelectorAll('img')[1].getBoundingClientRect();
// gaps: before=ul.left, mid=av.left-ul.right, after=innerWidth-qr.right
```
And test responsiveness by resizing the window wide (`window.resizeTo(3440,1440)`)
and confirming the slide box letterboxes (stays ~16:9) instead of stretching.

## 8. Code slides (`<pre><code>` with highlight.js + fragments)

Lessons from building slide 14 ("I Gave Tools, It Became Self-Aware"). A code
slide is a full-width `<pre><code>` block where content reveals via Reveal
fragments. Several Reveal defaults will silently break it if you don't override.

### The #1 gotcha: Reveal caps `pre code` at `max-height: 400px`
Reveal's theme sets `.reveal pre code { max-height: 400px; overflow-y: auto }`.
Symptom: your code box renders half-height with a scrollbar, no matter what you
set on `pre`. The cap lives on **`code`, not `pre`** — so fixing `pre` does nothing.
Override it explicitly (needs `!important` to beat the theme):
```css
#sN code { max-height: none !important; }
```

### Let it scroll when it overflows — don't clip
Use `overflow-y: auto` (not `hidden`) on the code element. If content fits, no
scrollbar appears; if you later add lines and it overflows, a scrollbar shows
instead of silently clipping the bottom. Clipping hides the bug; scrolling surfaces it.
```css
#sN code { overflow-y: auto; overflow-x: hidden; }
```

### Fragments: group by *beat*, not by line
Don't make every line a fragment — that's tedious to click through and reads as
noise. Group by narrative beat. For a terminal transcript that's usually 3–4:
1. user prompt (often visible on load — drop `fragment` from its span)
2. the assistant's "let me check…" preamble
3. the tool call line
4. the **entire answer as one fragment** (all bullets together)

First beat visible on load = just omit `class="fragment"` from that span.

### Color-code by role, not just keywords
Give each conversational role its own color so the eye parses who-said-what:
```css
#sN code .user { color: #a89aa2; }   /* dim — the human question */
#sN code .tool { color: #40d880; }   /* green — the bash/tool call */
#sN code b     { color: #f0c040; }   /* gold — file paths / key terms */
```
Plain text stays the default body color. One accent per role, matching the design system.

### Sizing: fixed canvas height for the body, not `bottom`
An absolute body with `top`+`bottom` in px misbehaves because Reveal scales the
whole section (1080 → viewport), so the px offsets don't map cleanly and the box
can balloon past the footer. Pin `top` + explicit `height` instead:
```css
#sN .slide-body.code-body {
  position: absolute; left: 96px; right: 96px; top: 145px;
  height: 815px;                 /* leaves room below for the footer */
  display: flex; align-items: stretch; justify-content: center;
}
```

### Title: match the other slides (top-left), then clear it
A code slide often inherits a centered title from `.l2`. Force the standard
top-left treatment and leave a gap above the box:
```css
#sN > h2 { position: absolute; top: 76px; left: 96px; margin: 0; text-align: left; }
```
Then verify `pre.top - h2.bottom > 0` (no overlap).

### Verify fit by measuring, not eyeballing
With all fragments forced visible, confirm content fits the box (no scroll) and
the box clears both title and footer:
```js
const p = document.querySelector('#sN');
p.querySelectorAll('.fragment').forEach(f => f.classList.add('visible'));
const code = p.querySelector('code');
const pre  = p.querySelector('pre').getBoundingClientRect();
const foot = p.querySelector('.slide-footer').getBoundingClientRect();
// fits: code.scrollHeight <= code.clientHeight + 2
// footerGap: Math.round(foot.top - pre.bottom)   // want > 0
```
Note: `scrollHeight` reflects the *full* content even while fragments are hidden
(hidden spans still occupy layout space), so measure with everything shown.

## 9. Stale image cache — when the user says "wrong image" but the file is right

Symptom: you replaced an asset in `presentation-artifacts/`, the HTML points to
the correct filename, but the browser (Chrome, Firefox, or both) still shows the
old image. The user gets frustrated because from their side it looks like you
didn't update the file.

### Diagnose first — don't loop on reloads
Before touching the browser, confirm the pipeline end-to-end in one shot:
```bash
cd <project>
md5sum presentation-artifacts/<file>.png          # disk
md5sum deck/images/<file>.png                      # via symlink
# The deck is opened via file:// — no server needed:
#   file:///home/goglue/Documents/squid-os-mirego/deck/index.html
grep '<file>' deck/index.html                       # HTML src
```
If all three md5s match and the HTML src is correct, **the file is fine** — the
problem is 100% browser-side cache. Stop reloading; that won't help.

### Fix: cache-bust the HTML src
Browsers aggressively cache images by URL. A plain `location.reload()` often
re-serves the cached bytes. The reliable fix is to change the URL so the browser
treats it as a new resource:
```html
<!-- before -->
<img class="content" src="images/rigstack-components-bg.png" alt="">
<!-- after -->
<img class="content" src="images/rigstack-components-bg.png?v=2" alt="">
```
Bump `?v=N` each time you replace an asset. This forces every browser (Chrome,
Firefox, Safari) to fetch fresh bytes instead of serving from disk cache.

### Restarting the server does NOT clear browser cache
The deck is opened via `file:///` — no HTTP server involved. Browsers still cache
images by URL even for file:// loads, so the same cache-busting rules apply.
- Cache-busting query param (preferred — deterministic, works everywhere)
- DevTools → Network → "Disable cache" + hard reload (manual, per-browser)
- Clearing site data (nuclear, loses other state)

### When to use which
| Situation | Fix |
|-----------|-----|
| Replaced an asset, browser shows old image | Add `?v=N` to the `<img src>` |
| CSS changes not showing | Same — bump a `?v=N` on the stylesheet link, or hard-reload |
| JS changes not showing | Hard-reload (Ctrl+Shift+R) or bump `?v=N` on the script tag |
| Multiple assets changed at once | Bump `?v=N` on each affected `<img>` / `<link>` / `<script>` |

### Don't do
- ❌ Loop on `location.reload()` — if the first reload doesn't fix it, the next
  ten won't either. The cache is keyed by URL, not by reload count.
- ❌ Restart the HTTP server expecting it to clear browser cache — it can't.
- ❌ Tell the user "the file is correct, just refresh" without adding the
  cache-bust param — they've already refreshed and it didn't work.
