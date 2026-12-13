# video-studio

Pipeline for editing iPhone talking-head videos (and later cinematic) into postable cuts.

## Layout

- `scripts/` — the edit pipeline: pull from Drive, transcribe, cut, captions, B-roll, export
- `presets/` — saved styles per video type (talking head, cinematic, ...)
- `work/` — raw clips and renders, one folder per video (not committed)

## Flow

1. Record on iPhone (AE/AF lock on), upload clips to Drive: `Content/Talking Heads/<YYYY-MM-DD - title>/`
2. Pull into `work/` with rclone (`gdrive:` remote)
3. Transcribe (faster-whisper on the GPU), edit and render with ffmpeg
4. Push the final cut back to the same Drive folder under `_exports/`

## Running an edit

Each video gets `work/<name>/` with `raw/` clips and an `edit.json` (segments to keep, zoom per cut,
B-roll cards with start/end on the output timeline, caption fixes). The style lives in `presets/<preset>.json`.

```sh
V=work/11-24-26-outcomes
rclone copy "gdrive:video-studio-clips/11-24-26-outcomes" $V/raw   # pull clips
cd scripts
python3 transcribe.py ../$V                 # transcript.json (word timestamps, GPU; --device cpu fallback)
python3 show_timings.py ../$V               # words + pauses, for picking cuts
python3 render_segments.py ../$V            # base.mov: cuts, HDR->SDR, brightness match, punch-ins
python3 render_cards.py ../$V [--stills]    # cards/*.mov B-roll animations (or check/*.png previews)
python3 captions.py ../$V                   # captions.ass, word-by-word highlight
python3 pull_library.py                     # sync Drive music/ and sfx/ into library/ (when you add tracks)
python3 music_bed.py ../$V                  # audio/music_bed.wav: track looped, levelled under the voice, faded
python3 sfx_track.py ../$V                  # audio/sfx.wav: transition sound on every B-roll card
python3 compose.py ../$V                    # final.mp4: cards + captions + voice/music/sfx mix, NVENC export
rclone copyto ../$V/final.mp4 "gdrive:video-studio-clips/11-24-26-outcomes/_exports/11-24-26-outcomes_final.mp4"
```

B-roll cards are Python modules in `scripts/cards/` (one per card, `draw(canvas, t, dur)`). The default style is the
v1 cut of 11-24-26-outcomes, which the user prefers: fewer, longer cards that build with the narration, a 0.25s fade in
and out, and calm motion (`broll.motion` all zero). For a punchier edit, set `broll.motion` to
`{"punch": 0.16, "push": 0.05, "shake": 1, "headline_bounce": true}` and `transition` to 0 (the v2 cut).
v1 cards: probability, not_your_job, control_circle, high_low. v2 cards: chain_snap, reps_odds, stamp_not_your_job,
outside_control, inputs_core, too_high, too_low. PickleBatch cards (11-26-26): energy_drain, brand_reveal (jar icon +
wordmark), one_to_many (one video → Instagram/TikTok/YouTube), comment_app (CTA end card; wording via `params`),
workflow_auto (AUTO switch + RECORD/EDIT/POST), app_schedule (phone mockup with a schedule screen), tool_stack
(Claude/Python/FFmpeg/Whisper), auto_timeline (self-assembling edit timeline).
Per-card options in `edit.json`: `params` (wording, read by the card as `c.params`) and, in the pip layout,
`"grow_back": false` to keep the speaker in the corner through a closing card. Captions keep the larger v2 size and auto-split or shrink to fit
`max_width`.

## Styles (presets)

| Preset | Canvas | Look |
|---|---|---|
| `talking-head` | 1080x1920 | jump cuts with punch-ins, animated B-roll cards with a whoosh, word captions |
| `talking-head-simple` | 1080x1920 | **default from 2026-12-12**: tight clean cuts (`auto_cut.py`), Arial Black word captions with a black outline and yellow active word; no B-roll, cards, music or sound effects |
| `talking-head-pip` | 1080x1920 | same cuts/captions as `talking-head`, but on each card the speaker shrinks into a rounded top-left tile (and grows back) over a light dot-grid card; boxed white captions while a card is up (`pip_layout.py`, preset `broll.pip`) |
| `cinematic-landscape` | 1920x1080 | locked-off shots with a slow push (1.00 → 1.08 across each shot), hard cuts, film grade + vignette + light grain, smaller 5-word captions, fade from/to black, optional title cards, music-led |
| `brand-talking-head` | 1080x1920 | personal brand (Quiet Confidence v2): neutral grade, animated cards in Onyx/Graphite/Sand/Linen, bold word captions with a Sand highlight pill, no sound effects |
| `brand-landscape` | 1920x1080 | personal brand, 16:9: slow push 1.00 → 1.04, neutral grade, word captions (animated cards are vertical-only for now) |
| `brand-square` | 1080x1080 | personal brand, 1:1 |

## Simple style (`talking-head-simple`) — the current default for talking heads

