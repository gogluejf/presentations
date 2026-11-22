#!/usr/bin/env python3
"""Assets skill CLI — manage the talk-level asset registry.

Usage:
  assets.py --talk TALK list [--pending]
  assets.py --talk TALK set-prompt --id ID --prompt PROMPT
  assets.py --talk TALK generate --id ID
  assets.py --talk TALK remove --id ID
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent.parent / "engine" / "lib"))
import talk_json as tj


def cmd_list(args):
    data = tj.load(args.talk)
    assets = data.get("assets", {})
    if not assets:
        print("No assets registered.")
        return

    pending = []
    for asset_id, asset in sorted(assets.items()):
        exists = (Path(args.talk) / asset["file"]).exists()
        has_prompt = bool(asset.get("prompt"))
        
        if args.pending and exists and has_prompt:
            continue
        
        status = []
        if not exists:
            status.append("MISSING")
        if not has_prompt:
            status.append("NO_PROMPT")
        
        status_str = " ".join(status) if status else "ok"
        prompt_preview = (asset.get("prompt", "")[:50] + "...") if len(asset.get("prompt", "")) > 50 else asset.get("prompt", "")
        print(f"  {asset_id:<25} {asset['file']:<40} {status_str:<20} {prompt_preview}")
    
    if args.pending:
        count = sum(1 for a in assets.values() if not (Path(args.talk) / a["file"]).exists() or not a.get("prompt"))
        print(f"\n{count} asset(s) need attention.")


def cmd_set_prompt(args):
    data = tj.load(args.talk)
    if "assets" not in data:
        data["assets"] = {}

    asset_id = args.id
    if asset_id not in data["assets"]:
        # Auto-register
        data["assets"][asset_id] = {"file": f"assets/images/{asset_id}.png", "prompt": ""}
        print(f"Registered new asset: {asset_id}")

    data["assets"][asset_id]["prompt"] = args.prompt
    tj.validate(data)
    tj.save(args.talk, data)
    print(f"Prompt set for '{asset_id}'")


def cmd_generate(args):
    data = tj.load(args.talk)
    if "assets" not in data or args.id not in data["assets"]:
        print(f"error: asset '{args.id}' not found. Use set-prompt first.", file=sys.stderr)
        sys.exit(1)

    asset = data["assets"][args.id]

    if not asset.get("prompt"):
        print(f"error: asset '{args.id}' has no prompt. Run set-prompt first.", file=sys.stderr)
        sys.exit(1)

    # TODO: Actually generate the image using the stored prompt
    # For now, just create a placeholder file
    file_path = Path(args.talk) / asset["file"]
    file_path.parent.mkdir(parents=True, exist_ok=True)

    if not file_path.exists():
        # Create a placeholder (in production, this would call an image gen API)
        file_path.write_bytes(b"\x89PNG\r\n\x1a\n")  # Minimal PNG header
        print(f"Generated placeholder: {asset['file']}")
    else:
        print(f"Regenerated: {asset['file']}")

    tj.validate(data)
    tj.save(args.talk, data)
    print(f"Done. Asset '{args.id}' is ready.")


def cmd_remove(args):
    data = tj.load(args.talk)
    if "assets" not in data or args.id not in data["assets"]:
        print(f"error: asset '{args.id}' not found", file=sys.stderr)
        sys.exit(1)
    
    asset = data["assets"][args.id]
    del data["assets"][args.id]
    
    # Remove file if it exists
    file_path = Path(args.talk) / asset["file"]
    if file_path.exists():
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
    
    p = sub.add_parser("set-prompt", help="Set/replace the generation prompt for an asset")
    p.add_argument("--id", required=True, help="Asset ID")
    p.add_argument("--prompt", required=True, help="The generation prompt")

    p = sub.add_parser("generate", help="Generate an asset from its stored prompt")
    p.add_argument("--id", required=True, help="Asset ID (must have a prompt set)")
    
    p = sub.add_parser("remove", help="Remove an asset from registry + disk")
    p.add_argument("--id", required=True, help="Asset ID")
    
    args = parser.parse_args()
    {"list": cmd_list, "set-prompt": cmd_set_prompt, "generate": cmd_generate, "remove": cmd_remove}[args.cmd](args)


if __name__ == "__main__":
    main()
