"""Brand compliance tests for Quiet Confidence: tokens, fonts, colors, contrast, safe zones, overflow, captions.

Run: python3 -m pytest -q branding/tests
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from fontTools.ttLib import TTFont
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
STUDIO = ROOT.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(STUDIO / "scripts"))

import components  # noqa: E402
from brand import (ASS_FAMILY, FONT_FILES, PALETTE, TOKENS, BrandError, Frame, contrast, fmt,  # noqa: E402
                   font_path, text_pair_ok)

FORMATS = list(TOKENS["canvas"]["formats"])
PALETTE_ARR = np.array(list(PALETTE.values()), dtype=float)


# tokens and palette -----------------------------------------------------------------------------------------------
def test_palette_is_the_approved_four():
    assert TOKENS["colors"] == {"onyx": "#191919", "graphite": "#626262", "sand": "#D6CEC0", "linen": "#F5F2EC"}


def test_themes_only_use_palette_colors():
    allowed = {v.upper() for v in TOKENS["colors"].values()}
    for name, roles in TOKENS["themes"].items():
        assert {v.upper() for v in roles.values()} <= allowed, name


@pytest.mark.parametrize("fg,bg", TOKENS["approvedTextPairs"])
def test_approved_pairs_are_readable(fg, bg):
    assert contrast(PALETTE[fg], PALETTE[bg]) >= 4.5, f"{fg} on {bg}"


def test_forbidden_pairs_are_rejected():
    assert not text_pair_ok("sand", "linen") and not text_pair_ok("linen", "sand")
    assert not text_pair_ok("graphite", "onyx") and not text_pair_ok("onyx", "graphite")
    fr = Frame(fmt("vertical"), "light")
    with pytest.raises(BrandError):
        fr.text("x", 100, 100, 40, "sand", on="linen")


def test_text_over_footage_gets_the_dark_outline():
    """Malik (2026-12-01): every caption/title over footage or photos has a dark border for visibility."""
    fr = Frame(fmt("vertical"), "dark", transparent=True)
    fr.text("Burned out", 540, 900, 64, "linen", role="display", shadow=True)
    a = np.asarray(fr.to_image())
    onyx = np.all(np.abs(a[..., :3].astype(int) - PALETTE["onyx"]) < 12, axis=-1) & (a[..., 3] > 200)
    assert onyx.sum() > 500  # opaque Onyx stroke pixels around the letters
    assert TOKENS["captions"]["textOutline"]["color"] == "onyx"


def test_phrase_captions_have_the_outline_too(tmp_path):
    import brand_captions as bc
    from common import apply_brand
    preset = json.loads((STUDIO / "presets" / "brand-talking-head.json").read_text())
    apply_brand(preset)
    out = tmp_path / "p.ass"
    bc.write_phrases({}, preset, _words("we gonna be okay"), out)
    style = next(ln for ln in out.read_text().splitlines() if ln.startswith("Style: Brand,"))
    assert float(style.split(",")[16]) >= 4 and style.split(",")[15] == "1"  # BorderStyle 1, Onyx outline


def test_unknown_colors_are_rejected():
    fr = Frame(fmt("vertical"), "dark")
    with pytest.raises(BrandError):
        fr.rect((0, 0, 10, 10), "red")


def test_components_have_no_raw_colors_or_font_files():
    raw = re.compile(r"#[0-9a-fA-F]{6}\b|\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}\s*\)|\.ttf|\.otf")
    for path in (ROOT / "components").glob("*.py"):
        assert not raw.search(path.read_text()), f"hard-coded color or font in {path.name}"


# fonts ------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("key", list(FONT_FILES))
def test_brand_fonts_present_with_their_own_family(key):
    role, weight, italic = key
    font = TTFont(font_path(role, weight, italic))
    family = font["name"].getDebugName(1)
    assert family == ASS_FAMILY[(role, weight)]
    assert font["OS/2"].usWeightClass == weight
    assert (font["OS/2"].fsSelection & 1) == italic


def test_unapproved_weight_is_rejected():
    with pytest.raises(BrandError):
        font_path("functional", 800)


def test_font_licences_are_kept():
    for fam in ("PlayfairDisplay", "Manrope", "IBMPlexMono", "ManilaSans"):
        assert (ROOT / "fonts" / f"{fam}-OFL.txt").exists()


@pytest.mark.parametrize("family,ps", [("Manrope SemiBold", "ManropeSemiBold"), ("Manila Sans Bold", "ManilaSansBold")])
def test_libass_selects_the_brand_font_without_fallback(tmp_path, family, ps):
    """Burn a one-line ASS with ffmpeg and read libass's font selection log: it must resolve to our font file
    (an unrenamed Manila Sans fell back to DejaVu Sans silently)."""
    ass = tmp_path / "t.ass"
    ass.write_text("[Script Info]\nPlayResX: 640\nPlayResY: 360\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, "
                   f"PrimaryColour, Bold, Italic, Alignment\nStyle: B,{family},40,&H00FFFFFF,0,0,2\n\n"
                   "[Events]\nFormat: Layer, Start, End, Style, Text\nDialogue: 0,0:00:00.00,0:00:01.00,B,Hello\n")
    res = subprocess.run(["ffmpeg", "-v", "verbose", "-f", "lavfi", "-i", "color=c=black:s=640x360:d=0.2",
                          "-vf", f"subtitles={ass}:fontsdir={ROOT / 'fonts'}", "-f", "null", "-"],
                         capture_output=True, text=True)
    # libass reports the PostScript name of the face it picked; our fonts each have a unique one
    picks = re.findall(rf"fontselect: \({re.escape(family)}[^)]*\) -> ([^,\s]+)", res.stderr)
    assert picks and set(picks) == {ps}, res.stderr[-1500:]


# components: layout, overflow, safe zones, colors -----------------------------------------------------------------
def _render(name, format_name, theme):
    mod = components.module(name)
    params = dict(mod.SAMPLE)
    params.pop("image", None)  # keep the palette check about graphics only (images are exempt)
    t = min(mod.DEFAULT_DURATION - 0.4, 1.6)
    return mod, components.render_frame(name, format_name, theme, t, mod.DEFAULT_DURATION, params)


CASES = [(n, f, th) for n in components.NAMES for f in FORMATS
         for th in (["dark"] if components.module(n).OVERLAY else ["light", "dark"])]


@pytest.mark.parametrize("name,format_name,theme", CASES)
def test_text_fits_and_stays_in_safe_zone(name, format_name, theme):
    _, fr = _render(name, format_name, theme)
    x0, y0, x1, y1 = fr.fmt.safe
    for tb in fr.boxes:
        assert not tb.overflow, f"'{tb.text}' overflows"
        if tb.essential:
            bx0, by0, bx1, by1 = tb.box
            assert bx0 >= x0 - 1 and bx1 <= x1 + 1 and by0 >= y0 - 1 and by1 <= y1 + 1, \
                f"'{tb.text}' {tuple(round(v) for v in tb.box)} outside safe {fr.fmt.safe}"


@pytest.mark.parametrize("name,format_name,theme",
                         [c for c in CASES if not components.module(c[0]).OVERLAY and c[0] != "Thumbnail"])
def test_cards_keep_the_caption_band_clear_and_text_apart(name, format_name, theme):
    _, fr = _render(name, format_name, theme)
    boxes = [b for b in fr.boxes if b.essential]
    for b in boxes:
        assert b.box[3] <= fr.content_bottom + 1, f"'{b.text}' sits in the caption band"
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            ax0, ay0, ax1, ay1 = a.box
            bx0, by0, bx1, by1 = b.box
            assert ax1 <= bx0 or bx1 <= ax0 or ay1 <= by0 or by1 <= ay0, f"'{a.text}' overlaps '{b.text}'"


@pytest.mark.parametrize("format_name", FORMATS)
def test_technical_overlay_code_stays_in_its_panel(format_name):
    mod, fr = _render("TechnicalOverlay", format_name, "dark")
    code = [b for b in fr.boxes if b.text in mod.SAMPLE["code"]]
    meta = [b for b in fr.boxes if b.text in mod.SAMPLE["meta"]]
    assert len(code) == len(mod.SAMPLE["code"])
    assert max(b.box[3] for b in code) < min(b.box[1] for b in meta)


def _off_palette_share(img: np.ndarray, palette: np.ndarray = PALETTE_ARR) -> float:
    """Share of pixels that are neither a palette color nor a blend of two palette colors (anti-aliasing)."""
    px = img.reshape(-1, 3).astype(float)
    best = np.full(len(px), np.inf)
    for i in range(len(palette)):
        for j in range(i, len(palette)):
            a, b = palette[i], palette[j]
            d = b - a
            k = 0.0 if not d.any() else np.clip(((px - a) @ d) / (d @ d), 0, 1)
            proj = a + np.outer(k, d) if d.any() else np.broadcast_to(a, px.shape)
            best = np.minimum(best, np.linalg.norm(px - proj, axis=1))
    return float((best > 6).mean())


@pytest.mark.parametrize("name,format_name,theme",
                         [c for c in CASES if not components.module(c[0]).OVERLAY and c[1] == "vertical"])
def test_cards_use_only_brand_colors(name, format_name, theme):
    _, fr = _render(name, format_name, theme)
    img = np.asarray(fr.to_image().convert("RGB").resize((270, 480), Image.BOX))
    assert _off_palette_share(img) < 0.01


def test_overlays_are_transparent_outside_their_graphics():
    _, fr = _render("LowerThird", "vertical", "dark")
    alpha = np.asarray(fr.to_image())[..., 3]
    assert alpha[0, 0] == 0 and (alpha > 0).mean() < 0.15


def test_stat_card_refuses_to_invent_numbers():
    with pytest.raises(BrandError):
        components.render_frame("StatCard", "vertical", "dark", 1.0, 3.0, {"metric": "Views", "context": "x"})


# captions -----------------------------------------------------------------------------------------------------------
def _words(text, gap=0.25):
    out, t = [], 0.0
    for w in text.split():
        out.append({"w": w, "s": t, "e": t + 0.3})
        t += 0.3 + gap
    return out


def test_brand_captions_are_phrases_within_two_lines(tmp_path):
    import brand_captions as bc
    from common import apply_brand
    preset = json.loads((STUDIO / "presets" / "brand-talking-head.json").read_text())
    apply_brand(preset)
    words = _words("Life has inherent worth and our accomplishments do not determine the value of our lives. "
                   "We have the opportunity to influence our future through the work we do today, so find joy "
                   "in the work.")
    out = tmp_path / "c.ass"
    bc.write_phrases({"emphasis": ["joy"]}, preset, words, out)
    text = out.read_text()
    assert "Style: Brand,Manrope SemiBold," in text
    f = fmt("vertical")
    m = bc.Measure(60 * f.scale, -0.02 * 60 * f.scale)
    max_w = f.safe[2] - f.safe[0]
    for g in bc.phrases(words, m, max_w):
        assert len(g) <= TOKENS["captions"]["phrase"]["targetWordsPerPhrase"][1]
        lines = bc.split_lines([w["w"] for w in g], m, max_w)
        assert len(lines) <= 2 and all(m.width(ln) <= max_w for ln in lines)
    assert "\\c&H00C0CED6" in text  # emphasis in Sand
    ys = [int(y) for y in re.findall(r"\\move\(\d+,\d+,\d+,(\d+)", text)]
    assert ys and max(ys) <= f.safe[3] + 4 and min(ys) >= f.safe[1]


def test_captions_switch_to_card_colors_over_full_frame_cards(tmp_path):
    import brand_captions as bc
    from common import apply_brand
    preset = json.loads((STUDIO / "presets" / "brand-talking-head.json").read_text())
    apply_brand(preset)
    words = _words("we finally finish editing and then realize the job is not done yet today")
    edit = {"emphasis": ["job"], "broll": [
        {"component": "ChapterCard", "start": 1.0, "end": 3.0, "theme": "light"},
        {"component": "LowerThird", "start": 3.0, "end": 5.0}]}  # an overlay: captions stay on-footage style
    out = tmp_path / "c.ass"
    bc.write_phrases(edit, preset, words, out)
    events = [ln for ln in out.read_text().splitlines() if ln.startswith("Dialogue")]

    def t(s):
        h, m_, sec = s.split(":")
        return int(h) * 3600 + int(m_) * 60 + float(sec)
    for ev in events:
        _, start, end, style = ev.split(",")[:4]
        mid = (t(start) + t(end)) / 2
        if 1.0 <= mid < 3.0:
            assert style == "BrandOnLight", ev  # Onyx on Linen, never Linen on Linen
            assert "C0CED6" not in ev  # no Sand text on the Linen card
        else:
            assert style in ("Brand", "BrandShadow"), ev


def test_word_captions_highlight_the_spoken_word_on_a_sand_pill(tmp_path):
    import brand_captions as bc
    from common import apply_brand
    preset = json.loads((STUDIO / "presets" / "brand-talking-head.json").read_text())
    apply_brand(preset)
    words = _words("I just figured out how to automate my entire content workflow.")
    out = tmp_path / "w.ass"
    bc.write({}, preset, words, out)
    text = out.read_text()
    assert "Style: Word,Manila Sans Bold," in text  # Malik's font for captions (v2.1)
    assert not any(ch in text for ch in "\x07\x08\x0c"), "an ASS tag lost its backslash (\\a, \\b, \\f escapes)"
    assert "{\\an7\\pos(0,0)\\p1" in text
    lines = [ln for ln in text.splitlines() if ln.startswith("Dialogue")]
    base = [ln for ln in lines if ",Word," in ln]
    pills = [ln for ln in lines if ",Pill," in ln]
    active = [ln for ln in lines if ",Active," in ln]
    assert len(pills) == len(active) == len(words)  # one highlight per spoken word
    for b in base:  # at most 3 words per chunk, uppercase, inside the caption width
        txt = b.split(",,", 1)[1].split("}", 1)[1]
        assert txt == txt.upper() and len(txt.split()) <= TOKENS["captions"]["maxWords"]
    for p in pills:  # pill x-range sits inside the frame
        xs = [float(v) for v in re.findall(r"[ml] ([\d.]+) [\d.]+", p)]
        assert xs and min(xs) >= 0 and max(xs) <= 1080
    assert "&H00C0CED6" in text and "&H00191919" in text  # Sand pill, Onyx word
    warm = json.loads((STUDIO / "presets" / "brand-talking-head.json").read_text())
    apply_brand(warm, "warm")
    bc.write({}, warm, words, out)
    text = out.read_text()
    assert "&H00458AB6" in text and "&H00282F39" in text  # Honey pill, Espresso word and outline


def test_caption_font_switch_changes_font_at_the_reveal(tmp_path):
    """caption_fonts: the old font until the switch, the brand font from the switch on, never mid-caption."""
    import brand_captions as bc
    from common import apply_brand
    preset = json.loads((STUDIO / "presets" / "brand-talking-head.json").read_text())
    apply_brand(preset)
    words = _words("this is the default font now we got the new font right here")
    switch = words[6]["s"] - 0.05  # just before "now"
    edit = {"caption_fonts": [{"at": 0, "role": "functional"}, {"at": switch, "role": "headline"}]}
    out = tmp_path / "s.ass"
    bc.write(edit, preset, words, out)
    text = out.read_text()
    assert "Style: WordFunctional,Manrope Bold," in text and "Style: Word,Manila Sans Bold," in text
    for ln in text.splitlines():
        if ln.startswith("Dialogue: 0,"):
            h, m_, sec = ln.split(",")[1].split(":")
            start = int(h) * 3600 + int(m_) * 60 + float(sec)
            style = ln.split(",")[3]
            assert style == ("Word" if start >= switch else "WordFunctional"), ln
            if style == "Word":
                assert "DEFAULT" not in ln and "FONT NOW" not in ln  # a caption never spans the switch


def test_stretched_first_word_and_fix_punctuation():
    from captions import apply_fixes, placed_words
    edit = {"segments": [{"clip": "c", "in": 0.43, "out": 3.0}]}
    transcript = {"c": {"words": [{"w": "Hey,", "s": 0.0, "e": 0.66}, {"w": "my", "s": 0.76, "e": 0.82},
                                  {"w": "5", "s": 1.0, "e": 1.2}, {"w": "-9.", "s": 1.2, "e": 1.5}]}}
    words = placed_words(edit, transcript)
    assert words[0]["w"] == "Hey," and words[0]["s"] == 0.0  # Whisper stretched it to 0:00; still captioned
    tight = {"segments": [{"clip": "c", "in": 0.55, "out": 3.0}]}  # IMG_3328: "You" 0.00-0.70, cut at 0.55
    assert placed_words(tight, {"c": {"words": [{"w": "You", "s": 0.0, "e": 0.70}]}})[0]["w"] == "You"
    apply_fixes(words, {"5 9": "5-to-9"})
    assert [w["w"] for w in words] == ["Hey,", "my", "5-to-9."]
    transcript["c"]["words"].append({"w": "-", "s": 2.6, "e": 2.7})  # Whisper's dash at a cut-off word
    assert all(w["w"] != "-" for w in placed_words(edit, transcript))


def test_old_styles_keep_their_original_card_colors():
    """The palette lock only applies to brand presets; the original talking-head look is unchanged."""
    import importlib
    from cards.common import Canvas, camera
    style = json.loads((STUDIO / "presets" / "talking-head.json").read_text())["broll"]
    assert not style.get("palette_lock")
    cv = Canvas(style, 1080, 1920, None)
    importlib.import_module("cards.tool_stack").draw(cv, 4.0, 4.6)
    img = np.asarray(Image.frombytes("RGB", (1080, 1920), cv.frame(camera(4.0, 4.6, style["motion"]))))
    claude_orange = np.all(np.abs(img.astype(int) - (217, 119, 87)) < 4, axis=-1)
    assert claude_orange.mean() > 0.005  # the CLAUDE tile keeps its original color


ANIMATED = ["workflow_auto", "tool_stack", "auto_timeline", "app_schedule", "one_to_many", "energy_drain",
            "comment_app", "control_circle", "probability"]


@pytest.mark.parametrize("card", ANIMATED)
@pytest.mark.parametrize("theme", ["dark", "light"])
@pytest.mark.parametrize("palette", list(TOKENS["palettes"]))
def test_animated_cards_in_brand_palette(card, theme, palette):
    import importlib
    from brand import hex_rgb
    from cards.common import Canvas, camera
    from common import apply_brand
    preset = json.loads((STUDIO / "presets" / "brand-talking-head.json").read_text())
    apply_brand(preset, palette)
    style = {**preset["broll"], **preset["broll"]["themes"][theme]}
    mod = importlib.import_module(f"cards.{card}")
    dur = 4.0
    cv = Canvas(style, 1080, 1920, None)
    mod.draw(cv, dur * 0.85, dur)
    img = Image.frombytes("RGB", (1080, 1920), cv.frame(camera(dur * 0.85, dur, style["motion"])))
    # allowed: the palette's colors plus the theme's defined blends of them (anti-aliasing runs between any two)
    allowed = {tuple(hex_rgb(v)) for v in TOKENS["palettes"][palette]["colors"].values()}
    allowed |= {tuple(v) for k, v in style.items() if k in ("bg", "spot", "fg", "ink", "accent", "muted", "bad", "good")}
    colors = np.array(sorted(allowed), dtype=float)
    assert _off_palette_share(np.asarray(img.resize((270, 480), Image.BOX)), colors) < 0.01


@pytest.mark.parametrize("palette", list(TOKENS["palettes"]))
def test_palette_text_pairs_used_by_cards_and_captions_are_readable(palette):
    """Caption text on its outline, the word on its pill, and card text on card backgrounds (bold, large: >= 3:1;
    regular caption text: >= 4.5:1)."""
    from brand import hex_rgb
    from common import apply_brand
    pal = TOKENS["palettes"][palette]
    pc = {n: hex_rgb(v) for n, v in pal["colors"].items()}
    cap = pal["captions"]
    assert contrast(pc[cap["color"]], pc[cap["outline"]]) >= 4.5
    assert contrast(pc[cap["pillText"]], pc[cap["pillFill"]]) >= 3.0  # bold 96-size caption word
    preset = json.loads((STUDIO / "presets" / "brand-talking-head.json").read_text())
    apply_brand(preset, palette)
    for theme in ("dark", "light"):
        s = preset["broll"]["themes"][theme]
        assert contrast(tuple(s["fg"]), tuple(s["bg"])) >= 4.5, theme
        assert contrast(tuple(s["spot"]), tuple(s["accent"])) >= 3.0, theme  # labels on accent buttons


def test_unknown_palette_is_rejected():
    from common import apply_brand
    with pytest.raises(ValueError):
        apply_brand(json.loads((STUDIO / "presets" / "brand-talking-head.json").read_text()), "neon")


def test_brand_presets_take_values_from_tokens():
    from common import apply_brand
    for name in ("brand-talking-head", "brand-landscape", "brand-square"):
        preset = json.loads((STUDIO / "presets" / f"{name}.json").read_text())
        apply_brand(preset)
        assert preset["color"]["grade"] == TOKENS["grading"]["ffmpeg"]["grade"]
        assert preset["captions"]["fonts_dir"].endswith("branding/fonts")
        if "slow_zoom" in preset["cuts"]:
            assert preset["cuts"]["slow_zoom"] == {"from": 1, "to": 1.04}
        assert preset["sfx"]["in"] is None