Plain and fast: tight clean cuts, bold flat sans-serif word captions (Arial Black, size 96, 3 words, black 7 px
outline, spoken word in yellow, centred at y 1435), and nothing else: no B-roll, cards, music or sound effects.

```sh
V=work/<video>
rclone copy "gdrive:video-studio-clips/Talking Head/<folder>" $V/raw --exclude "_exports/**"
cd scripts
python3 transcribe.py ../$V            # then: python3 show_timings.py ../$V
python3 auto_cut.py ../$V              # edit.json: speech only, ~0.08 s before / ~0.12 s after the words,
                                       # pauses > 0.35 s cut out, alternating punch-in on in-clip jump cuts
# review show_timings.py: delete retakes / false starts from edit.json, add caption_fixes for misheard words
python3 render_segments.py ../$V && python3 captions.py ../$V && python3 compose.py ../$V
```
Cut settings live in the preset (`cuts.auto`: `pad_in`, `pad_out`, `max_gap`, `silence_db`, `min_silence`).

**Hook variants** (same body, new hook): put the new hook clips in a subfolder on Drive (e.g. `V3/` inside the
video's folder), then
```sh
python3 hook_variant.py ../work/<base> "Talking Head/<base folder>/V3" ../work/<base>-v3 --body-from IMG_3326
python3 render_segments.py ../work/<base>-v3 && python3 captions.py ../work/<base>-v3 && python3 compose.py ../work/<base>-v3
```
The body keeps the base video's cuts and hand fixes exactly; only the hook is transcribed and auto-cut. Check the
hook's words (`show_timings.py ../work/<base>-v3/hook-only`) for retakes and misheard words before rendering.

## Montages (`scripts/montage.py`)

Music-driven photo/video montages timed on the song's own clock: `work/<montage>/montage.json` lists the song, the
song section (`start`/`end`), and items that tile it exactly (`photo` or `video`, `from`/`to` in song seconds,
optional `crop`, `anchor`, `push`, `title {text, y, at}`; video items take `src_in`, `speed`, `hdr`). Photos are
cover-cropped to 9:16 with a subtle push; titles are brand editorial titles (Playfair Display in Linen on a soft Onyx
scrim); audio is the song section at -14 LUFS. Find cut points from the audio itself (vocal-band rises for phrases,
low-band rises for beats, Whisper word times to name the phrases) and record them in `timing_notes`.
`python3 scripts/montage.py work/<montage>/ --stills` renders one frame per item for framing checks.
HEIC photos need `pillow-heif` (`pip install --user pillow-heif`).

## Personal brand (Quiet Confidence)

The personal brand lives in `branding/`: `BRAND_GUIDE.md` (source of truth), `brand.tokens.json` (every color, font,
size, motion and safe-zone value), `fonts/` (built by `python3 branding/fetch_fonts.py`), `components/`, `tests/`.
It is separate from PickleBatch: dedicated PickleBatch ads keep using `cinematic-landscape` / `talking-head`.

"Edit this with my personal brand" means: use a `brand-*` preset that matches the output format, then
- captions come out automatically as bold word captions (Manila Sans Bold, uppercase, ≤3 words, Linen with an Onyx
  outline, the spoken word on a Sand pill). Animated cards use Manila Sans Bold too. The font file is committed in
  `branding/fonts/` with its OFL licence; rebuild it with `python3 branding/fetch_fonts.py --manila <ManilaSansBld.otf>`. `"caption_mode": "phrase"` in `edit.json` switches to editorial phrase
  captions (with optional `"emphasis"` and `"caption_scrim"`).
- graphics are the **animated cards** from `scripts/cards/`, exactly as in `talking-head` edits, plus an optional
  `"theme": "light"` per card (default dark/Onyx):
  ```json
  {"card": "app_schedule", "start": 9.8, "end": 12.9, "theme": "light"}
  ```
  The brand preset recolors them to the palette (`palette_lock`). Don't open with a name badge / lower third.
- **Side-by-side comparison** (`scripts/split_compare.py`): a broll item `{"card": "split_compare", "start", "end",
  "a": "work/<A>/final.mp4", "b": "work/<B>/final.mp4", "from": 4.6, "labels": [...]}` shrinks the speaker into a
  strip at the top while the two videos rise up next to each other and play in sync (muted), then grows back. Pair it
  with `"caption_y": [{"start", "end", "y": 575}]` so captions sit in the speaker strip meanwhile.
- **Caption font over time** (e.g. a font reveal): `"caption_fonts": [{"at": 0, "role": "functional"},
  {"at": 38.55, "role": "headline"}]` shows Manrope Bold until 38.55 s, then Manila Sans Bold; a caption never spans
  the switch.
- **Real B-roll first:** when a clip is already screen or product footage (e.g. a phone filming the monitor), let it
  play under the captions instead of covering it with an animated card.
- **Palette switch** (A/B testing): `"palette": "neutral"` (A: Onyx / Graphite / Sand / Linen, the default) or
  `"palette": "warm"` (B: Espresso / Honey / Oat / Cream, Honey highlight pill) in `edit.json` recolors the animated
  cards and word captions; everything else stays identical. Palettes live in `brand.tokens.json` → `palettes`.
  The editorial components and phrase captions use the default palette only.
- occasional editorial components (thumbnails, an exact stat, an end card) go in `broll` by name:
  ```json
  {"component": "ChapterCard", "start": 16.3, "end": 18.6, "theme": "light",
   "params": {"number": 2, "title": "An internal tool.", "description": "Built with Claude and Python."}}
  ```
  Components: `OpeningTitle` (headline, subtitle, series, episode, style editorial|technical), `LowerThird` (name,
  description, category, position), `ProductCallout` (product, feature, image, description, category, disclosure),
  `ChapterCard` (number, title, description), `StatCard` (metric, value, context, source, date — real numbers
  only), `TechnicalOverlay` (project, status, code or screenshot, meta, date, background onyx|graphite), `EndCard`
  (name, motto, cta, handle — optional, never automatic), `SpokenCaption` (preview of the caption look), `Thumbnail`
  (headline, image, category — a still). Overlays (LowerThird, SpokenCaption) render with transparency over the
  footage; the rest are full-frame cards. Add `"overlay": true` to draw a card over footage instead.
- The ASS `titles` list is not used with brand presets: use a card or `EndCard`.
- Thumbnails / stills: `python3 branding/render.py stills` (every component × format × theme into
  `branding/previews/`), or `python3 branding/render.py clip <Component> --format vertical --theme light
  --params '{...}' --out x.mov`.
- Check: `python3 -m pytest -q branding/tests` (palette-only graphics, approved text pairs, contrast, fonts loaded
  by libass with no fallback, no overflow, text inside safe zones, caption phrasing).

Cinematic `edit.json` extras:
- `segments[].anchor`: `[x, y]` is the point the push heads toward. Use y ≈ 0 when the head is near the top of the frame.
- `segments[].volume`: e.g. 0 for a B-roll hold played under music only (muted segments get no captions).
- `segments[].hold`: seconds to freeze the last frame (the slow push keeps moving), e.g. to give an end title room
  when the empty shot is short.
- Cut spacing: aim for ~0.15s before the first word and ~0.22s after the last (vid1's spacing, which the user prefers).
  Use silencedetect onsets rather than Whisper's word times at the edges — Whisper often stretches the first word
  back over the pause. `work/pad_check.py <video_dir>` measures it.
- `titles`: `[{"text", "sub", "start", "end"}]` for centred title cards with fades.

A real B-roll shot is just another segment that points at its clip.

Every edited version goes in `experiments.csv` (style, preset, Drive export). Add posting date and metrics there
to compare styles.

## Music and transition sounds

Library in Drive: `video-studio-clips/music/<mood>/<track>` and `video-studio-clips/sfx/<name>`, synced to `library/`.

- **Music** runs only when `edit.json` has a `"music"` block:
  `{"track": null, "mood": "calm", "rotate": "cycle", "level": 5, "start": null}`.
  - `track`: names a file (stem). Otherwise the track comes from the `mood` folder (all of `music/` if unset).
  - `rotate`: `cycle` plays the least recently used track (1-2-3-4...), `same` repeats the mood's last track.
  - `library/music_log.json` remembers each video's track, so re-renders keep their song.
  - `level`: the CapCut/Instagram slider feel (3 quiet ... 8 present), mapped to dB under the voice
    (3 → 26, 5 → ~23, 8 → 18) and measured per track, so loud and quiet masters land the same.
  - The music lifts `pause_lift_db` in real pauses (≥0.5s), skips a silent intro, loops with a crossfade, and
    fades in and out.
- **Transition sound** on every B-roll card by default (`preset.sfx.in = "whoosh"`), its loudest moment on the cut,
  `under_voice_db` below the voice. Uses `library/sfx/whoosh.*` if present, otherwise a built-in synthesised whoosh.
  Override per video with `"sfx": {"in": "<name>", "out": "<name or null>"}`.

## Known limitations

- HDR tone-mapping runs on the CPU and is the slowest step (~2 min for ~50s of 1080p footage).
- Music mood is picked from folder/file names (and the editor's read of the script). Tracks aren't analysed for mood.
- The cinematic segment render is slower (~4 min for 40s): the per-frame zoom runs at 2x resolution on the CPU.
- Voice chain (both presets) is sample E, chosen by ear from `voice_ab.py` samples on 2026-11-26: a light
  `afftdn=nr=6:nf=-45` plus presence EQ (−2.5 dB at 300 Hz, +3 dB at 3.5 kHz). The earlier heavy `afftdn=nf=-25`
  gated the background unevenly (4.8 dB unevenness vs 1.2) and sounded robotic. Don't make it stronger without
  another A/B (`python3 voice_ab.py ../work/<video>`).
- Final loudness is two-pass and linear (one steady gain to -14 LUFS); `music_bed.py` corrects the music once against
  the measured level under speech, so it lands on target (picklebatch-vid1 v2: 24.4 vs 24.4 dB).

## Tools (WSL Ubuntu-22.04)

- ffmpeg 4.4.2, faster-whisper, rclone (`~/.local/bin`), RTX 3060
