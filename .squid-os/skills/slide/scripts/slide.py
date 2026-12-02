#!/usr/bin/env python3
"""Slide skill CLI — add/remove/move slides, set layout + content.

Usage:
  slide.py init --talk DIR --title "..."        create a new empty talk.json
  slide.py layouts                               show the layout reference table
  slide.py add --layout <name> [layout args]    add a slide
  slide.py remove --slide N
  slide.py move --from N --to M
  slide.py show [--slide N]
  slide.py set-layout --slide N --layout <name> [layout args]

Each layout has its OWN argument set (enforced by argparse). Run:
  slide.py layouts
for the full table of flags per layout.

Spec syntax notes:
  - Keys are separated by ';' and values by the FIRST '=' only, so commas and
    extra '=' characters inside values are safe.
  - Text markers survive parsing: [word|color], `code`.
  - Column item separator is '|' (commas inside items are fine).
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent.parent / "engine" / "lib"))
import talk_json as tj

ENGINE_DIR = Path(__file__).resolve().parent.parent.parent.parent.parent / "engine"

LAYOUTS = ["cover", "bio", "single-image", "columns", "title-rows",
           "full-screen", "code-steps", "row-groups"]

# Ordered --line / --new-group markers for row-groups (filled in command-line order).
LINE_SEQ = []


# ---------------------------------------------------------------------------
# Layout reference table (single source of truth for docs + help)
# ---------------------------------------------------------------------------

LAYOUT_TABLE = """\
Layouts — each has its own flag set. Common to all: --title (slide title),
--ai-notes (generator note). Reveal (--reveal all|step) where listed.

COVER          Slide 1: logo + talk title (+ subtext), centered.
  --image ID            logo above the title
  --subtext TEXT        dim line under the title (venue, date, tagline)
  (content.title comes from --title)

BIO            Speaker intro: name, credential list, avatar, QR.
  --name TEXT           speaker name (required)
  --item TEXT           credential line (repeatable)
  --image ID            avatar
  --qr ID               QR code image

SINGLE-IMAGE   One image carries the slide; optional title above.
  --image ID            the image (required)
  --reveal all|step

COLUMNS        2-4 parallel things: lists, images, code panels, paragraphs.
  --col SPEC            column spec (repeatable, 2-4):
                          type=list;title=X;items=a|b|c
                          type=image;image=ID;title=X;subtext=Y
                          type=code;language=bash;text=...
                          type=paragraph;text=...
                        (align=left|center applies to the whole column)
  --weight N            per-column flex weight, same order as --col
  --width auto|N%       container width (default 66%)
  --reveal all|step

TITLE-ROWS     1-3 big centered lines the audience FEELS (section breaks,
               punchlines). No h2 title — the rows ARE the slide.
  --row TEXT            a line (repeatable, max 4)
  --reveal all|step

FULL-SCREEN    Full-bleed image with bottom-left title overlaid.
  --image ID            the image (required)

CODE-STEPS     A conversation/command sequence revealed chunk by chunk in one
               dark panel.
  --chunk TEXT          a chunk (repeatable)
  --language LANG       highlight.js language (default text)
  --reveal all|step

ROW-GROUPS     Structured content in visual clusters; per-group reveal.
  --line SPEC           one visible line (repeatable):
                          style=title|code|subtle|text;text=...
  --new-group           start the next group (each group = one reveal step)
  --reveal all|step
