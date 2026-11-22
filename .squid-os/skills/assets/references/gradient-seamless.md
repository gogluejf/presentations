# Gradient Seamless Graph Integration

*2026-09-04*

**Goal:** Take a multi-row graphic, slice it into individual rows, and apply an elliptical alpha gradient so each row blends seamlessly into any presentation background — no hard edges, no clashing backgrounds. Content stays fully opaque; only empty background fades.

### Process

1. **Inspect the source image.** Use vision to understand: how many rows/sections, what's in each, where the natural boundaries are. Don't assume equal thirds.

2. **Detect split points programmatically.** Scan horizontal brightness profiles (mean pixel value per row). Find local minima between content sections — those are the natural gaps. Verify visually that the cut is clean (nothing clipped top/bottom).

3. **Slice at detected boundaries.** Crop each row. Inspect each slice to confirm nothing is cut off.

4. **Pad generously.** Sample the background color from a corner. Pad top and bottom with 80px+ of that background color. More padding = more room for the gradient to breathe before hitting the edge.

5. **Build the elliptical alpha mask.**
   - Draw a filled ellipse inset from the edges (~6% horizontal, ~12% vertical margin)
   - Gaussian blur it (radius ~70) for smooth falloff
   - Normalize: values below ~20 → 0, above ~170 → 255

6. **Protect content from fading.** This is the critical step:
   - Detect content pixels: any pixel differing from background by >30 (max channel diff)
   - Dilate the content mask (MaxFilter 7) so edges of icons/text stay opaque
   - Final alpha = `max(elliptical_mask, content_mask * 255)`
   - Where there's content → full opacity. Where it's empty background → elliptical fade.

7. **Inspect results.** Open each output. Check: content sharp and fully visible? Edges fading smoothly? No hard rectangular boundary? If content is fading, increase the dilate filter or lower the content threshold.

8. **Iterate if needed.** Adjust blur radius, margins, or padding based on visual inspection. The goal is "invisible" integration — you shouldn't be able to tell where the PNG ends.

### Python example

```python
from PIL import Image, ImageDraw, ImageFilter
import numpy as np

def seamless_row(input_path, output_path, pad=80):
    img = Image.open(input_path).convert("RGBA")
    w, h = img.size
    
    # Pad with sampled background
    bg_color = img.getpixel((5, 5))[:3]
    padded = Image.new("RGB", (w, h + 2*pad), bg_color)
    padded.paste(img, (0, pad))
    padded = padded.convert("RGBA")
    pw, ph = padded.size
    
    # Elliptical mask
    mask = Image.new("L", (pw, ph), 0)
    draw = ImageDraw.Draw(mask)
    mx, my = int(pw * 0.06), int(ph * 0.12)
    draw.ellipse([mx, my, pw - mx - 1, ph - my - 1], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(radius=70))
    
    mask_arr = np.array(mask).astype(np.float32)
    mask_arr = np.clip(((mask_arr - 20) / (170 - 20)) * 255, 0, 255)
    
    # Content protection
    rgb = np.array(padded.convert("RGB")).astype(np.float32)
    bg = np.array(bg_color, dtype=np.float32)
    diff = np.abs(rgb - bg).max(axis=2)
    content = (diff > 30).astype(np.uint8) * 255
    
    content_img = Image.fromarray(content, mode="L").filter(ImageFilter.MaxFilter(7))
    content_arr = np.array(content_img).astype(np.float32)
    
    # Combine: content stays opaque, background fades
    final_alpha = np.maximum(mask_arr, content_arr)
    
    r, g, b, _ = padded.split()
    padded = Image.merge("RGBA", (r, g, b, Image.fromarray(final_alpha.astype(np.uint8), "L")))
    padded.save(output_path)
```

### Key principles

- **Always inspect before and after.** Vision is your QA step. Never ship unvalidated.
- **Content protection is non-negotiable.** A fading icon looks broken.
- **Padding is not optional.** Without it the gradient has nowhere to live.
- **Tune per image.** Blur radius, margins, and thresholds may need adjustment for different contrast levels or content density.
- **The result should look like it was always part of the slide.** If you can see "where the PNG starts," it's not done.
