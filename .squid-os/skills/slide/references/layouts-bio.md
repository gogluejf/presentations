# Layout: bio

Speaker intro: name, credential list, photo, and a QR code — two columns (list left, media right).

## What it renders
- `.cols.bio-cols` — two flex columns, space-between
- **Left column** (`list-col`): `<ul>` of credentials (32px, left-aligned) from `content.items`
- **Right column** (`media-col`): side-by-side media row (`.s2-media`, gap 48px):
  - optional avatar `<img class="avatar">` (40vh tall, circular crop) from `content.image`
  - optional QR box from `content.qr`: the QR image (24vh) with the speaker's NAME under it (`.s2-name`, 28px)
- Optional `h2.tl-title` top-center from the slide `title` field

## Options (full list)
| Where | Key | Values | Default | Effect |
|---|---|---|---|---|
| content | `name` | text | required* | shown under the QR (*schema requires it; can be "") |
| content | `items` | list | — | credential bullets (markup ok) |
| content | `image` | asset id | — | circular avatar |
| content | `qr` | asset id | — | QR code (repo/site/linkedin) |
| slide | `title` | text | — | title above (often "About Me" or omitted) |

At least one of `image`/`qr` should be set, otherwise the right column is empty.

## Best at
- Slide 2: who you are, proof points, where to find you
- Any speaker intro with photo + links

## Avoid for
- A person's photo used as content elsewhere → `single-image` / `columns`
- No photo and no QR → just a list, use `title-rows`

## Content schema
```jsonc
{ "layout": "bio",
  "content": {
    "name": "Goglue",
    "items": ["OSS maintainer · 12 yrs", "Local AI since 2023", "Built Squid-OS"],
    "image": "goglue-avatar",
    "qr": "qr-squid-os" },
  "title": "Who I Am" }
```

## CLI args
```
slide.py --talk TALK add --layout bio \
  --name "Goglue" \
  --item "OSS maintainer" --item "Local AI since 2023" \
  [--image goglue-avatar] [--qr qr-squid-os] [--title "Who I Am"]
```

## Mirego example (s2)
```jsonc
{ "id": 2, "layout": "bio",
  "content": {
    "name": "Goglue",
    "items": ["Squid-OS author", "Rig-Stack author", "Local-first everything"],
    "image": "goglue-avatar",
    "qr": "qr-squid-os" },
  "title": "" }
```
