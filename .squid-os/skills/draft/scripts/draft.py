#!/usr/bin/env python3
"""Draft skill CLI — manage the talk draft (story + slides, pre-slide stage).

The draft is a loose markdown file (draft.md) that serves as the strategic
backbone for brainstorming. It contains:
- Meta: audience, goal, core message, demo strategy
- Story arc: high-level narrative structure
- Slides: ## title + * bullets (2-4 per slide)

Workflow:
1. init --template 20min|30min → creates draft.md from template
2. Edit draft.md freely (brainstorm)
3. lock --slide N → converts one section to a slide in talk.json
4. lock-all → converts all sections to slides
5. The AI challenges weak slides, checks story flow, suggests demos

Usage:
  draft.py --talk TALK init [--template 20min|30min]
  draft.py --talk TALK show
  draft.py --talk TALK lock --slide N
  draft.py --talk TALK lock-all
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent.parent.parent / "engine" / "lib"))
import talk_json as tj


TEMPLATES = {
    "10min": """# Talk Title

## Meta
- **Audience:** 
- **Goal:** What should they feel/do after?
- **Core message:** One sentence that captures the talk
- **Demo strategy:** What live demos prove what point?

## Story Arc
1. Hook (slide 1) — grab attention
2. Problem (slides 2-3) — why should they care?
3. Solution (slides 4-6) — what did you build/do?
4. Proof (slides 7-8) — demo + results
5. Takeaway (slides 9-10) — what should they remember?

## Slides

## Slide 1: Cover
* Main idea
* Supporting point

## Slide 2: Problem
* Main idea
* Supporting point

## Slide 3: Problem Deepens
* Main idea
* Supporting point

## Slide 4: Solution Intro
* Main idea
* Supporting point

## Slide 5: Solution Detail
* Main idea
* Supporting point

## Slide 6: Solution Payoff
* Main idea
* Supporting point

## Slide 7: Live Demo
* Main idea
* Supporting point

## Slide 8: Results
* Main idea
* Supporting point

## Slide 9: Takeaway
* Main idea
* Supporting point

## Slide 10: Close
* Main idea
* Supporting point
""",
    "30min": """# Talk Title

## Meta
- **Audience:** 
- **Goal:** What should they feel/do after?
- **Core message:** One sentence that captures the talk
- **Demo strategy:** What live demos prove what point?

## Story Arc
1. Hook (slides 1-3) — grab attention
2. Problem (slides 4-8) — why should they care?
3. Solution (slides 9-15) — what did you build/do?
4. Proof (slides 16-22) — demos + results
5. Takeaway (slides 23-25) — what should they remember?

## Slides

## Slide 1: Cover
* Main idea
* Supporting point

## Slide 2: Hook
* Main idea
* Supporting point

## Slide 3: Context
* Main idea
* Supporting point

## Slide 4: Problem Intro
* Main idea
* Supporting point

## Slide 5: Problem Deepens
* Main idea
* Supporting point

## Slide 6: Problem Cost
* Main idea
* Supporting point

## Slide 7: Failed Alternatives
* Main idea
* Supporting point

## Slide 8: Transition
* Main idea
* Supporting point

## Slide 9: Solution Intro
* Main idea
* Supporting point

## Slide 10: Solution Architecture
* Main idea
* Supporting point

## Slide 11: Solution Detail
* Main idea
* Supporting point

## Slide 12: Solution Detail
* Main idea
* Supporting point

## Slide 13: Solution Detail
* Main idea
* Supporting point

## Slide 14: Solution Payoff
* Main idea
* Supporting point

## Slide 15: Solution Summary
* Main idea
* Supporting point

## Slide 16: Demo Setup
* Main idea
* Supporting point

## Slide 17: Live Demo
* Main idea
* Supporting point

## Slide 18: Demo Payoff
* Main idea
* Supporting point

## Slide 19: More Proof
* Main idea
* Supporting point

## Slide 20: More Proof
* Main idea
* Supporting point

## Slide 21: Results
* Main idea
* Supporting point

## Slide 22: Impact
* Main idea
* Supporting point

## Slide 23: Takeaway
* Main idea
* Supporting point

## Slide 24: Call to Action
* Main idea
* Supporting point

