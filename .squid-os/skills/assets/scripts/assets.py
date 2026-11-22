#!/usr/bin/env python3
"""Assets skill CLI — manage the talk-level asset registry.

An asset is registered with a TYPE that determines how it's produced:
  qr         → invoke @skill:qr-code (brand QR codes)
  svg        → hand-built SVG from the design system (diagrams, schematics)
  screenshot → rich HTML widget captured via browser (complex data-viz)
  ai-image   → AI generation via image_gen.py (art, icons, charts)
  provided   → user-supplied file (photos, avatars, external art)

The CLI owns the REGISTRY (talk.json assets map). Actual production happens
per-type: qr-code skill / SVG written by the AI / screenshot tooling /
image_gen.py. `generate` routes to the right backend where one exists as a
script; for AI-driven types it prints the exact procedure for the AI to follow
(see SKILL.md + references/generate.md).

Provided context (source material for generation) lives in <talk>/draft/data/
— a PRIVATE working folder, never shipped to the deck. Text is saved as .txt
files, other files are copied as-is. Generation backends consume it:
ai-image uploads relevant files + weaves text into the prompt; svg/screenshot
read it before building; qr reads URLs from it.

Usage:
  assets.py --talk TALK list [--pending]
  assets.py --talk TALK register --id ID --type TYPE [--file PATH] [--bg alpha|theme]
  assets.py --talk TALK set-prompt --id ID --prompt PROMPT
  assets.py --talk TALK generate --id ID
  assets.py --talk TALK remove --id ID
  assets.py --talk TALK provide-file --src PATH [--name NAME]
  assets.py --talk TALK provide-text --name NAME --text TEXT
  assets.py --talk TALK list-data
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent.parent / "engine" / "lib"))
import talk_json as tj

TYPES = ["qr", "svg", "screenshot", "ai-image", "provided"]


def _get(data, asset_id):
    if "assets" not in data or asset_id not in data["assets"]:
        print(f"error: asset '{asset_id}' not found. Register it first.", file=sys.stderr)
        sys.exit(1)
    return data["assets"][asset_id]


def cmd_list(args):
    data = tj.load(args.talk)
    assets = data.get("assets", {})
    if not assets:
        print("No assets registered.")
        return

    for asset_id, asset in sorted(assets.items()):
        exists = (Path(args.talk) / asset["file"]).exists()
        has_prompt = bool(asset.get("prompt"))
        atype = asset.get("type", "?")

        needs_prompt = atype == "ai-image"
        status = []
        if not exists:
            status.append("MISSING")
        if needs_prompt and not has_prompt:
            status.append("NO_PROMPT")

        if args.pending and not status:
            continue

        status_str = " ".join(status) if status else "ok"
        prompt_preview = ""
        if has_prompt:
            prompt_preview = (asset["prompt"][:50] + "...") if len(asset["prompt"]) > 50 else asset["prompt"]
        print(f"  {asset_id:<28} [{atype:<10}] {asset['file']:<44} {status_str:<16} {prompt_preview}")

    if args.pending:
        n = sum(1 for a in assets.values()
                if not (Path(args.talk) / a["file"]).exists()
                or (a.get("type") == "ai-image" and not a.get("prompt")))
        print(f"\n{n} asset(s) need attention.")


def cmd_register(args):
    data = tj.load(args.talk)
    if "assets" not in data:
        data["assets"] = {}

    if args.id in data["assets"]:
        print(f"error: asset '{args.id}' already registered.", file=sys.stderr)
        sys.exit(1)

    entry = {
        "file": args.file or f"assets/images/{args.id}.png",
        "type": args.type,
    }
    if args.bg:
        entry["bg"] = args.bg
    if args.type == "ai-image":
        entry.setdefault("prompt", "")

    data["assets"][args.id] = entry
    tj.validate(data)
    tj.save(args.talk, data)
    print(f"Registered asset '{args.id}' [{args.type}] → {entry['file']}")


def cmd_set_prompt(args):
    data = tj.load(args.talk)
    asset = _get(data, args.id)

    if asset.get("type") != "ai-image":
        print(f"note: asset '{args.id}' is type '{asset.get('type')}' — prompts only apply to ai-image. Storing anyway.")

    asset["prompt"] = args.prompt
    tj.validate(data)
    tj.save(args.talk, data)
    print(f"Prompt set for '{args.id}'")


def cmd_generate(args):
    data = tj.load(args.talk)
    asset = _get(data, args.id)
    atype = asset.get("type")
    talk_dir = Path(args.talk)
    file_path = talk_dir / asset["file"]

    if atype == "provided":
        if file_path.exists():
            print(f"'{args.id}' is user-provided and present. Nothing to generate.")
        else:
            print(f"error: provided asset missing on disk: {asset['file']}", file=sys.stderr)
            sys.exit(1)
        return

    if atype == "ai-image":
        if not asset.get("prompt"):
            print(f"error: asset '{args.id}' has no prompt. Run set-prompt first.", file=sys.stderr)
            sys.exit(1)
        # Route to the copied sprite-gen plumbing
        gen = Path(__file__).resolve().parent / "image_gen.py"
        if not gen.exists():
            print(f"error: {gen.name} not found next to this script.", file=sys.stderr)
            sys.exit(1)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        refs = [str(p) for p in sorted((Path(__file__).resolve().parent.parent / "references" / "images").glob("*"))
                if p.suffix.lower() in (".png", ".jpg", ".jpeg")]
        cmd = [sys.executable, str(gen), "--output", str(file_path), "--prompt", asset["prompt"]]
        for r in refs:
            cmd += ["--ref", r]
        result = subprocess.run(cmd, text=True)
        sys.exit(result.returncode)

    if atype == "qr":
        print(f"QR assets are generated by invoking @skill:qr-code, then saving to {asset['file']}.")
        print("The CLI does not wrap qr-code — the AI runs the skill directly.")
        return

    if atype == "svg":
        print(f"SVG assets are hand-built from the design system (see references/generate.md), saved to {asset['file']}.")
        return

    if atype == "screenshot":
        print(f"Screenshot assets: build the HTML widget, render it, capture via browser, save to {asset['file']}.")
        return

    print(f"error: unknown asset type '{atype}'", file=sys.stderr)
    sys.exit(1)


def _data_dir(talk):
    return Path(talk) / "draft" / "data"


def cmd_provide_file(args):
    src = Path(args.src).expanduser().resolve()
    if not src.exists():
        print(f"error: source file not found: {src}", file=sys.stderr)
        sys.exit(1)
    name = args.name or src.name
    dest_dir = _data_dir(args.talk)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / name
    shutil.copy2(src, dest)
    print(f"Provided: {dest} ({dest.stat().st_size} bytes)")
    print("The AI inspects provided data before generating — it feeds ai-image uploads, svg/screenshot context, and qr targets.")


def cmd_provide_text(args):
    dest_dir = _data_dir(args.talk)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"{args.name}.txt"
    dest.write_text(args.text.rstrip() + "\n")
    print(f"Provided: {dest}")


def cmd_list_data(args):
    d = _data_dir(args.talk)
    if not d.exists():
        print("No provided data yet. Use provide-file / provide-text.")
        return
    files = sorted(d.iterdir())
    if not files:
        print("No provided data yet. Use provide-file / provide-text.")
        return
    for f in files:
        if f.is_file():
            print(f"  {f.name:<40} {f.stat().st_size} bytes")


def cmd_remove(args):
    data = tj.load(args.talk)
    if "assets" not in data or args.id not in data["assets"]:
        print(f"error: asset '{args.id}' not found", file=sys.stderr)
        sys.exit(1)

    asset = data["assets"][args.id]
    del data["assets"][args.id]

    file_path = Path(args.talk) / asset["file"]
    if file_path.exists() and args.purge:
        file_path.unlink()
        print(f"Removed file: {asset['file']}")

    tj.validate(data)
    tj.save(args.talk, data)
    print(f"Removed asset: {args.id}")


def main():
    parser = argparse.ArgumentParser(description="Assets skill CLI")
    parser.add_argument("--talk", required=True)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("list", help="List all assets")
    p.add_argument("--pending", action="store_true", help="Only show assets needing attention")

    p = sub.add_parser("register", help="Register a new asset with a type")
    p.add_argument("--id", required=True, help="Asset ID (convention: <first-slide-id>-<name>)")
    p.add_argument("--type", required=True, choices=TYPES, help="Production backend")
    p.add_argument("--file", default=None, help="File path relative to talk dir (default: assets/images/<id>.png)")
    p.add_argument("--bg", choices=["alpha", "theme"], default=None, help="Background handling")

    p = sub.add_parser("set-prompt", help="Set/replace the generation prompt (ai-image)")
    p.add_argument("--id", required=True, help="Asset ID")
    p.add_argument("--prompt", required=True, help="The generation prompt")

    p = sub.add_parser("generate", help="Produce the asset via its type's backend")
    p.add_argument("--id", required=True, help="Asset ID")

    p = sub.add_parser("remove", help="Remove an asset from registry")
    p.add_argument("--id", required=True, help="Asset ID")
    p.add_argument("--purge", action="store_true", help="Also delete the file on disk")

    p = sub.add_parser("provide-file", help="Copy a file into draft/data/ (generation context)")
    p.add_argument("--src", required=True, help="Source file path")
    p.add_argument("--name", default=None, help="Name inside draft/data/ (default: source name)")

    p = sub.add_parser("provide-text", help="Save provided text as draft/data/<name>.txt")
    p.add_argument("--name", required=True, help="File stem (e.g. brand-context)")
    p.add_argument("--text", required=True, help="The text content")

    sub.add_parser("list-data", help="List provided context in draft/data/")

    args = parser.parse_args()
    {"list": cmd_list, "register": cmd_register, "set-prompt": cmd_set_prompt,
     "generate": cmd_generate, "remove": cmd_remove,
     "provide-file": cmd_provide_file, "provide-text": cmd_provide_text,
     "list-data": cmd_list_data}[args.cmd](args)


if __name__ == "__main__":
    main()
