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


_KINDS = ("reference", "data", "notes")


def _ref_filename(asset_id, kind, ext):
    """Deterministic name for a provided context file: <asset-id>-<kind><ext>.

    If the deterministic name is already taken by a DIFFERENT file, append a
    -2, -3... suffix so distinct references never overwrite each other."""
    base = f"{asset_id}-{kind}"
    candidate = f"{base}{ext}"
    n = 2
    while Path(candidate).exists():
        candidate = f"{base}-{n}{ext}"
        n += 1
    return candidate


def _record_ref(data, asset_id, rel_name):
    """Link a draft/data file to its asset in the registry (single source of truth)."""
    data.setdefault("assets", {}).setdefault(asset_id, {})["refs"] = \
        list(dict.fromkeys((data["assets"][asset_id].get("refs") or []) + [rel_name]))


def cmd_provide_file(args):
    src = Path(args.src).expanduser().resolve()
    if not src.exists():
        print(f"error: source file not found: {src}", file=sys.stderr)
        sys.exit(1)

    data = tj.load(args.talk)
    dest_dir = _data_dir(args.talk)
    dest_dir.mkdir(parents=True, exist_ok=True)

    if args.for_asset:
        # Deterministic naming + registry link: <asset-id>-<kind>.<ext>
        if args.for_asset not in data.get("assets", {}):
            print(f"error: asset '{args.for_asset}' is not registered. Register it first.",
                  file=sys.stderr)
            sys.exit(1)
        kind = args.kind or "reference"
        if kind not in _KINDS:
            print(f"error: --kind must be one of {', '.join(_KINDS)}", file=sys.stderr)
            sys.exit(1)
        name = args.name or _ref_filename(args.for_asset, kind, src.suffix.lower())
        dest = dest_dir / name
        shutil.copy2(src, dest)
        _record_ref(data, args.for_asset, f"draft/data/{name}")
        tj.validate(data)
        tj.save(args.talk, data)
        print(f"Provided: {dest} ({dest.stat().st_size} bytes) → linked to asset '{args.for_asset}'")
    else:
        name = args.name or src.name
        dest = dest_dir / name
        shutil.copy2(src, dest)
        print(f"Provided: {dest} ({dest.stat().st_size} bytes)")
        print("Not linked to an asset. Use --for <asset-id> to attach it to a specific asset.")
    print("The AI inspects provided data before generating — it feeds ai-image uploads, svg/screenshot context, and qr targets.")


def cmd_provide_text(args):
    data = tj.load(args.talk)
    dest_dir = _data_dir(args.talk)
    dest_dir.mkdir(parents=True, exist_ok=True)

    if args.for_asset:
        if args.for_asset not in data.get("assets", {}):
            print(f"error: asset '{args.for_asset}' is not registered. Register it first.",
                  file=sys.stderr)
            sys.exit(1)
        kind = args.kind or "notes"
        if kind not in _KINDS:
            print(f"error: --kind must be one of {', '.join(_KINDS)}", file=sys.stderr)
            sys.exit(1)
        stem = args.name or _ref_filename(args.for_asset, kind, "")
        dest = dest_dir / f"{stem}.txt"
        dest.write_text(args.text.rstrip() + "\n")
        _record_ref(data, args.for_asset, f"draft/data/{dest.name}")
        tj.validate(data)
        tj.save(args.talk, data)
        print(f"Provided: {dest} → linked to asset '{args.for_asset}'")
    else:
        dest = dest_dir / f"{args.name}.txt"
        dest.write_text(args.text.rstrip() + "\n")
        print(f"Provided: {dest}")
        print("Not linked to an asset. Use --for <asset-id> to attach it to a specific asset.")


def cmd_list_data(args):
    d = _data_dir(args.talk)
    if not d.exists():
        print("No provided data yet. Use provide-file / provide-text.")
        return
    files = sorted(f for f in d.iterdir() if f.is_file())
    if not files:
        print("No provided data yet. Use provide-file / provide-text.")
        return

    data = tj.load(args.talk)
    # Map file → asset from the registry (source of truth), fallback to name prefix.
    file_to_asset = {}
    for asset_id, asset in data.get("assets", {}).items():
        for ref in asset.get("refs") or []:
            file_to_asset[Path(ref).name] = asset_id

    linked, unlinked = [], []
    for f in files:
        size = f.stat().st_size
        owner = file_to_asset.get(f.name)
        if owner:
            linked.append((owner, f.name, size))
        else:
            prefix = f.name.split("-")[0] + "-" + f.name.split("-")[1] if f.name.count("-") >= 1 else None
            guess = prefix if prefix in data.get("assets", {}) else None
            if guess:
                linked.append((guess, f.name, size))
            else:
                unlinked.append((f.name, size))

    if linked:
        print("Linked to assets:")
        by_asset = {}
        for owner, name, size in linked:
            by_asset.setdefault(owner, []).append((name, size))
        for owner in sorted(by_asset):
            print(f"  [{owner}]")
            for name, size in by_asset[owner]:
                print(f"    {name:<40} {size} bytes")
    if unlinked:
        print("Unlinked (general context):")
        for name, size in unlinked:
            print(f"  {name:<40} {size} bytes")


