#!/usr/bin/env python3
"""Draft skill CLI — manage the talk draft (working document, pre-slide stage).

The draft is a WORKING DOCUMENT for shaping the story before slides exist.
It is NOT the source of truth — talk.json is. All commands are idempotent:
re-running overwrites the same field/beat.

Usage:
  draft.py --talk TALK init [--template 10min|30min] [--force]
  draft.py --talk TALK set-meta --field <field> --value "..."
  draft.py --talk TALK add-beat --title "..." --type <type> [--arc <arc>]
  draft.py --talk TALK set-beat --beat N --field <field> --value "..."
  draft.py --talk TALK add-note --beat N --note "..."
  draft.py --talk TALK add-visual --beat N --line "..."
  draft.py --talk TALK add-demo --beat N --line "..."
  draft.py --talk TALK validate
"""

import argparse
import re
import sys
from pathlib import Path

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "assets"

VALID_TYPES = ("story", "claim", "question", "personal", "transition")
VALID_ARCS = ("hook", "problem", "solution", "proof", "takeaway")
META_FIELDS = ("audience", "goal", "core_message", "demo_strategy", "story_arc")


def _draft_path(talk: str) -> Path:
    p = Path(talk) / "draft.md"
    if not p.exists():
        print(f"error: no draft at {p}. Run 'init' first.", file=sys.stderr)
        sys.exit(1)
    return p


def _read(p: Path) -> str:
    return p.read_text()


def _write(p: Path, text: str):
    p.write_text(text)


# ─── init ────────────────────────────────────────────────────────────────────

def cmd_init(args):
    talk_dir = Path(args.talk)
    talk_dir.mkdir(parents=True, exist_ok=True)
    draft_path = talk_dir / "draft.md"

    if draft_path.exists() and not args.force:
        print(f"error: {draft_path} already exists. Use --force to overwrite.", file=sys.stderr)
        sys.exit(1)

    template = (TEMPLATES_DIR / f"template_{args.template}.md").read_text()
    draft_path.write_text(template)
    print(f"Created {draft_path} from {args.template} template")


# ─── set-meta ────────────────────────────────────────────────────────────────

def cmd_set_meta(args):
    p = _draft_path(args.talk)
    text = _read(p)
    field = args.field.replace("-", "_")

    if field not in META_FIELDS:
        print(f"error: unknown meta field '{args.field}'. Valid: {', '.join(META_FIELDS)}", file=sys.stderr)
        sys.exit(1)

    # Replace or insert under ## Meta section
    meta_match = re.search(r"(## Meta\n)(.*?)(\n## )", text, re.DOTALL)
    if not meta_match:
        # No meta section yet — append one
        text += f"\n## Meta\n- **{field}:** {args.value}\n"
    else:
        header, body, tail = meta_match.group(1), meta_match.group(2), meta_match.group(3)
        lines = body.split("\n")
        replaced = False
        # Match the field label case-insensitively (template may use "Audience:" vs "audience:")
        field_label = field.replace("_", " ")  # core_message → core message
        for i, line in enumerate(lines):
            m = re.match(r"^(\- \*\*)(.{0,30}?)(:\*\*) (.*)$", line)
            if m and m.group(2).strip().lower() == field_label.lower():
                lines[i] = f"- **{m.group(2).strip()}:** {args.value}"
                replaced = True
                break
        if not replaced:
            lines.append(f"- **{field_label}:** {args.value}")
        # Collapse multiple blank lines
        cleaned = []
        prev_blank = False
        for l in lines:
            if l.strip() == "":
                if prev_blank:
                    continue
                prev_blank = True
            else:
                prev_blank = False
            cleaned.append(l)
        text = text[:meta_match.start()] + header + "\n".join(cleaned).rstrip() + "\n\n" + tail + text[meta_match.end():]

    _write(p, text)
    print(f"Set meta.{field}")


# ─── beat helpers ────────────────────────────────────────────────────────────

def _find_beat(text: str, n: int):
    """Find the Nth beat block. Returns (start, end) indices or None."""
    pattern = rf"^## Beat {n}: "
    matches = list(re.finditer(pattern, text, re.MULTILINE))
    if not matches:
        return None
    start = matches[0].start()
    # End is next ## or EOF
    next_h2 = re.search(r"^## ", text[start + 1:], re.MULTILINE)
    end = start + 1 + next_h2.start() if next_h2 else len(text)
    return (start, end)


def _beat_block(text: str, n: int) -> str:
    span = _find_beat(text, n)
    if not span:
        print(f"error: beat {n} not found", file=sys.stderr)
        sys.exit(1)
    return text[span[0]:span[1]]


