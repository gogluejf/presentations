# Layout: bio

Speaker intro. Name, short list of identities, photo, optional QR code. Usually slide 2.

## What it renders
- Left column: circular photo + name below
- Right column: bulleted list (left-aligned)
- Optional QR image under the list
- Two-column flex; list items left-aligned even though columns are vertically centered

## Best at
- "Who am I and why listen" in one glance — photo builds trust, 3-6 identity lines build credibility

## Avoid for
- Any other use of a person's photo. More than ~6 list items → trim; this is a glance, not a CV.

## Content schema
```jsonc
{ "layout": "bio",
  "content": { "name": "JF René",
               "items": ["Tech Advisor", "Former CTO", "Builder"],
               "image": "jf-avatar-crop",     // asset id, circular crop
               "qr": "qr-linkedin" } }        // asset id, optional
```

## CLI args
```
slide.py --talk TALK add --layout bio --name "..." --item "..." [--item "..."]* [--image ASSET_ID] [--qr ASSET_ID]
```

## Mirego example (s2)
```jsonc
{ "id": 2, "layout": "bio",
  "content": { "name": "JF René",
               "items": ["Tech Advisor", "Former CTO", "Builder", "Entrepreneur", "OSS Enthusiast", "UX OCD"],
               "image": "jf-avatar-crop",
               "qr": "qr-linkedin" },
  "title": "My Background" }
```
