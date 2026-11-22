#!/usr/bin/env python3
"""Slide skill CLI — add/remove/move slides, set layout + content.

Usage:
  slide.py init --talk DIR --title "..."      create a new empty talk.json
  slide.py add --layout <name> [--title "..."]
  slide.py remove --slide N
  slide.py move --from N --to M
  slide.py show [--slide N]
  slide.py set-layout --slide N --layout <name> [layout-specific args...]

Layout-specific args for set-layout:
  title:          --title "..."
  bio:            --name "..." [--item "..."]* [--image x] [--qr y]
  single-image:   --image x [--reveal all|step]
  columns:        --col "type=list;title=X;items=a|b|c" | --col "type=image;image=x;title=X;subtext=Y"
                  [--weight N ...] (per-column flex weights, positional order) [--reveal]
  title-rows:     --row "line1" --row "line2" [--reveal]
  full-screen:    --image x
  code-steps:     --chunk "text" [--chunk "text"]* [--reveal]
  row-groups:     --line "style=code;text=hello" [--line "..."]* [--new-group ...] [--reveal]
                  (one --line = one visible text row; repeat for more lines in the
                   same group; --new-group starts the next group = one reveal step)
  custom:         (no content args; use --ai-notes)
  (all):          --ai-notes "..."

Spec syntax notes:
  - Keys are separated by ';' and values by the FIRST '=' only, so commas and
    extra '=' characters inside values are safe.
  - Text markers survive parsing: ==gold==, [word|color], `code`.
  - Column item separator is '|' (commas inside items are fine).
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent.parent / "engine" / "lib"))
import talk_json as tj

LAYOUTS = ["title", "bio", "single-image", "columns", "title-rows",
           "full-screen", "code-steps", "row-groups", "custom"]

# Which args belong to which layout (for unknown-arg rejection)
_LAYOUT_ARGS = {
    "title":        {"title"},
    "bio":          {"name", "item", "image", "qr"},
    "single-image": {"image"},
    "columns":      {"col", "weight"},
    "title-rows":   {"row"},
    "full-screen":  {"image"},
    "code-steps":   {"chunk"},
    "row-groups":   {"line", "new_group"},
    "columns":      {"col", "weight", "width"},
    "custom":       set(),
}
_COMMON_ARGS = {"reveal", "ai_notes"}

# Ordered --line / --new-group markers for row-groups (filled by _add_layout_args).
LINE_SEQ = []


def _parse_kv(spec, what):
    """Parse 'key=value;key=value'. Values may contain ',' and extra '='."""
    parts = {}
    for chunk in spec.split(";"):
        if "=" not in chunk:
            raise ValueError(f"{what}: expected key=value, got '{chunk}'")
        k, v = chunk.split("=", 1)
        parts[k.strip()] = v
    return parts


def _parse_col(spec):
    """Column: type=...;align=left|center;title=... plus type-specific content."""
    parts = _parse_kv(spec, "column spec")
    ctype = parts.pop("type", None)
    col = {"content": {"type": ctype}}
    for key in ("title", "align"):
        if key in parts:
            col[key] = parts.pop(key)
    if col.get("align", "left") not in ("left", "center"):
        raise ValueError("column align must be left or center")
    content = col["content"]
    if ctype == "list":
        content["items"] = parts.pop("items").split("|")
    elif ctype == "image":
        content["image"] = parts.pop("image")
        if "subtext" in parts:
            content["subtext"] = parts.pop("subtext")
        if "items" in parts:
            content["items"] = parts.pop("items").split("|")
    elif ctype in ("code", "paragraph"):
        content["text"] = parts.pop("text")
        if ctype == "code" and "language" in parts:
            content["language"] = parts.pop("language")
    else:
        raise ValueError(f"Unknown column type: {ctype!r}")
    if parts:
        raise ValueError(f"column spec: unexpected keys {sorted(parts)}")
    return col


def _parse_line(spec):
    """Parse ONE line spec: 'style=code;text=hello' → {"style": "code", "text": "hello"}.

    One --line flag = one visible text row. Repeat --line for more lines in the
    same group; use --new-group to start the next group (one reveal step).
    """
    parts = _parse_kv(spec, "line")
    if set(parts) != {"style", "text"}:
        raise ValueError(f"line spec needs exactly style= and text=: got '{spec}'")
    return {"style": parts["style"], "text": parts["text"]}


def _build_groups(line_seq):
    """Build content['groups'] from an ordered sequence of
    ("line", spec) / ("new-group", None) markers (in command-line order)."""
    groups = [{"lines": []}]
    for kind, val in line_seq:
        if kind == "new-group":
            if not groups[-1]["lines"]:
                raise ValueError("--new-group before any --line in current group")
            groups.append({"lines": []})
        else:
            groups[-1]["lines"].append(_parse_line(val))
    if not groups[0]["lines"] or any(not g["lines"] for g in groups):
        raise ValueError("row-groups: every group needs at least one --line")
    return groups


def cmd_init(args):
    talk_path = Path(args.talk) / "talk.json"
    if talk_path.exists():
        print(f"Refusing to init: {talk_path} already exists", file=sys.stderr)
        sys.exit(1)
    data = tj.new_talk(args.title)
    tj.save(args.talk, data)
    print(f"Initialized {talk_path} ({args.title!r})")


def cmd_add(args):
    _check_args(args)
    data = tj.load(args.talk)
    content = _build_content(args)
    slide = tj.add_slide(data, args.layout, content, title=args.title)
    tj.save(args.talk, data)
    print(f"Added slide {slide['id']} ({args.layout})")


def cmd_remove(args):
    data = tj.load(args.talk)
    tj.remove_slide(data, args.slide)
    tj.save(args.talk, data)
    print(f"Removed slide {args.slide}")


def cmd_move(args):
    data = tj.load(args.talk)
    idx = next(i for i, s in enumerate(data["slides"]) if s["id"] == args.from_id)
    slides = data["slides"]
    item = slides.pop(idx)
    slides.insert(args.to_pos, item)
    tj.validate(data)
    tj.save(args.talk, data)
    print(f"Moved slide {args.from_id} to position {args.to_pos}")


def cmd_show(args):
    data = tj.load(args.talk)
    if args.slide:
        s = tj.get_slide(data, args.slide)
        print(json.dumps(s, indent=2, ensure_ascii=False))
    else:
        for s in data["slides"]:
            demos = len(s.get("demos", []))
            notes = len(s.get("notes", []))
            print(f"  {s['id']:>2}. [{s['layout']:<14}] {s.get('title', '(no title)')[:50]}  "
                  f"demos:{demos} notes:{notes}")


def cmd_set_layout(args):
    _check_args(args)
    data = tj.load(args.talk)
    slide = tj.get_slide(data, args.slide)
    slide["layout"] = args.layout
    # title layout: --title wins; otherwise fall back to the slide's title field
    # so we never write an empty content.title (schema requires minLength 1).
    if args.layout == "title" and not args.title:
        args.title = slide.get("title") or ""
    slide["content"] = _build_content(args)
    data = _register_assets(data, slide["content"])
    if args.title:
        slide["title"] = args.title
    if args.ai_notes:
        slide["ai_notes"] = args.ai_notes
    tj.validate(data)
    tj.save(args.talk, data)
    print(f"Slide {args.slide} → {args.layout}")


def _check_args(args):
    """Reject layout-irrelevant content args instead of silently ignoring them."""
    allowed = _LAYOUT_ARGS[args.layout] | _COMMON_ARGS
    provided = {a for a in ("name", "item", "image", "qr", "col", "row",
                            "chunk", "line", "new_group", "weight", "width")
                if getattr(args, a, None)}
    bad = provided - allowed
    if bad:
        names = ", ".join("--" + b.replace("_", "-") for b in sorted(bad))
        ok = ", ".join("--" + a.replace("_", "-") for a in sorted(allowed)) or "none"
        print(f"error: args not valid for layout '{args.layout}': {names} (allowed: {ok})",
              file=sys.stderr)
        sys.exit(2)


def _register_assets(data, content):
    """Auto-register asset IDs found in content into the talk-level registry."""
    if "assets" not in data:
        data["assets"] = {}
    
    def register(ref):
        if not ref or "/" in ref:
            return  # Already a path or empty
        if ref not in data["assets"]:
            data["assets"][ref] = {"file": f"images/{ref}.png", "prompt": ""}
    
    # Walk content dict for image references
    if isinstance(content, dict):
        for key in ("image", "qr", "logo"):
            if key in content:
                register(content[key])
        for col in content.get("columns", []):
            ct = col.get("content", {})
            if ct.get("type") == "image" and "image" in ct:
                register(ct["image"])
    
    return data


def _build_content(args):
    """Build the content dict based on layout + provided args."""
    layout = args.layout
    reveal = getattr(args, "reveal", None)

    if layout == "title":
        c = {"title": args.title or ""}
    elif layout == "bio":
        c = {"name": args.name or ""}
        if getattr(args, "item", None):
            c["items"] = args.item
        if getattr(args, "image", None):
            c["image"] = args.image
        if getattr(args, "qr", None):
            c["qr"] = args.qr
    elif layout == "single-image":
        c = {"image": args.image}
        if reveal:
            c["reveal"] = reveal
    elif layout == "columns":
        cols = [_parse_col(c) for c in (getattr(args, "col", None) or [])]
        weights = getattr(args, "weight", None) or []
        if weights:
            if len(weights) != len(cols):
                raise ValueError(f"--weight count ({len(weights)}) != --col count ({len(cols)})")
            for col, w in zip(cols, weights):
                col["weight"] = float(w)
        c = {"columns": cols}
        if getattr(args, "width", None):
            c["width"] = args.width
        if reveal:
            c["reveal"] = reveal
    elif layout == "title-rows":
        c = {"rows": args.row or []}
        if reveal:
            c["reveal"] = reveal
    elif layout == "full-screen":
        c = {"image": args.image}
    elif layout == "code-steps":
        c = {"chunks": args.chunk or []}
        if reveal:
            c["reveal"] = reveal
    elif layout == "row-groups":
        c = {"groups": _build_groups(args.line_seq)}
        if reveal:
            c["reveal"] = reveal
    elif layout == "custom":
        c = {}
    else:
        raise ValueError(f"Unknown layout: {layout}")
    return c


def main():
    parser = argparse.ArgumentParser(description="Slide skill CLI")
    parser.add_argument("--talk", required=True)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="Create a new empty talk.json")
    p.add_argument("--title", required=True)

    p = sub.add_parser("add")
    p.add_argument("--layout", required=True, choices=LAYOUTS)
    p.add_argument("--title", default=None)
    _add_layout_args(p)

    p = sub.add_parser("remove")
    p.add_argument("--slide", type=int, required=True)

    p = sub.add_parser("move")
    p.add_argument("--from", dest="from_id", type=int, required=True)
    p.add_argument("--to", dest="to_pos", type=int, required=True)

    p = sub.add_parser("show")
    p.add_argument("--slide", type=int, default=None)

    p = sub.add_parser("set-layout")
    p.add_argument("--slide", type=int, required=True)
    p.add_argument("--layout", required=True, choices=LAYOUTS)
    p.add_argument("--title", default=None)
    _add_layout_args(p)

    args = parser.parse_args()
    args.line_seq = LINE_SEQ  # ordered --line / --new-group markers for row-groups
    {"init": cmd_init, "add": cmd_add, "remove": cmd_remove, "move": cmd_move,
     "show": cmd_show, "set-layout": cmd_set_layout}[args.cmd](args)


def _add_layout_args(parser):
    """Add all possible layout-specific args (unused ones rejected by _check_args)."""
    parser.add_argument("--name", default=None, help="Bio: name")
    parser.add_argument("--item", action="append", help="Bio: list item (repeatable)")
    parser.add_argument("--image", default=None, help="Image path")
    parser.add_argument("--qr", default=None, help="QR image path")
    parser.add_argument("--reveal", choices=["all", "step"], default=None)
    parser.add_argument("--col", action="append",
                        help='Column spec (repeatable; align=left|center applies to all zones): "type=list;title=X;items=a|b|c"')
    parser.add_argument("--weight", action="append", type=float,
                        help="Per-column relative weight, same order as --col (e.g. 4 then 1.5)")
    parser.add_argument("--width", default=None, help="Columns container width: auto or N%% (default 66%%)")
    parser.add_argument("--row", action="append", help="Title row (repeatable)")
    parser.add_argument("--chunk", action="append", help="Code chunk (repeatable)")
    # row-groups: one --line flag = one visible text row; repeat for more lines
    # in the same group. --new-group starts the next group (one reveal step).
    # Both append to the shared LINE_SEQ as ("line", spec) / ("new-group", None)
    # in the order typed, so interleaving works.
    def _seq_add(kind):
        class _Action(argparse.Action):
            def __call__(self, parser, namespace, values, option_string=None):
                if kind == "line":
                    LINE_SEQ.append(("line", values))
                else:
                    LINE_SEQ.append(("new-group", None))
        return _Action

    parser.add_argument("--line", dest="line", action=_seq_add("line"),
                        metavar='"style=code;text=hello"',
                        help="One row line (repeatable): 'style=title|code|subtle|text;text=...'")
    parser.add_argument("--new-group", dest="new_group", nargs=0,
                        action=_seq_add("new-group"),
                        help="Start a new group (each group = one reveal step)")
    parser.add_argument("--ai-notes", default=None, help="AI generator notes")


if __name__ == "__main__":
    main()
