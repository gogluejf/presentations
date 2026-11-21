#!/usr/bin/env python3
"""Assets skill CLI — generate, modify, assign assets.

Usage:
  assets.py list [--talk DIR]
  assets.py assign --slide N --asset "name.png"
  assets.py resize --file "assets/x.png" --width 1920
  assets.py modify seamless-bg --file "assets/x.png" [--output "assets/x-bg.png"]
  assets.py generate --type qr|diagram|screenshot --data "..." [--style squid-os]
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent / "engine" / "lib"))
import talk_json as tj


def cmd_list(args):
    assets_dir = Path(args.talk) / "assets"
    if not assets_dir.exists():
        print("No assets directory")
        return
    files = sorted(assets_dir.rglob("*"))
    files = [f for f in files if f.is_file()]
    for f in files:
        rel = f.relative_to(assets_dir)
        size = f.stat().st_size
        print(f"  {str(rel):<50} {size:>10,} bytes")
    print(f"\n{len(files)} files")


def cmd_assign(args):
    data = tj.load(args.talk)
    tj.assign_asset(data, args.slide, args.asset)
    tj.save(args.talk, data)
    print(f"Assigned '{args.asset}' to slide {args.slide}")


def cmd_resize(args):
    """Resize an image using ImageMagick."""
    f = Path(args.talk) / args.file
    if not f.exists():
        print(f"Not found: {f}", file=sys.stderr)
        sys.exit(1)
    out = f.with_name(f.stem + "-resized" + f.suffix)
    cmd = ["convert", str(f), "-resize", f"{args.width}x", str(out)]
    subprocess.run(cmd, check=True)
    print(f"Resized → {out}")


def cmd_modify(args):
    """Modify an asset. Sub-command: seamless-bg (elliptical alpha gradient)."""
    if args.modify_cmd == "seamless-bg":
        _seamless_bg(args)
    else:
        print(f"Unknown modify command: {args.modify_cmd}", file=sys.stderr)
        sys.exit(1)


def _seamless_bg(args):
    """Apply elliptical alpha gradient (the techniques.md recipe)."""
    from PIL import Image, ImageDraw, ImageFilter
    import numpy as np

    inp = Path(args.talk) / args.file
    if not inp.exists():
        print(f"Not found: {inp}", file=sys.stderr)
        sys.exit(1)

    out = Path(args.talk) / (args.output or (inp.stem + "-bg" + inp.suffix))

    img = Image.open(inp).convert("RGBA")
    w, h = img.size

    # Pad with sampled background
    pad = 80
    bg_color = img.getpixel((5, 5))[:3]
    padded = Image.new("RGB", (w, h + 2 * pad), bg_color)
    padded.paste(img, (0, pad))
    pw, ph = padded.size

    # Build elliptical alpha mask
    mask = Image.new("L", (pw, ph), 0)
    draw = ImageDraw.Draw(mask)
    margin_x = int(pw * 0.06)
    margin_y = int(ph * 0.12)
    draw.ellipse([margin_x, margin_y, pw - margin_x, ph - margin_y], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(radius=70))

    # Normalize
    arr = np.array(mask, dtype=np.float32)
    arr[arr < 20] = 0
    arr[arr > 170] = 255
    mask = Image.fromarray(arr.astype(np.uint8))

    # Protect content from fading
    padded_arr = np.array(padded)
    bg_arr = np.array(bg_color)
    diff = np.abs(padded_arr.astype(int) - bg_arr.astype(int)).max(axis=2)
    content_mask = (diff > 30).astype(np.uint8) * 255
    content_img = Image.fromarray(content_mask)
    content_img = content_img.filter(ImageFilter.MaxFilter(7))
    content_arr = np.array(content_img)

    # Final alpha = max(elliptical, content)
    final_alpha = np.maximum(np.array(mask), content_arr)

    # Compose RGBA
    result = padded.convert("RGBA")
    result.putalpha(Image.fromarray(final_alpha))

    # Crop padding
    result = result.crop((0, pad, pw, pad + h))
    result.save(out)
    print(f"Seamless BG → {out}")


def cmd_generate(args):
    """Generate an asset. Type: qr (uses qr-code skill pattern)."""
    if args.type == "qr":
        qr_script = Path.home() / ".config/squid-os/skills/qr-code/scripts/generate_qr.sh"
        styles_dir = Path.home() / ".config/squid-os/skills/qr-code/assets/styles"
        out_dir = Path(args.talk) / "assets"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_name = Path(args.data).stem + ".png" if "/" in args.data else "qr.png"
        out_path = out_dir / out_name
        cmd = [
            "bash", str(qr_script),
            "--data", args.data,
            "--style", str(styles_dir / f"{args.style}.yaml"),
            "--label", args.label or "",
            "--output", str(out_path),
        ]
        subprocess.run(cmd, check=True)
        print(f"QR generated → {out_path}")
    else:
        print(f"Generate type '{args.type}' not yet implemented. "
              f"Use the AI agent directly for diagrams/screenshots.", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Assets skill CLI")
    parser.add_argument("--talk", required=True)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list")

    p = sub.add_parser("assign")
    p.add_argument("--slide", type=int, required=True)
    p.add_argument("--asset", required=True)

    p = sub.add_parser("resize")
    p.add_argument("--file", required=True)
    p.add_argument("--width", type=int, required=True)

    p = sub.add_parser("modify")
    p.add_argument("modify_cmd", choices=["seamless-bg"])
    p.add_argument("--file", required=True)
    p.add_argument("--output", default=None)

    p = sub.add_parser("generate")
    p.add_argument("--type", choices=["qr", "diagram", "screenshot"], required=True)
    p.add_argument("--data", required=True)
    p.add_argument("--style", default="squid-os")
    p.add_argument("--label", default=None)

    args = parser.parse_args()
    {"list": cmd_list, "assign": cmd_assign, "resize": cmd_resize,
     "modify": cmd_modify, "generate": cmd_generate}[args.cmd](args)


if __name__ == "__main__":
    main()
