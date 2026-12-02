"""Brand spoken captions (presets with "brand": true), written as ASS for libass. Values from brand.tokens.json.

- Word mode (default, tokens captions.mode = "word"): bold 3-word chunks like the original talking-head captions,
  Linen with an Onyx outline, the spoken word on a Sand pill in Onyx.
- Phrase mode (edit.json "caption_mode": "phrase"): 4-8-word editorial phrases, Manrope SemiBold, soft shadow or
  Onyx scrim ("caption_scrim": true), chosen words emphasized ("emphasis"), colors switching over full-frame cards.
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "branding"))
from brand import ASS_FAMILY, PALETTE, TOKENS, font_path, format_for, hex_rgb  # noqa: E402

PAUSE_BREAK = 0.35  # a pause this long ends a phrase once it has a few words
PH = TOKENS["captions"]["phrase"]  # settings for the optional phrase mode


def ass_rgb(rgb: tuple, alpha: float = 1.0) -> str:
    r, g, b = rgb
    return f"&H{round(255 * (1 - alpha)):02X}{b:02X}{g:02X}{r:02X}"


def ass_color(name: str, alpha: float = 1.0) -> str:
    return ass_rgb(PALETTE[name], alpha)


def ass_time(t: float) -> str:
    t = max(t, 0)
    cs = round(t * 100)
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


class Measure:
    """Width of a line in output pixels, as libass will lay it out (em size + letter spacing)."""

    def __init__(self, em_px: float, tracking_px: float):
        self.font = ImageFont.truetype(str(font_path("functional", PH["weight"])), round(em_px))
        self.tracking = tracking_px

    def width(self, words: list[str]) -> float:
        s = " ".join(words)
        return self.font.getlength(s) + self.tracking * max(len(s) - 1, 0)


def phrases(words: list[dict], m: Measure, max_w: float) -> list[list[dict]]:
    """Clauses (ended by punctuation or a pause), each split into near-equal parts of at most `hi` words that fit
    two lines, so a 9-word sentence becomes 5 + 4 rather than 8 + a lone word."""
    lo, hi = PH["targetWordsPerPhrase"]
    clauses, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        pause = (nxt["s"] - w["e"]) if nxt else 0
        if w["w"][-1] in ".!?" or (len(cur) >= lo and (w["w"][-1] in ",;:" or pause >= PAUSE_BREAK)):
            clauses.append(cur)
            cur = []
    if cur:
        clauses.append(cur)
    out: list[list[dict]] = []
    for c in clauses:
        k = -(-len(c) // hi)
        while True:
            size = -(-len(c) // k)
            parts = [c[j:j + size] for j in range(0, len(c), size)]
            if all(two_lines_fit([x["w"] for x in p], m, max_w) for p in parts) or size == 1:
                break
            k += 1
        for p in parts:
            if out and len(p) < 2 and len(out[-1]) + len(p) <= hi and \
                    two_lines_fit([x["w"] for x in out[-1] + p], m, max_w):
                out[-1] += p  # don't leave a lone word on screen
            else:
                out.append(p)
    return out


def split_lines(words: list[str], m: Measure, max_w: float) -> list[list[str]]:
    if m.width(words) <= max_w or len(words) == 1:
        return [words]
    best = min(range(1, len(words)), key=lambda k: max(m.width(words[:k]), m.width(words[k:])))
    return [words[:best], words[best:]]


def two_lines_fit(words: list[str], m: Measure, max_w: float) -> bool:
    lines = split_lines(words, m, max_w)
    return len(lines) <= PH["maxLines"] and all(m.width(ln) <= max_w for ln in lines)


def write_phrases(edit: dict, preset: dict, words: list[dict], out: Path) -> str:
    cap_tok = PH
    canvas, cap = preset["canvas"], preset["captions"]
    if edit.get("titles"):
        raise ValueError("brand presets don't use ASS 'titles': add an OpeningTitle/EndCard component to 'broll'")
    f = format_for(canvas["width"], canvas["height"])
    em = cap.get("font_size", cap_tok["fontSize"]) * f.scale
    tracking = cap_tok["letterSpacingEm"] * em
    m = Measure(em, tracking)
    x0, _, x1, y1 = f.safe
    max_w = x1 - x0
    cx = (x0 + x1) / 2
    lh = em * cap_tok["lineHeight"]
    # libass sizes fonts by ascent+descent; convert the em size so glyphs match the 60 px spec
    probe = ImageFont.truetype(str(font_path("functional", cap_tok["weight"])), 1000)
    asc, desc = probe.getmetrics()
    ass_size = em * (asc + desc) / 1000
    family = ASS_FAMILY[("functional", cap_tok["weight"])]
    scrim = cap.get("scrim") or edit.get("caption_scrim")
    sh = cap_tok["shadow"]
    fade = cap_tok["animationDurationMs"]
    rise = round(10 * f.scale)
    emphasis = {e.lower() for e in edit.get("emphasis", [])}
    ivory, mist = ass_color("linen"), ass_color("sand")

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {canvas['width']}
PlayResY: {canvas['height']}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Brand,{family},{ass_size:.1f},{ivory},{ivory},{ass_color('onyx', 0.55 if scrim else 1)},{ass_color('onyx', 0)},0,0,0,0,100,100,{tracking:.2f},0,{3 if scrim else 1},{round(16 * f.scale) if scrim else cap_tok.get('outline', 0) * f.scale:.1f},0,2,0,0,0,1
Style: BrandShadow,{family},{ass_size:.1f},{ass_color('onyx', sh['opacity'])},{ivory},{ass_color('onyx', 1)},{ass_color('onyx', 1)},0,0,0,0,100,100,{tracking:.2f},0,1,0,0,2,0,0,0,1
Style: BrandOnLight,{family},{ass_size:.1f},{ass_color('onyx')},{ass_color('onyx')},{ass_color('onyx', 0)},{ass_color('onyx', 0)},0,0,0,0,100,100,{tracking:.2f},0,1,0,0,2,0,0,0,1
Style: BrandOnDark,{family},{ass_size:.1f},{ivory},{ivory},{ass_color('onyx', 0)},{ass_color('onyx', 0)},0,0,0,0,100,100,{tracking:.2f},0,1,0,0,2,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    # while a full-frame card is up, captions sit on the card's background: Ink on light cards (emphasis in
    # Midnight, since Mist on Ivory is not allowed), Ivory on dark cards, no shadow or scrim
    import components
    cards = []
    for item in edit.get("broll", []):
        if "component" in item:
            over = item.get("overlay", components.module(item["component"]).OVERLAY)
            if not over:
                cards.append((item["start"], item["end"], item.get("theme", "dark")))
    events = []
    groups = phrases(words, m, max_w)

    def pieces(start: float, end: float) -> list[tuple[float, float, str]]:
        """Split [start, end) at card boundaries: (from, to, 'footage' | 'light' | 'dark')."""
        cuts = sorted({start, end, *[t for a, b, _ in cards for t in (a, b) if start < t < end]})
        out = []
        for a, b in zip(cuts, cuts[1:]):
            mid = (a + b) / 2
            ctx = next((th for s, e, th in cards if s <= mid < e), "footage")
            out.append((a, b, ctx))
        return out

    for gi, g in enumerate(groups):
        start = g[0]["s"]
        end = groups[gi + 1][0]["s"] if gi + 1 < len(groups) else g[-1]["e"] + 0.5
        end = min(end, g[-1]["e"] + 0.7)  # don't hang through long pauses
        lines = split_lines([w["w"] for w in g], m, max_w)
        for pi, (a, b, ctx) in enumerate(pieces(start, end)):
            span = f"{ass_time(a)},{ass_time(b)}"
            first = pi == 0  # only the phrase's own entrance animates; a style switch at a card cut is a hard cut
            anim = f"\\fad({fade},0)" if first else ""
            base, hi = {"footage": (ivory, mist), "dark": (ivory, mist),
                        "light": (ass_color("onyx"), ass_color("graphite"))}[ctx]
            style = {"footage": "Brand", "dark": "BrandOnDark", "light": "BrandOnLight"}[ctx]
            for li, ln in enumerate(lines):
                y = y1 - (len(lines) - 1 - li) * lh
                text = " ".join(f"{{\\c{hi}}}{w}{{\\c{base}}}" if w.lower().strip(".,!?;:") in emphasis else w
                                for w in ln)
                move = f"\\move({cx:.0f},{{y0}},{cx:.0f},{{y1}},0,{fade})" if first else f"\\pos({cx:.0f},{{y1}})"
                if ctx == "footage" and not scrim:
                    off = sh["offsetYPx"] * f.scale
                    pos = move.format(y0=f"{y + rise + off:.0f}", y1=f"{y + off:.0f}")
                    events.append(f"Dialogue: 0,{span},BrandShadow,,0,0,0,,{{\\an2{pos}{anim}"
                                  f"\\blur{sh['blurPx'] * f.scale / 2:.1f}}}{' '.join(ln)}")
                pos = move.format(y0=f"{y + rise:.0f}", y1=f"{y:.0f}")
                events.append(f"Dialogue: 1,{span},{style},,0,0,0,,{{\\an2{pos}{anim}}}{text}")
    out.write_text(header + "\n".join(events) + "\n")
    return f"{len(words)} words in {len(groups)} brand caption phrases ({family}, {em:.0f}px em)"


# word mode (default) --------------------------------------------------------------------------------------------------
def rounded_rect(x0: float, y0: float, x1: float, y1: float, r: float) -> str:
    """ASS vector drawing of a rounded rectangle in absolute frame coordinates."""
    r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
    return (f"m {x0 + r:.0f} {y0:.0f} l {x1 - r:.0f} {y0:.0f} b {x1:.0f} {y0:.0f} {x1:.0f} {y0:.0f} {x1:.0f} {y0 + r:.0f} "
            f"l {x1:.0f} {y1 - r:.0f} b {x1:.0f} {y1:.0f} {x1:.0f} {y1:.0f} {x1 - r:.0f} {y1:.0f} "
            f"l {x0 + r:.0f} {y1:.0f} b {x0:.0f} {y1:.0f} {x0:.0f} {y1:.0f} {x0:.0f} {y1 - r:.0f} "
            f"l {x0:.0f} {y0 + r:.0f} b {x0:.0f} {y0:.0f} {x0:.0f} {y0:.0f} {x0 + r:.0f} {y0:.0f}")


def libass_em_ratio(path: str) -> float:
    """em size per unit of ASS Fontsize, the way libass computes it: with an OS/2 table it scales the request by
    hhea height / (usWinAscent + usWinDescent) and then sizes by the hhea height, so em = size * UPM / win height.
    (Fonts whose hhea and OS/2 win metrics differ — e.g. Manila Sans — would otherwise misplace the highlight pill.)"""
    from fontTools.ttLib import TTFont
    f = TTFont(path, lazy=True)
    upm = f["head"].unitsPerEm
    if "OS/2" in f and f["OS/2"].usWinAscent + f["OS/2"].usWinDescent:
        return upm / (f["OS/2"].usWinAscent + f["OS/2"].usWinDescent)
    return upm / (f["hhea"].ascent - f["hhea"].descent)


def word_chunks(words: list[dict], max_words: int) -> list[list[dict]]:
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) == max_words or w["w"][-1] in ".,!?":
            out.append(cur)
            cur = []
    return out + ([cur] if cur else [])


def write_words(edit: dict, preset: dict, words: list[dict], out: Path) -> str:
    """Bold word-by-word captions like the original talking-head style, in the brand palette: Linen words with an
    Onyx outline, and the word being spoken on a Sand pill in Onyx (Sand alone is too close to Linen to read as a
    highlight)."""
    cap = TOKENS["captions"]
    hl = cap["highlight"]
    canvas = preset["canvas"]
    f = format_for(canvas["width"], canvas["height"])
    s = f.scale
    ass_size = cap["assSize"] * s
    default_role = cap.get("role", "functional")
    # optional font changes over time, e.g. the old font first and the brand font from a reveal moment on:
    # edit.json "caption_fonts": [{"at": 0, "role": "functional"}, {"at": 32.5, "role": "headline"}]
    timeline = sorted(edit.get("caption_fonts", [{"at": 0, "role": default_role}]), key=lambda x: x["at"])

    def kit(role: str) -> dict:
        """Everything that depends on the font: measuring, metrics, libass family and style names."""
        path = str(font_path(role, cap["weight"]))
        em = ass_size * libass_em_ratio(path)  # libass sizes by the font's height, PIL by em
        pil = ImageFont.truetype(path, round(em))
        asc, desc = pil.getmetrics()
        tag = "" if role == default_role else role.title()
        return {"pil": pil, "asc": asc, "desc": desc, "family": ASS_FAMILY[(role, cap["weight"])],
                "cap_rise": -pil.getbbox("H", anchor="ls")[1], "word": f"Word{tag}", "active": f"Active{tag}"}

    kits = {item["role"]: kit(item["role"]) for item in timeline}

    def kit_at(t: float) -> dict:
        role = timeline[0]["role"]
        for item in timeline:
            if item["at"] <= t:
                role = item["role"]
        return kits[role]

    max_w = cap["maxWidth"] * s - 2 * cap["outline"] * s
    cx = canvas["width"] / 2
    cy = cap["y"] * s if f.portrait else f.safe[3] - ass_size * 0.8
    family = " → ".join(k["family"] for k in kits.values())
    # colors from the chosen palette (edit.json "palette"): text, outline, pill and the word on the pill
    pal = TOKENS["palettes"][preset.get("captions", {}).get("palette") or TOKENS["defaultPalette"]]
    pc = {name: hex_rgb(v) for name, v in pal["colors"].items()}
    roles = pal["captions"]
    linen, onyx, sand = (ass_rgb(pc[roles[k]]) for k in ("color", "outline", "pillFill"))
    pill_text = ass_rgb(pc[roles["pillText"]])
    up = (lambda x: x.upper()) if cap["uppercase"] else (lambda x: x)

    def width(ws: list[str], k: dict) -> float:
        return k["pil"].getlength(" ".join(up(w) for w in ws))

    def split(g: list[dict]) -> list[list[dict]]:
        if len(g) == 1 or width([w["w"] for w in g], kit_at(g[0]["s"])) <= max_w:
            return [g]
        return split(g[:len(g) // 2]) + split(g[len(g) // 2:])

    switches = [item["at"] for item in timeline[1:]]

    def at_switches(c: list[dict]) -> list[list[dict]]:
        """A chunk never spans a font change: the new font starts on a fresh caption."""
        out, cur = [], []
        for w in c:
            if cur and any(cur[0]["s"] < t <= w["s"] for t in switches):
                out.append(cur)
                cur = []
            cur.append(w)
        return out + ([cur] if cur else [])

    groups = [p for c in word_chunks(words, cap["maxWords"]) for part in at_switches(c) for p in split(part)]
    styles = "\n".join(
        f"Style: {k['word']},{k['family']},{ass_size:.1f},{{linen}},{{linen}},{{onyx}},{{onyx}},0,0,0,0,100,100,0,0,1,"
        f"{cap['outline'] * s:.1f},0,5,0,0,0,1\n"
        f"Style: {k['active']},{k['family']},{ass_size:.1f},{{pill_text}},{{pill_text}},{{pill_text}},{{pill_text}},"
        f"0,0,0,0,100,100,0,0,1,0,0,4,0,0,0,1" for k in kits.values())
    styles = styles.format(linen=linen, onyx=onyx, pill_text=pill_text)
    pill_family = next(iter(kits.values()))["family"]
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {canvas['width']}
PlayResY: {canvas['height']}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
{styles}
Style: Pill,{pill_family},{ass_size:.1f},{sand},{sand},{sand},{sand},0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    # \an5 centres the line box (ascent+descent) on y; the baseline and cap height follow from the font metrics
    pad = (hl["padY"] + 12) * s
    # optional caption height per time window, e.g. inside the speaker strip during a split-screen card:
    # edit.json "caption_y": [{"start": 27.4, "end": 36.5, "y": 560}]
    windows = [(wd["start"], wd["end"], wd["y"] * s) for wd in edit.get("caption_y", [])]
    events = []
    for gi, g in enumerate(groups):
        gy = next((y for a, b, y in windows if a <= g[0]["s"] < b), cy)
        k = kit_at(g[0]["s"])
        pil = k["pil"]
        base_y = gy - (k["asc"] + k["desc"]) / 2 + k["asc"]
        pill_y0, pill_y1 = base_y - k["cap_rise"] - pad, base_y + pad
        text_ws = [up(w["w"]) for w in g]
        line_w = width([w["w"] for w in g], k)
        scale = min(1.0, max_w / line_w) if line_w else 1.0
        fs = f"\\fscx{scale * 100:.0f}\\fscy{scale * 100:.0f}" if scale < 1 else ""
        x_start = cx - line_w * scale / 2
        g_end = groups[gi + 1][0]["s"] if gi + 1 < len(groups) else g[-1]["e"] + 0.4
        g_end = min(g_end, g[-1]["e"] + 0.6)  # don't hang on screen through pauses
        g_end = min([g_end] + [a for a, _, _ in windows if g[0]["s"] < a] + [b for a, b, _ in windows if a <= g[0]["s"] < b])
        line = " ".join(text_ws)
        events.append(f"Dialogue: 0,{ass_time(g[0]['s'])},{ass_time(g_end)},{k['word']},,0,0,0,,"
                      f"{{\\pos({cx:.0f},{gy:.0f}){fs}}}{line}")
        for wi, w in enumerate(g):
            start = w["s"]
            end = g[wi + 1]["s"] if wi + 1 < len(g) else g_end
            if end <= start:
                continue
            off = pil.getlength(" ".join(text_ws[:wi]) + " ") * scale if wi else 0.0
            ww = pil.getlength(text_ws[wi]) * scale
            x0 = x_start + off - hl["padX"] * s
            x1 = x_start + off + ww + hl["padX"] * s
            span = f"{ass_time(start)},{ass_time(end)}"
            fade = f"\\fad({hl['popMs']},0)" if hl["popMs"] else ""  # 0: instant, no half-faded ghost word
            events.append(f"Dialogue: 1,{span},Pill,,0,0,0,,{{\\an7\\pos(0,0)\\p1{fade}}}"
                          f"{rounded_rect(x0, pill_y0, x1, pill_y1, hl['radius'] * s)}{{\\p0}}")
            events.append(f"Dialogue: 2,{span},{k['active']},,0,0,0,,{{\\pos({x_start + off:.0f},{gy:.0f}){fs}{fade}}}"
                          f"{text_ws[wi]}")
    out.write_text(header + "\n".join(events) + "\n")
    return f"{len(words)} words in {len(groups)} word-caption chunks ({family}, {pal['label']})"


def write(edit: dict, preset: dict, words: list[dict], out: Path) -> str:
    """Brand captions: word-highlight mode by default (tokens captions.mode), phrase mode on request."""
    if edit.get("titles"):
        raise ValueError("brand presets don't use ASS 'titles': use a card or component in 'broll' instead")
    mode = preset.get("captions", {}).get("mode") or edit.get("caption_mode") or TOKENS["captions"]["mode"]
    return write_phrases(edit, preset, words, out) if mode == "phrase" else write_words(edit, preset, words, out)