def _replace_field_in_block(block: str, field: str, value: str) -> str:
    """Replace a single-line field (type:, arc:) in a beat block."""
    pattern = rf"^{field}: .*$"
    if re.search(pattern, block, re.MULTILINE):
        return re.sub(pattern, f"{field}: {value}", block, flags=re.MULTILINE)
    else:
        # Insert after title line
        lines = block.split("\n")
        for i, line in enumerate(lines):
            if line.startswith("## Beat"):
                lines.insert(i + 1, f"{field}: {value}")
                break
        return "\n".join(lines)


def _add_bullet_in_block(block: str, field: str, item: str) -> str:
    """Add a bullet under a sub-field (notes/visual/demo/info) in a beat block."""
    lines = block.split("\n")
    # Find the field header
    field_idx = None
    for i, line in enumerate(lines):
        if line.strip() == f"{field}:" or line.strip().startswith(f"{field}:"):
            field_idx = i
            break

    if field_idx is None:
        # Append field at end
        if lines and lines[-1].strip() != "":
            lines.append("")
        lines.append(f"{field}:")
        lines.append(f"* {item}")
        return "\n".join(lines)

    # Find end of this field's bullets (next non-bullet line or EOF)
    insert_at = field_idx + 1
    while insert_at < len(lines) and (lines[insert_at].strip().startswith("* ") or lines[insert_at].strip() == ""):
        insert_at += 1
    # Insert before any trailing blank lines
    while insert_at > field_idx + 1 and lines[insert_at - 1].strip() == "":
        insert_at -= 1
    lines.insert(insert_at, f"* {item}")
    result = "\n".join(lines)
    # Ensure block ends with newline
    if not result.endswith("\n"):
        result += "\n"
    return result


# ─── add-beat ────────────────────────────────────────────────────────────────

def cmd_add_beat(args):
    p = _draft_path(args.talk)
    text = _read(p)

    if args.type not in VALID_TYPES:
        print(f"error: invalid type '{args.type}'. Valid: {', '.join(VALID_TYPES)}", file=sys.stderr)
        sys.exit(1)
    if args.arc and args.arc not in VALID_ARCS:
        print(f"error: invalid arc '{args.arc}'. Valid: {', '.join(VALID_ARCS)}", file=sys.stderr)
        sys.exit(1)

    # Find next beat number
    nums = [int(m) for m in re.findall(r"^## Beat (\d+): ", text, re.MULTILINE)]
    next_n = max(nums) + 1 if nums else 1

    block = f"## Beat {next_n}: {args.title}\ntype: {args.type}\n"
    if args.arc:
        block += f"arc: {args.arc}\n"
    block += "notes:\n"

    # Insert before any trailing content or at end
    text = text.rstrip() + "\n\n" + block + "\n"
    _write(p, text)
    print(f"Added beat {next_n}: {args.title}")


# ─── set-beat ────────────────────────────────────────────────────────────────

def cmd_set_beat(args):
    p = _draft_path(args.talk)
    text = _read(p)
    block = _beat_block(text, args.beat)

    field = args.field.replace("-", "_")
    if field == "type" and args.value not in VALID_TYPES:
        print(f"error: invalid type '{args.value}'. Valid: {', '.join(VALID_TYPES)}", file=sys.stderr)
        sys.exit(1)
    if field == "arc" and args.value not in VALID_ARCS:
        print(f"error: invalid arc '{args.value}'. Valid: {', '.join(VALID_ARCS)}", file=sys.stderr)
        sys.exit(1)
    if field == "title":
        # Replace title in the heading
        new_block = re.sub(r"^(## Beat \d+: ).*$", rf"\g<1>{args.value}", block, count=1, flags=re.MULTILINE)
    else:
        new_block = _replace_field_in_block(block, field, args.value)

    span = _find_beat(text, args.beat)
    text = text[:span[0]] + new_block + text[span[1]:]
    _write(p, text)
    print(f"Set beat {args.beat}.{field} = {args.value}")


# ─── add-note / add-visual / add-demo ───────────────────────────────────────

def _cmd_add_item(args, field: str):
    p = _draft_path(args.talk)
    text = _read(p)
    block = _beat_block(text, args.beat)
    new_block = _add_bullet_in_block(block, field, args.line if field != "notes" else args.note)
    span = _find_beat(text, args.beat)
    # Ensure clean separation: new_block ends with \n, next content starts fresh
    if not new_block.endswith("\n"):
        new_block += "\n"
    text = text[:span[0]] + new_block + "\n" + text[span[1]:]
    _write(p, text)
    print(f"Added {field} to beat {args.beat}")


def cmd_add_note(args):
    _cmd_add_item(args, "notes")


def cmd_add_visual(args):
    _cmd_add_item(args, "visual")


def cmd_add_demo(args):
    _cmd_add_item(args, "demo")


def cmd_add_info(args):
    _cmd_add_item(args, "info")


# ─── validate ────────────────────────────────────────────────────────────────

