# Changelog

## 2026-12-12 — Hook variants; auto-cut and caption edge fixes

- `scripts/hook_variant.py`: builds a variant with a new hook (pulled from a Drive subfolder, transcribed and
  auto-cut) in front of an existing video's body, reusing the base cuts, hand fixes and caption fixes. Verified by
  rebuilding the Claude video editor V2 plan identically.
- `auto_cut.py`: a span counts as speech only if a word mostly falls inside it (a click under Whisper's stretched
  first word was kept as a 0.2 s cut).
- `captions.placed_words`: a stretched first word is kept when at least 0.1 s of it is after the cut (was 0.15 s,
  which dropped "You" after a tight cut).
- Edited `12-12-26-calude-video-editor` v1 (two stumbles cut by hand) and V2 (money-on-social-media hook).

## 2026-12-12 — Simple talking-head style

- `presets/talking-head-simple.json`: the new default for talking heads, by Malik's request: tight clean cuts and
  bold flat sans-serif word captions (Arial Black 96, black outline, yellow active word, bottom of frame), no B-roll,
  cards, music or sound effects. Existing presets are unchanged.
- `scripts/auto_cut.py`: writes edit.json from the audio: speech spans (silencedetect) that hold transcribed words,
  short pauses merged, longer ones cut, padded 0.08 s / 0.12 s, alternating punch-in on in-clip jump cuts.
  Tests in `tests/test_auto_cut.py`.
- First edit: `12-2-26-post-30days` v2-simple.

## 2026-12-02 — Captions skip punctuation-only words

- `captions.placed_words` skips Whisper "words" with no letters or digits (a lone "-" at a cut-off word showed as
  "DAYS STRAIGHT -"). Test added. Edited `12-2-26-post-30days` v1.

## 2026-12-01 — Dark caption outline everywhere; montage preview 2

- Brand v2.2: all caption/title text over footage or photos gets an Onyx outline (`brand.Frame.text` draws the
  stroke for text over footage; phrase captions get a 5 px ASS outline). Tests added.
- `montage.py`: several titles per photo (`titles` with `at`/`until`), `still_at` for checks.
- Origin to Graduation preview 2: grad video removed, "But then God said…" build-up on Rock Bottom from the bass
  swell (148.02), cut into the graduation photos on the bass drop (149.99), grad photos on the bass hits.

## 2026-12-01 — Music-driven montages

- `scripts/montage.py`: photo/video montage on the song clock (frame-exact cuts, 9:16 cover crop with subtle push,
  brand editorial titles with an Onyx scrim, HDR tone-mapping for clips, two-pass -14 LUFS song audio, `--stills`).
- First montage: Origin to Graduation preview 1 (Kanye West "24", cuts on measured phrases and bass hits).

## 2026-12-01 — Caption font switch and caption fixes

- Brand word captions: `caption_fonts` changes the caption font at a set time (per-font measuring, styles and pill
  metrics; captions split at the switch).
- `captions.placed_words` keeps a clip's first word when Whisper stretched it back to 0:00 before a tight cut
  (it used to drop "Hey", "Let", "First", ...).
- `captions.apply_fixes` keeps only the replaced word's trailing punctuation ("5 -9." → "5-to-9.", not "5-to-9-9.").
- Tests for all three. Edited `12-01-26-install-font-in-Claude` v1.

## 2026-12-01 — Brand font: Manila Sans Bold (v2.1)

- Added Manila Sans Bold (Malik's font, OFL) as role `headline`, renamed to its own family so libass can't fall back
  (the unrenamed file silently rendered captions in DejaVu Sans); `fetch_fonts.py --manila <file>` rebuilds it.
- Word captions and all animated-card text now use Manila Sans Bold (tokens `captions.role`, `cards.fonts`).
- Fixed the highlight-pill position for fonts whose OS/2 and hhea metrics differ (`libass_em_ratio`).
- Tests: libass selects Manila with no fallback; captions name Manila; licence present.

## 2026-12-01 — Split-screen comparison and caption fixes

- `scripts/split_compare.py`: `split_compare` card (speaker shrinks to a top strip, two videos rise side by side and
  play in sync, then the speaker grows back); hooked into `render_cards.py`.
- Brand word captions: `caption_y` time windows; fixed ASS tags that had lost their backslash in the Python source
  (`\an7`, `\fscx` became control characters); test added.
- New animated cards `chat_prompt` and `colorway_editor` (built for the A vs B video, unused there because the real
  screen footage was the better B-roll).
- First video in the personal brand: `12-01-26-personal-brand-A-vs-B` v1.

## 2026-12-01 — Switchable brand palettes (A/B)

- `brand.tokens.json` → `palettes`: `neutral` (A, default) and `warm` (B: Espresso / Honey / Oat / Cream), each with
  its colors, caption roles and card themes; `edit.json` `"palette"` picks one (`common.apply_brand`,
  `brand_card_style`, `brand_captions.write_words`).
- Tests run the animated cards in both palettes and themes and check caption/card contrast per palette.

## 2026-12-01 — Personal brand v2.0 (after Malik's review of v1.0)

- Palette changed to Onyx / Graphite / Sand / Linen (tokens, guide, components, tests).
- Brand visuals are the animated cards (`scripts/cards/`) in the palette and Manrope (`tokens.cards`,
  `common.brand_card_style`, per-card `"theme": "light"`); `palette_lock` swaps hard-coded decorative colors in
  auto_timeline, tool_stack and app_schedule for palette ones in brand presets only (original presets unchanged).
- Brand captions default to bold word-by-word captions with the spoken word on a Sand pill
  (`brand_captions.write_words`); the v1 phrase captions remain as `"caption_mode": "phrase"`.
- No name badge / lower third at the open. Editorial components kept as optional extras.
- Validation: brand test suite (palette, contrast, fonts, captions, animated cards in both themes, original card
  colors unchanged) and showcase renders pass.

## 2026-11-30 — Personal brand system (Quiet Confidence v1.0)

- Added `branding/`: canonical `BRAND_GUIDE.md`, `brand.tokens.json` (single source for palette, themes, type,
  motion, safe zones, grading), `fetch_fonts.py` (official Playfair Display / Manrope / IBM Plex Mono builds with
  OFL licences), `brand.py` (tokens, fonts, themes, formats, drawing with palette names only), nine components
  (OpeningTitle, SpokenCaption, LowerThird, ProductCallout, ChapterCard, StatCard, TechnicalOverlay, EndCard,
  Thumbnail) in light/dark and vertical/landscape/square, `render.py` (stills and clips), and brand compliance tests.
- Added presets `brand-talking-head`, `brand-landscape`, `brand-square` (`"brand": true`); existing presets unchanged.
- Pipeline: `common.apply_brand` fills brand presets from the tokens; `scripts/brand_captions.py` writes phrase-based
  brand captions (switching to the card's approved text color over full-frame cards); `render_cards.py` and
  `compose.py` accept `{"component": ...}` B-roll items.
- Earlier the same week: segment `hold` (freeze last frame), muted segments get no captions, Whisper vocabulary hint
  (`--vocab`, default PickleBatch).
- Validation: brand test suite and stills render pass; showcase edits rendered on real footage.
