"""Shared talk.json access layer.

All skill scripts import this module. No skill writes talk.json raw.
Validate-after-write is enforced here.
"""

import json
import os
import sys
from pathlib import Path

try:
    import jsonschema
except ImportError:
    print("ERROR: pip install jsonschema", file=sys.stderr)
    sys.exit(1)

# --- Paths -------------------------------------------------------------------

ENGINE_DIR = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ENGINE_DIR / "schema" / "talk.schema.json"


def _load_schema():
    with open(SCHEMA_PATH) as f:
        return json.load(f)


_SCHEMA = None


def get_schema():
    global _SCHEMA
    if _SCHEMA is None:
        _SCHEMA = _load_schema()
    return _SCHEMA


# --- Core operations ---------------------------------------------------------


def load(talk_dir):
    """Load and validate talk.json from a talk directory."""
    path = Path(talk_dir) / "talk.json"
    if not path.exists():
        raise FileNotFoundError(f"No talk.json in {talk_dir}")
    with open(path) as f:
        data = json.load(f)
    validate(data)
    return data


def save(talk_dir, data):
    """Validate then write talk.json. Rejects invalid data."""
    validate(data)
    path = Path(talk_dir) / "talk.json"
    with open(path, "w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def validate(data):
    """Validate talk data against the schema. Raises on failure."""
    schema = get_schema()
    jsonschema.validate(instance=data, schema=schema)


def new_talk(title, duration=None):
    """Return a minimal valid talk structure."""
    data = {
        "title": title,
        "slides": []
    }
    if duration:
        data["duration"] = duration
    return data


# --- Slide CRUD helpers ------------------------------------------------------


def get_slide(data, slide_id):
    """Get a slide by id. Raises KeyError if not found."""
    for s in data["slides"]:
        if s["id"] == slide_id:
            return s
    raise KeyError(f"Slide {slide_id} not found")


def add_slide(data, layout, content, title=None):
    """Append a new slide with auto-incremented id. Returns the new slide."""
    next_id = max((s["id"] for s in data["slides"]), default=0) + 1
    slide = {"id": next_id, "layout": layout, "content": content}
    if title:
        slide["title"] = title
    data["slides"].append(slide)
    validate(data)
    return slide


def remove_slide(data, slide_id):
    """Remove a slide by id. Revalidates."""
    before = len(data["slides"])
    data["slides"] = [s for s in data["slides"] if s["id"] != slide_id]
    if len(data["slides"]) == before:
        raise KeyError(f"Slide {slide_id} not found")
    validate(data)


def move_slide(data, from_id, to_position):
    """Move slide from its current position to to_position (0-indexed)."""
    slides = data["slides"]
    idx = next(i for i, s in enumerate(slides) if s["id"] == from_id)
    item = slides.pop(idx)
    slides.insert(to_position, item)
    validate(data)


# --- Demo helpers ------------------------------------------------------------


def add_demo(data, slide_id, name, prompts=None):
    """Add a demo to a slide. Returns the demo dict."""
    slide = get_slide(data, slide_id)
    demo = {"name": name, "prompts": prompts or []}
    slide.setdefault("demos", []).append(demo)
    validate(data)
    return demo


def add_prompt(data, slide_id, demo_index, prompt_text):
    """Append a verbatim prompt to a demo. Never modifies existing prompts."""
    slide = get_slide(data, slide_id)
    demos = slide.get("demos", [])
    if demo_index < 0 or demo_index >= len(demos):
        raise IndexError(f"Demo index {demo_index} out of range (0..{len(demos)-1})")
    demos[demo_index]["prompts"].append(prompt_text)
    validate(data)


# --- Notes helpers -----------------------------------------------------------


def set_notes(data, slide_id, notes_list):
    """Replace speaker notes for a slide (list of strings)."""
    slide = get_slide(data, slide_id)
    slide["notes"] = notes_list
    validate(data)


def add_note(data, slide_id, line):
    """Append one speaker note line."""
    slide = get_slide(data, slide_id)
    slide.setdefault("notes", []).append(line)
    validate(data)


# --- Asset helpers -----------------------------------------------------------


def assign_asset(data, slide_id, asset_ref):
    """Assign an asset reference to a slide.

    Refs are stored relative to <talk>/assets/ (e.g. 'images/foo.png').
    Leading 'assets/' or any path up to and including '/assets/' is stripped
    so the convention cannot drift. Duplicate refs are ignored.
    Existence is checked by build.py validate (it knows the talk dir).
    """
    ref = asset_ref
    marker = "/assets/"
    if marker in ref:
        ref = ref.split(marker, 1)[1]
    elif ref.startswith("assets/"):
        ref = ref[len("assets/"):]
    slide = get_slide(data, slide_id)
    assets = slide.setdefault("assets", [])
    if ref not in assets:
        assets.append(ref)
    validate(data)


# --- Marker validation -------------------------------------------------------

import re

MARKER_PATTERNS = [
    re.compile(r'==([^=]+)=='),           # gold highlight
    re.compile(r'\[([^\]]+)\|(\w+)\]'),   # [word|color]
    re.compile(r'`([^`]+)`'),             # code
]

VALID_COLORS = {"gold", "orange", "green", "red", "dim"}


def check_markers(text):
    """Validate text markers. Returns list of errors (empty = OK)."""
    errors = []
    for m in re.finditer(r'\[([^\]]+)\|(\w+)\]', text):
        color = m.group(2)
        if color not in VALID_COLORS:
            errors.append(f"Unknown color '{color}' in marker [{m.group(1)}|{color}]")
    # Unmatched == (odd count)
    if text.count('==') % 2 != 0:
        errors.append("Unmatched '==' marker (odd count)")
    return errors


def check_all_markers(data):
    """Walk all text fields in a talk, validate markers. Returns {slide_id: [errors]}."""
    results = {}
    for slide in data.get("slides", []):
        sid = slide.get("id", "?")
        texts = _collect_texts(slide)
        for t in texts:
            errs = check_markers(t)
            if errs:
                results.setdefault(sid, []).extend(errs)
    return results


def _collect_texts(obj):
    """Recursively collect all string values from a nested dict/list."""
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _collect_texts(v)
    elif isinstance(obj, list):
        for item in obj:
            yield from _collect_texts(item)