def cmd_validate(args):
    p = _draft_path(args.talk)
    text = _read(p)
    errors = []

    # Check meta fields present (case-insensitive label match)
    for field in META_FIELDS:
        field_label = field.replace("_", " ")
        if not re.search(rf"^\- \*\*.{{0,30}}?\*\* [^ ]", text, re.MULTILINE):
            pass  # fallback below
        found = False
        for line in text.split("\n"):
            m = re.match(r"^(\- \*\*)(.{0,30}?)(:\*\*) (.+)$", line)
            if m and m.group(2).strip().lower() == field_label.lower() and m.group(4).strip():
                found = True
                break
        if not found:
            errors.append(f"meta.{field} is empty or missing")

    # Check each beat
    beats = re.findall(r"^## Beat (\d+): (.+)$", text, re.MULTILINE)
    for n_str, title in beats:
        n = int(n_str)
        block = _beat_block(text, n)

        # Type
        type_m = re.search(r"^type: (\S+)", block, re.MULTILINE)
        if not type_m:
            errors.append(f"beat {n}: missing type")
        elif type_m.group(1) not in VALID_TYPES:
            errors.append(f"beat {n}: invalid type '{type_m.group(1)}'")

        # Arc
        arc_m = re.search(r"^arc: (\S+)", block, re.MULTILINE)
        if arc_m and arc_m.group(1) not in VALID_ARCS:
            errors.append(f"beat {n}: invalid arc '{arc_m.group(1)}'")

        # Notes count
        notes = re.findall(r"^\* .+", re.search(r"^notes:\n((?:\* .+\n?)*)", block, re.MULTILINE).group(1), re.MULTILINE) if re.search(r"^notes:", block, re.MULTILINE) else []
        if len(notes) < 2:
            errors.append(f"beat {n}: needs at least 2 notes (has {len(notes)})")
        if len(notes) > 5:
            errors.append(f"beat {n}: max 5 notes (has {len(notes)})")

        # Visual count
        visual_section = re.search(r"^visual:\n((?:\* .+\n?)*)", block, re.MULTILINE)
        if visual_section:
            visuals = re.findall(r"^\* .+", visual_section.group(1), re.MULTILINE)
            if len(visuals) > 3:
                errors.append(f"beat {n}: max 3 visual lines (has {len(visuals)})")

        # Demo count
        demo_section = re.search(r"^demo:\n((?:\* .+\n?)*)", block, re.MULTILINE)
        if demo_section:
            demos = re.findall(r"^\* .+", demo_section.group(1), re.MULTILINE)
            if len(demos) > 2:
                errors.append(f"beat {n}: max 2 demo lines (has {len(demos)})")

    if errors:
        print("Validation FAILED:")
        for e in errors:
            print(f"  ✗ {e}")
        sys.exit(1)
    else:
        print(f"OK — {len(beats)} beats, all fields valid.")


# ─── main ────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Draft skill CLI")
    parser.add_argument("--talk", required=True, help="Path to talk directory")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="Create draft.md from template")
    p.add_argument("--template", choices=["10min", "30min"], default="30min")
    p.add_argument("--force", action="store_true", help="Overwrite existing draft")

    p = sub.add_parser("set-meta", help="Set a meta field")
    p.add_argument("--field", required=True, help=f"One of: {', '.join(META_FIELDS)}")
    p.add_argument("--value", required=True)

    p = sub.add_parser("add-beat", help="Append a new beat")
    p.add_argument("--title", required=True)
    p.add_argument("--type", required=True, help=f"One of: {', '.join(VALID_TYPES)}")
    p.add_argument("--arc", help=f"One of: {', '.join(VALID_ARCS)}")

    p = sub.add_parser("set-beat", help="Set a field on an existing beat")
    p.add_argument("--beat", type=int, required=True)
    p.add_argument("--field", required=True, help="title, type, arc")
    p.add_argument("--value", required=True)

    p = sub.add_parser("add-note", help="Add a note bullet to a beat")
    p.add_argument("--beat", type=int, required=True)
    p.add_argument("--note", required=True)

    p = sub.add_parser("add-visual", help="Add a visual line to a beat")
    p.add_argument("--beat", type=int, required=True)
    p.add_argument("--line", required=True)

    p = sub.add_parser("add-demo", help="Add a demo intent line to a beat")
    p.add_argument("--beat", type=int, required=True)
    p.add_argument("--line", required=True)

    p = sub.add_parser("add-info", help="Add a context/info line to a beat")
    p.add_argument("--beat", type=int, required=True)
    p.add_argument("--line", required=True)

    sub.add_parser("validate", help="Check rules (types, counts, meta presence)")

    args = parser.parse_args()
    cmds = {
        "init": cmd_init,
        "set-meta": cmd_set_meta,
        "add-beat": cmd_add_beat,
        "set-beat": cmd_set_beat,
        "add-note": cmd_add_note,
        "add-visual": cmd_add_visual,
        "add-demo": cmd_add_demo,
        "add-info": cmd_add_info,
        "validate": cmd_validate,
    }
    cmds[args.cmd](args)


if __name__ == "__main__":
    main()