## Slide 25: Close
* Main idea
* Supporting point
"""
}


def cmd_init(args):
    talk_dir = Path(args.talk)
    talk_dir.mkdir(parents=True, exist_ok=True)
    draft_path = talk_dir / "draft.md"
    
    if draft_path.exists() and not args.force:
        print(f"error: {draft_path} already exists. Use --force to overwrite.", file=sys.stderr)
        sys.exit(1)
    
    template = TEMPLATES.get(args.template, TEMPLATES["30min"])
    draft_path.write_text(template)
    print(f"Created {draft_path} from {args.template} template")
    print("Edit it, then use 'lock' to convert sections to slides.")


def cmd_show(args):
    talk_dir = Path(args.talk)
    draft_path = talk_dir / "draft.md"
    
    if not draft_path.exists():
        print(f"No draft found at {draft_path}. Run 'init' first.", file=sys.stderr)
        sys.exit(1)
    
    content = draft_path.read_text()
    print(content)


def _parse_draft(draft_text):
    """Parse draft.md into sections: [{title, bullets, meta}]"""
    sections = []
    current = None
    
    for line in draft_text.split("\n"):
        # Meta section
        if line.startswith("## Meta"):
            current = {"title": "Meta", "bullets": [], "meta": True}
            continue
        if line.startswith("## Story Arc"):
            current = {"title": "Story Arc", "bullets": [], "meta": True}
            continue
        
        # Slide sections
        match = re.match(r'^## (?:Slide \d+: )?(.+)$', line)
        if match and not current or (current and not current.get("meta")):
            if current:
                sections.append(current)
            current = {"title": match.group(1).strip(), "bullets": [], "meta": False}
            continue
        
        # Bullets
        if line.startswith("* ") and current:
            current["bullets"].append(line[2:].strip())
            continue
        
        # Other lines in meta sections
        if current and current.get("meta") and line.strip():
            current["bullets"].append(line.strip())
    
    if current:
        sections.append(current)
    
    return sections


def cmd_lock(args):
    talk_dir = Path(args.talk)
    draft_path = talk_dir / "draft.md"
    
    if not draft_path.exists():
        print(f"No draft found at {draft_path}.", file=sys.stderr)
        sys.exit(1)
    
    data = tj.load(args.talk)
    draft_text = draft_path.read_text()
    sections = _parse_draft(draft_text)
    slide_sections = [s for s in sections if not s.get("meta")]
    
    if args.slide > len(slide_sections):
        print(f"error: slide {args.slide} not found (have {len(slide_sections)})", file=sys.stderr)
        sys.exit(1)
    
    section = slide_sections[args.slide - 1]
    title = section["title"]
    bullets = section["bullets"]
    
    # Propose layout based on content shape
    proposed_layout = _propose_layout(title, bullets)
    
    print(f"\n📋 Proposed Slide {args.slide}:")
    print(f"   Title: {title}")
    print(f"   Layout: {proposed_layout['layout']}")
    if proposed_layout.get('description'):
        print(f"   Why: {proposed_layout['description']}")
    print(f"   Notes: {len(bullets)} bullet(s)")
    for b in bullets:
        print(f"     • {b}")
    print()
    
    # Ask for confirmation
    try:
        answer = input("Create this slide? (y/n/adjust): ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        answer = "n"
    
    if answer not in ("y", "yes"):
        print("Cancelled. Edit draft.md and try again.")
        return
    
    # Invoke slide.py to create the slide
    slide_id = len(data["slides"]) + 1
    cmd = [sys.executable, str(Path(__file__).parent.parent.parent / "slide" / "scripts" / "slide.py"),
           "--talk", args.talk, "add", "--layout", proposed_layout["layout"], "--title", title]
    
    # Add layout-specific args
    cmd.extend(proposed_layout.get("args", []))
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"error: slide.py failed:\n{result.stderr}", file=sys.stderr)
        sys.exit(1)
    
    # Add notes
    for bullet in bullets:
        notes_cmd = [sys.executable, str(Path(__file__).parent.parent.parent / "notes" / "scripts" / "notes.py"),
                    "--talk", args.talk, "add", "--slide", str(slide_id), "--note", bullet]
        subprocess.run(notes_cmd, capture_output=True, text=True)
    
    print(f"✓ Created slide {slide_id}: '{title}' ({proposed_layout['layout']})")
    print(f"  {len(bullets)} note(s) added")
    print(f"  Refine with: slide.py set-layout --slide {slide_id} ...")


def _propose_layout(title, bullets):
    """Propose a layout based on content shape."""
    n = len(bullets)
    
    if n <= 1:
        return {"layout": "title", "description": "Single statement"}
    elif n == 2:
        return {"layout": "columns", "description": "Two parallel ideas",
                "args": ["--col", f"type=list;items={bullets[0]}|{bullets[1]}"]}
    elif n <= 4:
        return {"layout": "columns", "description": "Multiple points in columns",
                "args": ["--col", f"type=list;items={'|'.join(bullets)}"]}
    else:
        return {"layout": "title-rows", "description": "Sequential points",
                "args": [a for b in bullets for a in ["--row", b]]}


def cmd_lock_all(args):
    talk_dir = Path(args.talk)
    draft_path = talk_dir / "draft.md"
    
    if not draft_path.exists():
        print(f"No draft found at {draft_path}.", file=sys.stderr)
        sys.exit(1)
    
    data = tj.load(args.talk)
    draft_text = draft_path.read_text()
    sections = _parse_draft(draft_text)
    slide_sections = [s for s in sections if not s.get("meta")]
    
    for i, section in enumerate(slide_sections, 1):
        slide_id = len(data["slides"]) + 1
        new_slide = {
            "id": slide_id,
            "layout": "title",
            "content": {"title": section["title"]},
            "title": section["title"],
            "notes": section["bullets"]
        }
        data["slides"].append(new_slide)
        print(f"  {i}. '{section['title']}' → slide {slide_id}")
    
    tj.validate(data)
    tj.save(args.talk, data)
    print(f"\nLocked {len(slide_sections)} slides. Set layouts with slide.py.")


def main():
    parser = argparse.ArgumentParser(description="Draft skill CLI")
    parser.add_argument("--talk", required=True)
    sub = parser.add_subparsers(dest="cmd", required=True)
    
    p = sub.add_parser("init", help="Create draft.md from template")
    p.add_argument("--template", choices=["10min", "30min"], default="30min")
    p.add_argument("--force", action="store_true", help="Overwrite existing draft")
    
    sub.add_parser("show", help="Display draft.md")
    
    p = sub.add_parser("lock", help="Lock one slide section to talk.json")
    p.add_argument("--slide", type=int, required=True, help="Slide number (1-based)")
    
    sub.add_parser("lock-all", help="Lock all slide sections to talk.json")
    
    args = parser.parse_args()
    {"init": cmd_init, "show": cmd_show, "lock": cmd_lock, "lock-all": cmd_lock_all}[args.cmd](args)


if __name__ == "__main__":
    main()
