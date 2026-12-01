# video-studio

Malik's video editing pipeline (see `README.md` for the flow, presets and per-video `edit.json`).

## Personal Brand Compliance

Before creating, modifying, or rendering any personal-brand video, thumbnail, caption, motion graphic, or visual asset:

1. Read the canonical `branding/BRAND_GUIDE.md`.
2. Load `branding/brand.tokens.json` (the `brand-*` presets and `branding/brand.py` already do this).
3. Reuse existing branding components (`branding/components/`) whenever possible.
4. Do not independently invent new colors, fonts, or visual styles.
5. Validate the final output against the brand guide (`python3 -m pytest -q branding/tests`, plus a visual check
   of frames).
6. Report any necessary deviations before treating them as permanent changes.

The canonical branding system is Quiet Confidence, version 2.0 (palette Onyx / Graphite / Sand / Linen; animated
narration-driven cards; bold word captions with a Sand highlight pill; Manila Sans Bold for captions and card text
(v2.1); no name badge at the open). Brand motto:
Find joy in the work.

Maintain a clear separation between Malik Stewart's personal brand and PickleBatch's product branding: PickleBatch
ads use the existing `cinematic-landscape` / `talking-head` presets; personal content uses `brand-*` presets and keeps
the real PickleBatch product and logo unaltered when it appears.

Existing styles (`talking-head`, `talking-head-pip`, `cinematic-landscape`) must not be overwritten by brand work.