"""


def cmd_layouts(args):
    print(LAYOUT_TABLE)


# ---------------------------------------------------------------------------
# Spec parsers
# ---------------------------------------------------------------------------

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
    """Parse ONE line spec: 'style=code;text=hello' → {"style": ..., "text": ...}."""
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


# ---------------------------------------------------------------------------
# Content builders — one per layout, reads only that layout's flags
# ---------------------------------------------------------------------------

def _content_cover(a):
    c = {"title": a.title or ""}
    if not c["title"].strip():
        raise ValueError("cover: --title is required")
    # logo comes from engine chrome by default; override with --image if needed
    c["image"] = a.image or "squid-logo"
    if a.subtext:
        c["subtext"] = a.subtext
    return c


def _profile():
    """Central profile — the single source of truth for speaker identity."""
    path = ENGINE_DIR.parent / "profile" / "profile.json"
    return json.loads(path.read_text()) if path.exists() else {}


def _content_bio(a):
    # Bio comes LIVE from the central profile — never stored per talk
    prof = _profile()
    c = {"name": a.name or prof.get("short_name") or prof.get("name", "")}
    if not c["name"]:
        raise ValueError("bio: --name is required (or add name to profile/profile.json)")
    items = a.item or prof.get("role_lines") or []
    if items:
        c["items"] = items
    # avatar + QR come from the central profile assets by default; override if needed
    c["image"] = a.image or "jf-avatar-crop"
    c["qr"] = a.qr or "qr-linkedin"
    return c


def _content_single_image(a):
    if not a.image:
        raise ValueError("single-image: --image is required")
    c = {"image": a.image}
    if a.width:
        c["width"] = a.width
    if a.reveal:
        c["reveal"] = a.reveal
    return c


def _content_columns(a):
    cols = [_parse_col(c) for c in (a.col or [])]
    if len(cols) < 1:
        raise ValueError("columns: at least one --col is required")
    weights = a.weight or []
    if weights:
        if len(weights) != len(cols):
            raise ValueError(f"--weight count ({len(weights)}) != --col count ({len(cols)})")
        for col, w in zip(cols, weights):
            col["weight"] = float(w)
    c = {"columns": cols}
    if a.width:
        c["width"] = a.width
    if a.reveal:
        c["reveal"] = a.reveal
    return c


def _content_title_rows(a):
    rows = a.row or []
    if not rows:
        raise ValueError("title-rows: at least one --row is required")
    if len(rows) > 4:
        raise ValueError("title-rows: max 4 rows")
    c = {"rows": rows}
    if a.reveal:
        c["reveal"] = a.reveal
    # The slide's real title is the FIRST row (markers stripped). If the user
    # passed an explicit --title it wins; otherwise we derive it so every
    # downstream artifact (companion, draft, search) sees a genuine title.
    import re as _re
    derived = _re.sub(r'\[([^\]|]+)\|([^\]]+)\]', r'\1', rows[0]).strip()
    TITLE_OVERRIDE['value'] = a.title or derived
    return c


TITLE_OVERRIDE = {'value': None}


def _content_full_screen(a):
    if not a.image:
        raise ValueError("full-screen: --image is required")
    return {"image": a.image}


def _content_code_steps(a):
    chunks = a.chunk or []
    if not chunks:
        raise ValueError("code-steps: at least one --chunk is required")
    c = {"chunks": chunks}
    if a.language:
        c["language"] = a.language
    if a.reveal:
        c["reveal"] = a.reveal
    return c


def _content_row_groups(a):
    c = {"groups": _build_groups(LINE_SEQ)}
    if a.reveal:
        c["reveal"] = a.reveal
    return c


_BUILDERS = {
    "cover": _content_cover,
    "bio": _content_bio,
    "single-image": _content_single_image,
    "columns": _content_columns,
    "title-rows": _content_title_rows,
    "full-screen": _content_full_screen,
    "code-steps": _content_code_steps,
    "row-groups": _content_row_groups,
}


# ---------------------------------------------------------------------------
# Asset registration (reuse across talks)
# ---------------------------------------------------------------------------

def _register_assets(data, content, talk_dir=None):
    """Auto-register asset IDs found in content into the talk-level registry.

    If the image isn't in this talk's assets/images/, copy it from another
    talk under talks/ (first match wins).
    """
    if "assets" not in data:
        data["assets"] = {}

    def register(ref):
        if not ref or "/" in ref:
            return  # Already a path or empty
        if ref not in data["assets"]:
            if talk_dir:
                dest = talk_dir / "assets" / "images" / f"{ref}.png"
                if not dest.exists():
                    for other in talk_dir.parent.iterdir():
                        src = other / "assets" / "images" / f"{ref}.png"
                        if src.exists():
                            import shutil
                            dest.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(src, dest)
                            break
            data["assets"][ref] = {"file": f"assets/images/{ref}.png",
                                   "prompt": "", "type": "provided"}

    if isinstance(content, dict):
        for key in ("image", "qr", "logo"):
            if key in content:
                register(content[key])
        for col in content.get("columns", []):
            ct = col.get("content", {})
            if ct.get("type") == "image" and "image" in ct:
                register(ct["image"])

    return data


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def cmd_init(args):
    talk_path = Path(args.talk) / "talk.json"
    if talk_path.exists():
        print(f"Refusing to init: {talk_path} already exists", file=sys.stderr)
        sys.exit(1)
    data = tj.new_talk(args.title, duration=args.duration)
    # Instantiate chrome assets from the CENTRAL profile (single source of truth)
    import shutil
    profile_assets = ENGINE_DIR.parent / "profile" / "assets"
    img_dir = Path(args.talk) / "assets" / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    data["assets"] = {}
    for f in sorted(profile_assets.iterdir()) if profile_assets.exists() else []:
        if not f.is_file() or f.suffix.lower() not in (".png", ".jpg", ".jpeg", ".svg"):
            continue
        shutil.copy2(f, img_dir / f.name)
        aid = f.stem
        data["assets"][aid] = {"file": f"assets/images/{f.name}", "prompt": "", "type": "provided"}
        print(f"  + {aid} ({f.name})")

    # ── Standard opener: slides 1-3 built from the central profile ──
    prof = _profile()
    projects = []
    proj_path = ENGINE_DIR.parent / "profile" / "projects.json"
    if proj_path.exists():
        projects = json.loads(proj_path.read_text()).get("projects", [])

    # Slide 1 — cover
    cover = {"title": args.title, "image": "squid-logo"}
    if args.subtext:
        cover["subtext"] = args.subtext
    data["slides"].append({"id": 1, "layout": "cover", "content": cover,
                           "title": args.title,
                           "notes": ["Title + name on screen", "No speech, let it land for 5 seconds"]})
    print("  slide 1: cover")

    # Slide 2 — bio (from profile.json)
    bio = _content_bio(argparse.Namespace(name=None, item=None, image=None, qr=None))
    data["slides"].append({"id": 2, "layout": "bio", "content": bio,
                           "title": prof.get("headline", "About me"),
                           "notes": ["Ex-CTO", "Builder and serial entrepreneur", "ADHD and obsessed with UX"]})
    print("  slide 2: bio (from profile.json)")

    # Slide 3 — what I'm building (columns from projects.json)
    # Project images were already copied from profile/assets above — just reference them.
    if projects:
        cols = []
        for p in projects[:3]:
            img_id = p.get("slide_image", "").split("/")[-1].rsplit(".", 1)[0]
            cols.append({"content": {"type": "image", "image": img_id,
                                     "subtext": p.get("subtext", p.get("tagline", ""))}})
        data["slides"].append({"id": 3, "layout": "columns",
                               "content": {"columns": cols, "width": "80%"},
                               "title": "What I'm building now",
                               "notes": ["I am deep in AI local"] + [f"{p['name']} — {p.get('tagline','')}" for p in projects[:3]]})
        print("  slide 3: what I'm building (from projects.json)")

    tj.save(args.talk, data)
    print(f"Initialized {talk_path} ({args.title!r})")


def cmd_add(args):
    data = tj.load(args.talk)
    content = _BUILDERS[args.layout](args)
    title = TITLE_OVERRIDE['value'] if args.layout == 'title-rows' else args.title
    TITLE_OVERRIDE['value'] = None
    slide = tj.add_slide(data, args.layout, content, title=title)
    data = _register_assets(data, content, Path(args.talk))
    if args.ai_notes:
        slide["ai_notes"] = args.ai_notes
    tj.validate(data)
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
    data = tj.load(args.talk)
    slide = tj.get_slide(data, args.slide)
    slide["layout"] = args.layout
    slide["content"] = _BUILDERS[args.layout](args)
    data = _register_assets(data, slide["content"], Path(args.talk))
    if args.title:
        slide["title"] = args.title
    if args.ai_notes:
        slide["ai_notes"] = args.ai_notes
    tj.validate(data)
    tj.save(args.talk, data)
    print(f"Slide {args.slide} → {args.layout}")


# ---------------------------------------------------------------------------
# Arg parsing — one subparser per layout
# ---------------------------------------------------------------------------

def _add_common(p):
    p.add_argument("--title", default=None, help="Slide title (the claim)")
    p.add_argument("--ai-notes", default=None, help="AI generator notes")


def _add_reveal(p):
    p.add_argument("--reveal", choices=["all", "step"], default=None,
                   help="Reveal mode (step = keypress reveals elements)")


def _add_cover_args(p):
    p.add_argument("--image", default=None, help="Logo asset id (default: squid-logo from engine chrome)")
    p.add_argument("--subtext", default=None, help="Dim line under the title")


def _add_bio_args(p):
    p.add_argument("--name", default=None, help="Speaker name (required)")
    p.add_argument("--item", action="append", help="Credential line (repeatable)")
    p.add_argument("--image", default=None, help="Avatar asset id (default: jf-avatar-crop from engine chrome)")
    p.add_argument("--qr", default=None, help="QR asset id (default: qr-linkedin)")


def _add_single_image_args(p):
    p.add_argument("--image", default=None, help="Image asset id (required)")
    p.add_argument("--width", default=None, help="Container width: auto or N%% (default 66%%)")
    _add_reveal(p)


def _add_columns_args(p):
    p.add_argument("--col", action="append",
                   help='Column spec (repeatable): "type=list;title=X;items=a|b|c" | '
                        '"type=image;image=ID;title=X;subtext=Y" | '
                        '"type=code;language=bash;text=..." | "type=paragraph;text=..."')
    p.add_argument("--weight", action="append", type=float,
                   help="Per-column relative weight, same order as --col")
    p.add_argument("--width", default=None, help="Container width: auto or N%% (default 66%%)")
    _add_reveal(p)


def _add_title_rows_args(p):
    p.add_argument("--row", action="append", help="A line (repeatable, max 4)")
    _add_reveal(p)


def _add_full_screen_args(p):
    p.add_argument("--image", default=None, help="Image asset id (required)")


def _add_code_steps_args(p):
    p.add_argument("--chunk", action="append", help="A chunk (repeatable)")
    p.add_argument("--language", default=None, help="highlight.js language (default text)")
    _add_reveal(p)


def _add_row_groups_args(p):
    def _seq_add(kind):
        class _Action(argparse.Action):
            def __call__(self, parser, namespace, values, option_string=None):
                LINE_SEQ.append(("line", values) if kind == "line" else ("new-group", None))
        return _Action

    p.add_argument("--line", dest="line", action=_seq_add("line"),
                   metavar='"style=code;text=hello"',
                   help="One row line (repeatable): 'style=title|code|subtle|text;text=...'")
    p.add_argument("--new-group", dest="new_group", nargs=0,
                   action=_seq_add("new-group"),
                   help="Start a new group (each group = one reveal step)")
    _add_reveal(p)


_LAYOUT_ARG_FUNCS = {
    "cover": _add_cover_args,
    "bio": _add_bio_args,
    "single-image": _add_single_image_args,
    "columns": _add_columns_args,
    "title-rows": _add_title_rows_args,
    "full-screen": _add_full_screen_args,
    "code-steps": _add_code_steps_args,
    "row-groups": _add_row_groups_args,
}


def main():
    # First pass: identify the verb + layout so we can build the right parser.
    raw = sys.argv[1:]
    if not raw or raw[0] in ("-h", "--help"):
        _print_top_help()
        return

    # Global --talk may appear before the verb; extract it here.
    talk_dir = None
    rest = []
    i = 0
    while i < len(raw):
        a = raw[i]
        if a == "--talk" and i + 1 < len(raw):
            talk_dir = raw[i + 1]
            i += 2
            continue
        if a.startswith("--talk="):
            talk_dir = a.split("=", 1)[1]
            i += 1
            continue
        rest.append(a)
        i += 1
    if not talk_dir and rest and rest[0] != "layouts":
        print("error: --talk is required (e.g. --talk talks/mcgill)", file=sys.stderr)
        sys.exit(2)

    if not rest or rest[0] in ("-h", "--help"):
        _print_top_help()
        return
    verb = rest[0]
    if verb in ("add", "set-layout"):
        layout = _flag_value(rest, "--layout")
        if not layout:
            print("error: --layout is required", file=sys.stderr)
            sys.exit(2)
        if layout not in LAYOUTS:
            print(f"error: unknown layout {layout!r} (choose from {', '.join(LAYOUTS)})",
                  file=sys.stderr)
            sys.exit(2)
        parser = _build_layout_parser(verb, layout)
        args = parser.parse_args(rest[1:])
        args.cmd = verb
        args.talk = talk_dir
    else:
        parser = _build_base_parser()
        args = parser.parse_args(rest)
        args.cmd = verb
        args.talk = talk_dir

    dispatch = {
        "init": cmd_init,
        "layouts": cmd_layouts,
        "remove": cmd_remove,
        "move": cmd_move,
        "show": cmd_show,
        "add": cmd_add,
        "set-layout": cmd_set_layout,
    }
    if args.cmd not in dispatch:
        print(f"error: unknown command {args.cmd!r}", file=sys.stderr)
        sys.exit(2)
    dispatch[args.cmd](args)


def _flag_value(argv, flag):
    for i, a in enumerate(argv):
        if a == flag and i + 1 < len(argv):
            return argv[i + 1]
        if a.startswith(flag + "="):
            return a.split("=", 1)[1]
    return None


def _build_base_parser():
    parser = argparse.ArgumentParser(prog="slide.py", description="Slide skill CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="Create a new empty talk.json")
    p.add_argument("--title", required=True)
    p.add_argument("--duration", type=int, help="Total talk duration in minutes")
    p.add_argument("--subtext", default=None, help="Cover subtext line, e.g. [Local AI|gold] + event name/year")

    p = sub.add_parser("layouts", help="Show the layout reference table")

    p = sub.add_parser("remove", help="Remove a slide")
    p.add_argument("--slide", type=int, required=True)

    p = sub.add_parser("move", help="Move a slide")
    p.add_argument("--from", dest="from_id", type=int, required=True)
    p.add_argument("--to", dest="to_pos", type=int, required=True)

    p = sub.add_parser("show", help="Inspect slides")
    p.add_argument("--slide", type=int, default=None)

    # add / set-layout are handled by _build_layout_parser (per-layout flags)
    p = sub.add_parser("add", help="Add a slide (see: slide.py layouts)")
    p.add_argument("--layout", required=True, choices=LAYOUTS)
    p.set_defaults(_passthrough=True)

    p = sub.add_parser("set-layout", help="Change a slide's layout/content")
    p.add_argument("--layout", required=True, choices=LAYOUTS)
    p.set_defaults(_passthrough=True)

    return parser


def _build_layout_parser(verb, layout):
    """Build a parser exposing ONLY the chosen layout's flags."""
    desc = f"{verb} a slide with layout '{layout}'"
    parser = argparse.ArgumentParser(prog=f"slide.py {verb} --layout {layout}",
                                     description=desc)
    parser.add_argument("--layout", default=layout, help=argparse.SUPPRESS)
    _add_common(parser)
    if verb == "set-layout":
        parser.add_argument("--slide", type=int, required=True,
                            help="Slide id to modify")
    _LAYOUT_ARG_FUNCS[layout](parser)
    return parser


def _print_top_help():
    print(__doc__)
    print("Commands: init · layouts · add · remove · move · show · set-layout")
    print("Run 'slide.py layouts' for the per-layout flag table.")


if __name__ == "__main__":
    main()
