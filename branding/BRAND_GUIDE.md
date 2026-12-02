# Malik Stewart — Personal Brand System

Version: 2.0 (2026-12-01)
Creative direction: Quiet Confidence
Status: Approved creative direction

**v2.0 changes, decided by Malik after reviewing v1.0 on his footage:**
- Palette changed to Onyx / Graphite / Sand / Linen (the v1.0 Ink/Midnight blue clashed with his skin tone; the
  earlier dark+yellow card look read as "AI").
- Visuals are **animated, narration-driven cards** (diagrams, icons and UI that build as he talks), not static
  editorial text cards, which felt boring. The editorial components remain available but are not the default.
- Captions are **bold word-by-word** (the original talking-head style he liked) with the spoken word on a Sand pill.
- No name badge / lower third at the open.
- **v2.1 (2026-12-01): Manila Sans Bold** (Malik's font, SIL OFL 1.1, © 2013 Rocketpayz) is the font for the word
  captions and all animated-card text (role `headline` in the tokens). Manrope, Playfair Display and IBM Plex Mono
  remain for the optional editorial components and phrase captions.
- **A/B palettes:** A (Onyx / Graphite / Sand / Linen) is the default; B (Espresso #392F28 / Honey #B68A45 /
  Oat #E8D7B8 / Cream #FAF5EB) is kept as a switchable alternative for testing (`"palette": "warm"` per video). In B,
  Honey is the accent (caption pill with Espresso text, 4.2:1, used only for bold large type); on light cards the
  accent is Honey deepened toward Espresso so Cream labels on it stay readable.

This is the human-readable source of truth. Machine-readable values live in `brand.tokens.json`; the
implementation notes at the end explain how the pipeline uses both.

## 1. Objective

A reusable, centralized branding template system for the video production workflow: videos that are visually
recognizable, consistent, sophisticated and less generic, without every video looking identical.

## 2. Brand identity

- Brand name: Malik Stewart
- Primary motto: Find joy in the work.
- Supporting principle: Do the work. Trust God with the outcome.

Brand philosophy: life has inherent worth; accomplishments do not determine the value of a life. We can
influence our future through the work we do today — creating, learning, healing, exercising, loving, rebuilding, or
persevering through difficult circumstances. Work toward desired outcomes with discipline and gratitude, understanding
that God ultimately controls the outcomes. Find joy in the opportunity to do the work rather than postponing
happiness until a result is achieved.

## 3. Brand personality

Quietly confident, intellectually curious, creative, ambitious, grounded, faith-centered, reflective, warm,
intentional, sophisticated.

A multidisciplinary creator who understands technology, entrepreneurship, storytelling and personal growth. Not
generic hustle culture, luxury entrepreneurship, corporate consulting, or aggressive tech-influencer branding.

## 4. Visual direction

Quiet Confidence combines modern editorial design, independent documentary filmmaking, minimalist graphic design,
understated sophistication, human-centered storytelling and restrained cinematic motion. Prioritize simplicity,
negative space, strong typography, readable contrast and consistent visual hierarchy.

## 5. Approved color palette

| Color | HEX | RGB | Role |
|---|---|---|---|
| Onyx | `#191919` | 25, 25, 25 | Primary dark background, dark text, caption outline |
| Graphite | `#626262` | 98, 98, 98 | Supporting shapes, panels, accent on light cards |
| Sand | `#D6CEC0` | 214, 206, 192 | The accent: highlights (caption pill), key shapes and secondary text on Onyx |
| Linen | `#F5F2EC` | 245, 242, 236 | Primary light background, light text, captions |

Approved text/background combinations (WCAG contrast ≥ 4.5): Linen on Onyx (15.7), Onyx on Linen, Sand on Onyx
(11.3), Onyx on Sand, Linen on Graphite (5.5), Graphite on Linen.

- Do not use Sand for text on Linen (too close to read); Sand on Linen is shapes only.
- Do not use Graphite and Onyx as a text pair (2.9).
- Because Sand sits close to Linen, a highlight is shown with a Sand **shape** (the caption pill) carrying Onyx
  text, not by recoloring Linen text to Sand.
- Do not introduce additional graphic accent colors without approval. Blends between two palette colors (tints for
  depth, muted labels) are allowed.
- Natural footage, photographs, the real PickleBatch product and third-party brand assets are exempt (cards keep
  their original third-party colors only in the non-brand presets).

## 6. Typography

| Typeface | Responsibility | Weights |
|---|---|---|
| Manila Sans (v2.1) | Spoken word captions and all animated-card text | Bold (700) |
| Playfair Display | Editorial headlines, opening titles, reflections, closing statements | 500, 600, Italic (selective emotional emphasis) |
| Manrope | Spoken captions, product explanations, labels, supporting text, functional graphics | 500, 600, 700 |
| IBM Plex Mono | Statistics, dates, technical details, chapter labels, documentary metadata | 400, 500 |

Use the actual typefaces from their official open-source distributions and keep their licences. Never silently
substitute fonts in final production renders.

## 7. Video output defaults

- Vertical (primary): 1080 × 1920, 9:16
- Landscape: 1920 × 1080, 16:9
- Square: 1080 × 1080, 1:1
- Frame rate: match the source where practical; 30 fps for generated compositions.

Use responsive layouts; never stretch a vertical template to another aspect ratio.

## 8. Typography scale (reference canvas 1080 × 1920)

Hero headline 96 px · Opening hook 88–112 px · Section title 72–88 px · Spoken captions 60 px ·
Supporting text 40 px · Lower-third name 44 px · Lower-third description 32 px · Metadata 28 px.

Scale proportionally for other resolutions with layout-specific adjustments. Wrap automatically and reduce font size
in a controlled way to prevent clipping.

## 9. Caption template

**Rule (Malik, 2026-12-01, v2.2): every caption and title over footage or photographs has a dark border** — an Onyx
outline around the letters (word captions 7 px, phrase captions and editorial/montage titles 5 px; tokens
`captions.textOutline`, `captions.phrase.outline`). It applies on top of any shadow or scrim.

Default (word mode): Manila Sans Bold (Manrope Bold before v2.1), uppercase, up to 3 words at a time (size 96 in the libass sense, as in the
original talking-head captions), Linen with a 7 px Onyx outline, the word being spoken on a rounded Sand pill in Onyx
that switches instantly with each word (a fade showed a ghosted double word). Vertical: centred at y 1435.

Optional phrase mode (`"caption_mode": "phrase"`): Manrope 600, 60 px, Linen, emphasis in Sand, max 2 lines,
4–8-word phrases, line height 1.15, letter spacing −0.02 em, centred, phrase fade with a subtle upward reveal
(~200 ms).

- Segment by meaning (phrases), not by animating every word.
- Emphasize only meaningful words or phrases.
- Use the Onyx outline (word mode) or a subtle shadow / Onyx scrim (phrase mode) for readability.
- Captions must not cover faces, important product details or platform interface elements.

## 10. Safe zones

Vertical 1080 × 1920 working defaults for essential text: top 240, bottom 350, left 90, right 170 px. These are
defaults, not platform guarantees; safe zones are configurable per format/platform and should be checked against
current platform interfaces.

## 11. Reusable components

**Default visuals (v2.0): animated cards.** The talking-head card library (`scripts/cards/`, e.g. workflow_auto,
app_schedule, one_to_many, tool_stack, auto_timeline, comment_app, energy_drain) drawn in the brand palette and
Manrope, dark (Onyx) by default or light (Linen) per card. They build with the narration and use calm motion.
New cards should follow the same approach: one idea per card, shapes and UI that animate on the spoken words, little
text.

The editorial components below remain available for occasional use (thumbnails, an end card, a stat that must be
exact), re-themed to the v2.0 palette:

- **OpeningTitle** — headline, optional subtitle, optional series name, optional episode number, light/dark, duration.
  Playfair Display for editorial stories; Manrope Bold for technical or product hooks.
- **SpokenCaption** — text, timing, highlighted words, position, theme, optional scrim. The caption system above.
- **LowerThird** — name, description, optional category, position, duration. Manrope primary; Plex Mono or Manrope
  secondary.
- **ProductCallout** — product name, optional product image, feature/benefit, optional description, optional
  disclosure. Clean editorial layout; preserve the real product's appearance and identity.
- **ChapterCard** — chapter number, title, optional description, theme, duration. Oversized editorial type,
  restrained metadata, ample negative space.
- **StatCard** — metric, value, supporting context, optional date or source. Clear numerical hierarchy. Never invent
  statistics.
- **TechnicalOverlay** — project name, status, optional code or screenshot, optional metadata. Onyx or Graphite
  background, Linen text, IBM Plex Mono for technical information.
- **EndCard** — brand name (default "Malik Stewart"), motto (default "Find joy in the work."), optional call to
  action, optional social handle, duration. Optional — never forced into every short-form video.
- **Thumbnail** — headline, optional subject image, optional category, theme, aspect ratio. Clear focal point, short
  readable headline, strong contrast.

## 12. Motion design

Intentional, cinematic, restrained. Fade 180–250 ms; text reveal 250–350 ms; chapter transition 250–400 ms; slow
push-in 1.00 → 1.04; easeOutCubic. Hard cuts when appropriate. Preserve natural pauses and emotional moments.
Avoid bouncing text, spinning graphics, unnecessary zooms, random emojis, distracting transitions and generic
animated gradients. Faster motion is allowed when it supports humor or product demonstrations.

## 13. Cinematography and color grading

Accurate, natural skin tones; natural or soft directional light; moderate contrast; preserved shadow detail;
controlled highlights; neutral or slightly cool editorial tones where appropriate while keeping natural warmth in skin
and human environments; subtle grain only when it serves the story. Never apply a heavy blue tint to match the
palette — the graphics complement the footage, they don't recolor the world.

## 14. Editorial content modes

Reflections · Build Log · Tools I Live By · Life in Motion · Made by Malik. All share the same tokens; they are not
separate visual identities.

## 15. Brand boundaries

The personal brand is separate from PickleBatch's product identity. Dedicated PickleBatch ads use PickleBatch's
branding (the existing `cinematic-landscape` / talking-head presets). When PickleBatch appears in personal content,
use Quiet Confidence but keep the real PickleBatch product and logo as they are. Never overwrite third-party product
identities. Disclose sponsorships, gifted products and affiliate relationships.

## 16. Quality assurance (before approving a final render)

Approved fonts load · only approved colors in generated graphics · readable at phone size · sufficient contrast ·
captions inside safe zones · no clipping or overflow · caption timing matches the audio · motion on-brand · natural
skin tones · third-party products accurate · layout fits its aspect ratio · branding serves the story.

The objective is recognizable creative consistency, not identical videos. Find joy in the work.

---

## Implementation notes (video-studio)

- **Tokens:** `branding/brand.tokens.json` is the only place brand values live. It is the approved JSON plus a few
  documented additions the renderer needs: `themes.*.surface/onSurface/decorative` (so both themes expose the same
  roles), `approvedTextPairs`, `landscapeSafeMargins` / `squareSafeMargins` (working defaults, like the vertical
  ones), and `grading.ffmpeg` (the neutral editorial grade and optional grain as ffmpeg filters).
- **Fonts:** `python3 branding/fetch_fonts.py` downloads the official files from Google Fonts' repository into
  `branding/fonts/source/` and builds one static TTF per approved weight, each with its own family name
  ("Manrope SemiBold", "Playfair Display Medium", ...) so every renderer picks exactly that weight. OFL licences are
  kept next to them. `branding/brand.py` raises if a font is missing — there is no fallback.
- **Scale:** sizes are authored for 1080 × 1920 and scaled by `min(width, height) / 1080`, so the short side drives
  type size in every format; each format has its own safe margins.
- **Components:** `branding/components/` — one module per component, drawing through `brand.Frame`, which only
  accepts palette names (no raw colors) and records every text box so tests can check safe zones and overflow.
- **Pipeline presets:** `brand-talking-head` (9:16), `brand-landscape` (16:9), `brand-square` (1:1). They set
  `"brand": true`; captions, grade, slow push and the animated-card style (`tokens.cards`, with `palette_lock` so
  cards replace hard-coded decorative colors with palette ones) then come from the tokens. Existing presets are
  unchanged and keep their original card colors.
- **Limitation:** the animated cards are laid out for 1080 × 1920; landscape/square brand videos currently get
  captions, grade and the editorial components only.
- **Usage for editing agents:** see the "Personal brand" section in `README.md` and `CLAUDE.md`.
