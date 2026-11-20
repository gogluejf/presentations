# GenAI Mirego — Slide Deck Design System

## Philosophy
Minimalist. Clean. Apple-style. One idea per slide. Let images breathe.
No clutter, no borders on text, no decorative elements beyond the mark + number.

---

## Canvas
- **Aspect ratio:** 16:9 (1920×1080)
- **Safe area:** 80px padding all sides

---

## Background
Subtle vertical gradient, always preserved behind content.

| Variant | Gradient | Use |
|---------|----------|-----|
| A (default) | `#231924` → `#251B26` | Most slides |
| B (section break) | `#1E1420` → `#231924` | Slides 3, 9, 17, 21, 42 |
| C (demo/closing) | `#251B26` → `#2A1F28` | Slides 1, 43 |

No texture, no pattern. Pure gradient.

---

## Typography

| Role | Font | Size | Weight | Color |
|------|------|------|--------|-------|
| Title | Segoe UI / system-ui | 44–52px | 700 | `#f4e8e0` |
| Subtitle | Segoe UI / system-ui | 24–28px | 400 | `#a89aa2` |
| Body / bullets | Segoe UI / system-ui | 22–26px | 400 | `#f4e8e0` |
| Kicker / label | ui-monospace | 14px | 600, uppercase, tracking 2px | `#f08912` |
| Code / tool names | ui-monospace | 20–22px | 400 | `#f0c040` |

Line-height: 1.5 for body, 1.2 for titles.
Max title width: 80% of canvas. Center or left-align depending on layout.

---

## Accent Colors

| Token | Hex | Use |
|-------|-----|-----|
| Gold | `#f0c040` | Highlights, key terms, code |
| Orange | `#f08912` | Kickers, demo arrow, emphasis |
| Green | `#40d880` | Success / "built" states |
| Red | `#e04050` | Dangers, "myth" strikethrough |
| Dim | `#a89aa2` | Secondary text, captions |

Use accents sparingly. One accent per slide max.

---

## Slide Layouts

### L1 — Title + Image (most common)
```
┌──────────────────────────────────────────────┐
│                                              │
│   TITLE (top-left or center)                 │
│                                              │
│            [ IMAGE ]                         │
│         (max 60% height)                     │
│                                              │
│                              [▶]  🦑  05    │
└──────────────────────────────────────────────┘
```

### L2 — Text Only (Apple style)
```
┌──────────────────────────────────────────────┐
│                                              │
│                                              │
│              TITLE                           │
│           (centered)                          │
│                                              │
│              subtitle / body                 │
│              (centered, max 60% width)       │
│                                              │
│                                              │
│                              [▶]  🦑  03    │
└──────────────────────────────────────────────┘
```

### L3 — Two Column (text + image)
```
┌──────────────────────────────────────────────┐
│                                              │
│   TEXT / BULLETS        │     [ IMAGE ]      │
│   (left 45%)            │     (right 45%)    │
│                         │                    │
│                              [▶]  🦑  18    │
└──────────────────────────────────────────────┘
```

### L4 — Full-bleed Image
```
┌──────────────────────────────────────────────┐
│                                              │
│              [ IMAGE FILLING SLIDE ]         │
│                                              │
│   TITLE (bottom-left, over image)            │
│                              [▶]  🦑  10    │
└──────────────────────────────────────────────┘
```

---

## Persistent Elements (every slide)

Bottom-right corner, 40px from edges:

```
[▶]  🦑  42
```

| Element | Spec |
|---------|------|
| Play arrow `▶` | 20px, `#f08912`, only when slide has a demo. Hidden otherwise. |
| Squid mark | 24px, `#f0c040` at 70% opacity |
| Slide number | 16px, `#a89aa2`, monospace |

Spacing between elements: 12px. Aligned to baseline.

---

## Image Treatment
- No borders, no shadows, no rounded corners on content images
- Max image height: 65% of canvas (L1), 100% (L4)
- Images centered in their column/area
- If image has its own background, it blends naturally (dark theme matches)

---

## Demo Slides
When a slide has a live demo:
- Play arrow appears (orange `#f08912`)
- Optional: small kicker above title: `LIVE DEMO` in orange, 14px mono, uppercase
- The slide stays visible while you switch to the demo window
- After demo, click back to slide (no transition needed)

---

## Section Break Slides (3, 9, 17, 21, 42)
- Background variant B (darker)
- Single word/phrase, large (64px), centered
- No other content
- Example: "Down the AI Rabbit Hole"

---

## What NOT to Do
- No drop shadows on text
- No gradients on text
- No more than 2 colors per slide (bg + one accent)
- No bullet points with icons (use plain `—` or `·`)
- No animations/transitions between slides (instant cut)
- No stock photos, no clip art
- No tables unless data is the point (slide 27)
