#!/usr/bin/env python3
"""Demos skill CLI — add demos, add prompts, test them.

Usage:
  demos.py add-demo --slide N --name "Demo name"
  demos.py add-prompt --slide N --demo I --text "verbatim prompt"
  demos.py show [--slide N]
  demos.py test --slide N [--demo I] [--prompt J]
"""

import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent.parent / "engine" / "lib"))
import talk_json as tj


def cmd_add_demo(args):
    data = tj.load(args.talk)
    demo = tj.add_demo(data, args.slide, args.name)
    tj.save(args.talk, data)
    idx = len(data["slides"][[i for i, s in enumerate(data["slides"]) if s["id"] == args.slide][0]].get("demos", [])) - 1
    print(f"Added demo '{args.name}' to slide {args.slide} (index {idx})")


def cmd_add_prompt(args):
    data = tj.load(args.talk)
    tj.add_prompt(data, args.slide, args.demo, args.text)
    tj.save(args.talk, data)
    print(f"Added prompt to slide {args.slide}, demo {args.demo}")


def cmd_show(args):
    data = tj.load(args.talk)
    slides = data["slides"]
    if args.slide:
        slides = [s for s in slides if s["id"] == args.slide]
    for s in slides:
        demos = s.get("demos", [])
        if not demos:
            continue
        print(f"--- Slide {s['id']}: {s.get('title', '')} ---")
        for i, d in enumerate(demos):
            print(f"  demo {i}: {d['name']}")
            for j, p in enumerate(d["prompts"]):
                print(f"    prompt {j+1}: {p[:80]}{'...' if len(p) > 80 else ''}")
        print()


def cmd_test(args):
    """Execute a demo prompt and report the result.

    This is the 'test' verb: fire the prompt, watch what happens.
    For AI prompts: prints the prompt for manual execution or pipes to an agent.
    For terminal commands: executes them.
    For browser actions: opens the URL.
    """
    data = tj.load(args.talk)
    slide = tj.get_slide(data, args.slide)
    demos = slide.get("demos", [])

    if args.demo is not None:
        if args.demo < 0 or args.demo >= len(demos):
            print(f"Demo index {args.demo} out of range (0..{len(demos)-1})", file=sys.stderr)
            sys.exit(1)
        target_demos = [demos[args.demo]]
        start_idx = args.demo
    else:
        target_demos = demos
        start_idx = 0

    for di, demo in enumerate(target_demos):
        print(f"\n=== Demo: {demo['name']} ===")
        prompts = demo["prompts"]
        if not prompts:
            print("  (manual beat — no prompts)")
            continue
        for pi, prompt in enumerate(prompts):
            if args.prompt is not None and pi != args.prompt:
                continue
            print(f"\n  Prompt {pi+1}: {prompt}")
            # Execution logic based on prompt content:
            if prompt.startswith("open a new terminal"):
                # Extract the command after "run this command in it:" or "run:"
                cmd = _extract_terminal_cmd(prompt)
                if cmd:
                    print(f"  → Executing: {cmd}")
                    subprocess.run(["gnome-terminal", "--", "bash", "-c", f"{cmd}; sleep 600"])
                    print("  → Terminal opened")
            elif prompt.startswith("open a browser"):
                url = prompt.split("go to ")[-1].strip() if "go to " in prompt else ""
                if url:
                    print(f"  → Opening: {url}")
                    subprocess.run(["xdg-open", url])
            elif prompt.startswith("open ") and (".go" in prompt or ".py" in prompt or ".md" in prompt or "/src/" in prompt):
                # File/code open
                print(f"  → (would open file — manual step)")
            else:
                print(f"  → (AI prompt — execute in your agent of choice)")
            if args.prompt is not None:
                break  # single prompt mode
        if args.demo is not None:
            break  # single demo mode


def _extract_terminal_cmd(prompt):
    """Extract the shell command from a terminal-style prompt."""
    for marker in ["run this command in it:", "run this command:", "run:"]:
        if marker in prompt:
            return prompt.split(marker, 1)[1].strip().rstrip(".")
    return None


def main():
    parser = argparse.ArgumentParser(description="Demos skill CLI")
    parser.add_argument("--talk", required=True)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("add-demo")
    p.add_argument("--slide", type=int, required=True)
    p.add_argument("--name", required=True)

    p = sub.add_parser("add-prompt")
    p.add_argument("--slide", type=int, required=True)
    p.add_argument("--demo", type=int, required=True, help="Demo index (0-based)")
    p.add_argument("--text", required=True)

    p = sub.add_parser("show")
    p.add_argument("--slide", type=int, default=None)

    p = sub.add_parser("test")
    p.add_argument("--slide", type=int, required=True)
    p.add_argument("--demo", type=int, default=None, help="Demo index (0-based)")
    p.add_argument("--prompt", type=int, default=None, help="Prompt index (0-based)")

    args = parser.parse_args()
    {"add-demo": cmd_add_demo, "add-prompt": cmd_add_prompt,
     "show": cmd_show, "test": cmd_test}[args.cmd](args)


if __name__ == "__main__":
    main()