def _slide_bg_colors(talk_dir, variant="A"):
    """Read the slide bg gradient colors for a variant from the built CSS.

    Falls back to variant A defaults if the deck hasn't been built yet.
    """
    import re
    css = Path(talk_dir) / "deck" / "css" / "style.css"
    defaults = {"A": ("#231924", "#251b26"), "B": ("#1e1420", "#231924"),
                "C": ("#251b26", "#2a1f28")}
    if not css.exists():
        return defaults.get(variant, defaults["A"])
    text = css.read_text()
    top = re.search(rf"--bg-{variant.lower()}-top:\s*(#[0-9a-fA-F]{{6}})", text)
    bot = re.search(rf"--bg-{variant.lower()}-bot:\s*(#[0-9a-fA-F]{{6}})", text)
    return ((top.group(1) if top else defaults[variant][0]),
            (bot.group(1) if bot else defaults[variant][1]))


def cmd_edit(args):
    data = tj.load(args.talk)
    if "assets" not in data or args.id not in data["assets"]:
        print(f"error: asset '{args.id}' not found", file=sys.stderr)
        sys.exit(1)
    asset = data["assets"][args.id]
    talk_dir = Path(args.talk)
    src = talk_dir / asset["file"]
    if not src.exists():
        print(f"error: asset file missing on disk: {src}", file=sys.stderr)
        sys.exit(1)

    if args.method == "bg-match":
        # Determine the slide bg variant: explicit flag, else the first slide
        # that uses this asset, else A.
        variant = args.bg_variant
        if not variant:
            variant = "A"
            for s in data["slides"]:
                content = json.dumps(s.get("content", {}))
                if args.id in content:
                    variant = s.get("bg", "A")
                    break
        top, bot = _slide_bg_colors(talk_dir, variant)
        script = Path(__file__).resolve().parent / "bg_match.py"
        cmd = [sys.executable, str(script), str(src), str(src),
               "--top", top, "--bot", bot]
        if args.lo is not None:
            cmd += ["--lo", str(args.lo)]
        if args.hi is not None:
            cmd += ["--hi", str(args.hi)]
        if args.feather is not None:
            cmd += ["--feather", str(args.feather)]
        result = subprocess.run(cmd, text=True)
        sys.exit(result.returncode)

    elif args.method == "gradient":
        print("gradient-seamless is a manual recipe — see references/gradient-seamless.md.")
        print(f"Input: {src}")
        return

    print(f"error: unknown edit method '{args.method}'", file=sys.stderr)
    sys.exit(1)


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

    p = sub.add_parser("edit", help="Post-process an asset's image (bg-match, gradient)")
    p.add_argument("--id", required=True, help="Asset ID")
    p.add_argument("--method", required=True, choices=["bg-match", "gradient"],
                   help="bg-match = recolor bg to exact slide gradient; gradient = seamless recipe (manual)")
    p.add_argument("--bg-variant", choices=["A", "B", "C"], default=None,
                   help="Slide bg variant (default: auto from the slide using this asset, else A)")
    p.add_argument("--lo", type=float, default=None, help="bg-match: dist below = background (default 25)")
    p.add_argument("--hi", type=float, default=None, help="bg-match: dist above = content (default 60)")
    p.add_argument("--feather", type=float, default=None, help="bg-match: seam blur radius (default 3)")

    p = sub.add_parser("provide-file", help="Copy a file into draft/data/ (generation context)")
    p.add_argument("--src", required=True, help="Source file path")
    p.add_argument("--for", dest="for_asset", default=None, metavar="ASSET-ID",
                   help="Link to a registered asset; names the file <asset-id>-<kind>.<ext>")
    p.add_argument("--kind", choices=list(_KINDS), default=None,
                   help="Context kind with --for (default: reference for files, notes for text)")
    p.add_argument("--name", default=None, help="Override the destination filename")

    p = sub.add_parser("provide-text", help="Save provided text as draft/data/<name>.txt")
    p.add_argument("--name", default=None, help="File stem (default: derived from --for + kind)")
    p.add_argument("--for", dest="for_asset", default=None, metavar="ASSET-ID",
                   help="Link to a registered asset; names the file <asset-id>-<kind>.txt")
    p.add_argument("--kind", choices=list(_KINDS), default=None,
                   help="Context kind with --for (default: notes)")
    p.add_argument("--text", required=True, help="The text content")

    sub.add_parser("list-data", help="List provided context in draft/data/")

    args = parser.parse_args()
    {"list": cmd_list, "register": cmd_register, "set-prompt": cmd_set_prompt,
     "generate": cmd_generate, "remove": cmd_remove, "edit": cmd_edit,
     "provide-file": cmd_provide_file, "provide-text": cmd_provide_text,
     "list-data": cmd_list_data}[args.cmd](args)


if __name__ == "__main__":
    main()
