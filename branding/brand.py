"""Quiet Confidence brand core: tokens, fonts, themes, formats and the Frame every component draws on.

Everything brand-specific comes from brand.tokens.json. Components never use raw colors or font files: they ask for a
palette/theme name and a type role ("display" / "functional" / "technical") with an approved weight, and Frame
resolves them here. Frame also records every text box it draws, so tests can check safe zones and overflow.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
TOKENS = json.loads((ROOT / "brand.tokens.json").read_text())
FONTS_DIR = ROOT / "fonts"
SS = 2  # supersampling: draw at 2x, downscale once, for clean edges on shapes

# (role, weight, italic) -> static font file built by fetch_fonts.py
FONT_FILES = {
    ("display", 500, False): "PlayfairDisplay-Medium.ttf",
    ("display", 600, False): "PlayfairDisplay-SemiBold.ttf",
    ("display", 500, True): "PlayfairDisplay-MediumItalic.ttf",
    ("display", 600, True): "PlayfairDisplay-SemiBoldItalic.ttf",
    ("functional", 500, False): "Manrope-Medium.ttf",
    ("functional", 600, False): "Manrope-SemiBold.ttf",
    ("functional", 700, False): "Manrope-Bold.ttf",
    ("technical", 400, False): "IBMPlexMono-Regular.ttf",
    ("technical", 500, False): "IBMPlexMono-Medium.ttf",
    ("headline", 700, False): "ManilaSans-Bold.otf",  # Malik's font: captions and animated cards
}
# family names libass sees (fetch_fonts.py gives every weight its own family)
ASS_FAMILY = {
    ("functional", 500): "Manrope Medium", ("functional", 600): "Manrope SemiBold", ("functional", 700): "Manrope Bold",
    ("display", 500): "Playfair Display Medium", ("display", 600): "Playfair Display SemiBold",
    ("technical", 400): "IBM Plex Mono", ("technical", 500): "IBM Plex Mono Medium",
    ("headline", 700): "Manila Sans Bold",
}


class BrandError(ValueError):
    """A request that would break the brand system (unknown color, unapproved font, missing font file)."""


def hex_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


PALETTE = {name: hex_rgb(v) for name, v in TOKENS["colors"].items()}


def font_path(role: str, weight: int, italic: bool = False) -> Path:
    key = (role, weight, italic)
    if key not in FONT_FILES:
        raise BrandError(f"unapproved font: {role} {weight}{' italic' if italic else ''}")
    path = FONTS_DIR / FONT_FILES[key]
    if not path.exists():
        raise BrandError(f"missing brand font {path.name}: run python3 branding/fetch_fonts.py")
    return path


@lru_cache(maxsize=256)
def font(role: str, weight: int, px: int, italic: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(font_path(role, weight, italic)), max(1, px))


def theme(name: str) -> dict[str, str]:
    """Theme role -> palette name (e.g. dark.background -> 'onyx')."""
    by_hex = {v.upper(): k for k, v in TOKENS["colors"].items()}
    return {role: by_hex[v.upper()] for role, v in TOKENS["themes"][name].items()}


def luminance(rgb: tuple[int, int, int]) -> float:
    def ch(c: int) -> float:
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def text_pair_ok(fg: str, bg: str) -> bool:
    return [fg, bg] in TOKENS["approvedTextPairs"]


@dataclass(frozen=True)
class Format:
    name: str
    w: int
    h: int

    @property
    def scale(self) -> float:
        """Sizes are authored for 1080x1920; the short side drives type size in every format."""
        return min(self.w, self.h) / TOKENS["canvas"]["referenceWidth"]

    @property
    def margins(self) -> dict[str, int]:
        return TOKENS["canvas"][f"{self.name}SafeMargins"]

    @property
    def safe(self) -> tuple[int, int, int, int]:
        m = self.margins
        return m["left"], m["top"], self.w - m["right"], self.h - m["bottom"]

    @property
    def portrait(self) -> bool:
        return self.h > self.w


def fmt(name: str) -> Format:
    w, h = TOKENS["canvas"]["formats"][name]
    return Format(name, w, h)


def format_for(width: int, height: int) -> Format:
    for name, (w, h) in TOKENS["canvas"]["formats"].items():
        if (w, h) == (width, height):
            return Format(name, w, h)
    raise BrandError(f"no brand format for {width}x{height}")


def ease_out_cubic(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def prog(t: float, start: float, length: float) -> float:
    return min(max((t - start) / length, 0.0), 1.0) if length > 0 else float(t >= start)


def reveal(t: float, delay: float = 0.0) -> float:
    """0..1 entrance progress for an element appearing `delay` seconds in (text reveal timing, easeOutCubic)."""
    return ease_out_cubic(prog(t, delay, TOKENS["motion"]["revealMs"] / 1000))


def fade_out(t: float, dur: float) -> float:
    """1 until the last fadeMs of the component, then down to 0."""
    f = TOKENS["motion"]["fadeMs"] / 1000
    return 1 - ease_out_cubic(prog(t, dur - f, f))


@dataclass
class TextBox:
    text: str
    box: tuple[float, float, float, float]  # x0, y0, x1, y1 in output pixels
    essential: bool
    overflow: bool
    size: int


@dataclass
class Frame:
    """An RGBA frame in one brand format and theme. Draw with palette/theme names only."""
    fmt: Format
    theme_name: str = "dark"
    transparent: bool = False
    boxes: list[TextBox] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.roles = theme(self.theme_name)
        self.img = Image.new("RGBA", (self.fmt.w * SS, self.fmt.h * SS), (0, 0, 0, 0))
        if not self.transparent:
            self.img.paste(self.rgb("background") + (255,), (0, 0, *self.img.size))

    # colors -----------------------------------------------------------------
    def color_name(self, name: str) -> str:
        """A theme role ('background', 'foreground', ...) or a palette name ('onyx', 'sand', ...) -> palette name."""
        if name in self.roles:
            return self.roles[name]
        if name in PALETTE:
            return name
        raise BrandError(f"'{name}' is not a brand color or theme role")

    def rgb(self, name: str) -> tuple[int, int, int]:
        return PALETTE[self.color_name(name)]

    # geometry ---------------------------------------------------------------
    @property
    def content_bottom(self) -> float:
        """Lowest y for card text in a captioned video: just above where the captions sit (word mode: one bold line
        centred at captions.y in vertical, near the safe bottom elsewhere; phrase mode: a two-line band)."""
        cap = TOKENS["captions"]
        if cap["mode"] == "word":
            size = self.px(cap["assSize"])
            centre = self.px(cap["y"]) if self.fmt.portrait else self.fmt.safe[3] - size * 0.8
            return min(centre - size * 0.75 - self.px(40), self.fmt.safe[3])
        ph = cap["phrase"]
        band = ph["fontSize"] * ph["lineHeight"] * ph["maxLines"] + 50
        return self.fmt.safe[3] - self.px(band)

    def at(self, frac: float) -> float:
        """y at `frac` of the way down the card's content area (safe top -> caption band)."""
        return self.fmt.safe[1] + (self.content_bottom - self.fmt.safe[1]) * frac

    def px(self, ref: float) -> float:
        """Reference-canvas pixels -> this format's pixels."""
        return ref * self.fmt.scale

    def _layer(self, draw_fn, alpha: float, bbox: tuple[float, float, float, float], blur: float = 0) -> None:
        """Draw onto a small transparent layer covering bbox, then blend it in at `alpha`."""
        if alpha <= 0.003:
            return
        pad = int(blur * 3 * SS) + 4
        x0, y0 = int(bbox[0] * SS) - pad, int(bbox[1] * SS) - pad
        x1, y1 = int(bbox[2] * SS) + pad, int(bbox[3] * SS) + pad
        x0, y0 = max(x0, 0), max(y0, 0)
        x1, y1 = min(x1, self.img.width), min(y1, self.img.height)
        if x1 <= x0 or y1 <= y0:
            return
        layer = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
        draw_fn(ImageDraw.Draw(layer), -x0, -y0)
        if blur:
            layer = layer.filter(ImageFilter.GaussianBlur(blur * SS))
        if alpha < 1:
            a = layer.getchannel("A").point(lambda v: int(v * alpha))
            layer.putalpha(a)
        self.img.alpha_composite(layer, dest=(x0, y0))

    def rect(self, box, color: str, radius: float = 0, alpha: float = 1.0, outline: str | None = None,
             width: float = 0) -> None:
        fill = None if color is None else self.rgb(color) + (255,)
        line = None if outline is None else self.rgb(outline) + (255,)

        def draw(d: ImageDraw.ImageDraw, ox: int, oy: int) -> None:
            b = [box[0] * SS + ox, box[1] * SS + oy, box[2] * SS + ox, box[3] * SS + oy]
            d.rounded_rectangle(b, radius=radius * SS, fill=fill, outline=line, width=int(width * SS))
        self._layer(draw, alpha, box)

    def line(self, p0, p1, color: str, width: float, alpha: float = 1.0) -> None:
        fill = self.rgb(color) + (255,)
        box = (min(p0[0], p1[0]) - width, min(p0[1], p1[1]) - width, max(p0[0], p1[0]) + width,
               max(p0[1], p1[1]) + width)

        def draw(d: ImageDraw.ImageDraw, ox: int, oy: int) -> None:
            d.line([(p0[0] * SS + ox, p0[1] * SS + oy), (p1[0] * SS + ox, p1[1] * SS + oy)], fill=fill,
                   width=max(1, int(width * SS)))
        self._layer(draw, alpha, box)

    def circle(self, cx: float, cy: float, r: float, color: str, alpha: float = 1.0) -> None:
        fill = self.rgb(color) + (255,)

        def draw(d: ImageDraw.ImageDraw, ox: int, oy: int) -> None:
            d.ellipse([(cx - r) * SS + ox, (cy - r) * SS + oy, (cx + r) * SS + ox, (cy + r) * SS + oy], fill=fill)
        self._layer(draw, alpha, (cx - r, cy - r, cx + r, cy + r))

    def scrim(self, box, alpha: float = 0.55, radius: float = 0) -> None:
        """Dark Onyx panel behind text that sits on footage."""
        self.rect(box, "onyx", radius=radius, alpha=alpha)

    def image(self, path: str | Path, box, radius: float = 0, alpha: float = 1.0, fit: str = "cover") -> None:
        """Place a photo/screenshot/product image (exempt from the palette) into box, cropped to cover or fitted."""
        src = Image.open(path).convert("RGBA")
        bw, bh = int((box[2] - box[0]) * SS), int((box[3] - box[1]) * SS)
        if fit == "cover":
            s = max(bw / src.width, bh / src.height)
            src = src.resize((max(1, round(src.width * s)), max(1, round(src.height * s))), Image.LANCZOS)
            l, t = (src.width - bw) // 2, (src.height - bh) // 2
            src = src.crop((l, t, l + bw, t + bh))
            off = (0, 0)
        else:
            s = min(bw / src.width, bh / src.height)
            src = src.resize((max(1, round(src.width * s)), max(1, round(src.height * s))), Image.LANCZOS)
            off = ((bw - src.width) // 2, (bh - src.height) // 2)
        tile = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        tile.alpha_composite(src, dest=off)
        if radius:
            mask = Image.new("L", (bw, bh), 0)
            ImageDraw.Draw(mask).rounded_rectangle([0, 0, bw - 1, bh - 1], radius=radius * SS, fill=255)
            tile.putalpha(Image.composite(tile.getchannel("A"), mask, mask))
        if alpha < 1:
            tile.putalpha(tile.getchannel("A").point(lambda v: int(v * alpha)))
        self.img.alpha_composite(tile, dest=(int(box[0] * SS), int(box[1] * SS)))

    # text -------------------------------------------------------------------
    def _wrap(self, text: str, f: ImageFont.FreeTypeFont, spacing: float, max_w: float) -> list[str]:
        lines: list[str] = []
        for para in text.split("\n"):
            cur = ""
            for word in para.split():
                trial = f"{cur} {word}".strip()
                if cur and self._width(trial, f, spacing) > max_w:
                    lines.append(cur)
                    cur = word
                else:
                    cur = trial
            lines.append(cur)
        return lines

    @staticmethod
    def _width(s: str, f: ImageFont.FreeTypeFont, spacing: float) -> float:
        return f.getlength(s) + spacing * max(len(s) - 1, 0)

    def text(self, s: str, x: float, y: float, size: float, color: str = "foreground", role: str = "functional",
             weight: int = 600, italic: bool = False, align: str = "center", valign: str = "top",
             max_width: float | None = None, max_lines: int = 2, line_height: float = 1.15,
             tracking_em: float = 0.0, alpha: float = 1.0, dy: float = 0.0, essential: bool = True,
             shadow: bool = False, upper: bool = False, min_scale: float = 0.7, on: str | None = None,
             outline: bool | None = None) -> TextBox:
        """Draw wrapped text. size is in reference px (scaled per format). x is the left edge, centre or right edge
        (per align); y is the top, middle or bottom of the block (per valign). Wraps to max_width, shrinks down to
        min_scale to fit max_lines, and records overflow if it still doesn't fit. `on` names the background the text
        sits on, so the approved-pairs rule can be checked. Text over footage (shadow=True) also gets the dark
        caption outline from the tokens (captions.textOutline) unless outline=False."""
        if upper:
            s = s.upper()
        if on is not None and not text_pair_ok(self.color_name(color), self.color_name(on)):
            raise BrandError(f"{self.color_name(color)} text on {self.color_name(on)} is not an approved pair")
        max_w = max_width if max_width is not None else (self.fmt.safe[2] - self.fmt.safe[0])
        base = self.px(size)
        px, lines, overflow = base, [], False
        while True:
            f = font(role, weight, round(px * SS), italic)
            spacing = tracking_em * px * SS
            lines = self._wrap(s, f, spacing, max_w * SS)
            too_wide = any(self._width(ln, f, spacing) > max_w * SS for ln in lines)
            if len(lines) <= max_lines and not too_wide:
                break
            if px <= base * min_scale:
                overflow = True
                break
            px *= 0.96
        lh = px * line_height
        asc, desc = f.getmetrics()
        block_h = lh * (len(lines) - 1) + (asc + desc) / SS
        top = {"top": y, "middle": y - block_h / 2, "bottom": y - block_h}[valign] + dy
        widths = [self._width(ln, f, spacing) / SS for ln in lines]
        bw = max(widths) if widths else 0
        left = {"left": x, "center": x - bw / 2, "right": x - bw}[align]
        box = (left, top, left + bw, top + block_h)
        fill = self.rgb(color) + (255,)
        ol = TOKENS["captions"]["textOutline"]
        stroke = round(self.px(ol["px"]) * SS) if (shadow if outline is None else outline) else 0
        stroke_fill = PALETTE[ol["color"]] + (255,)
        draw_box = (box[0] - stroke / SS, box[1] - stroke / SS, box[2] + stroke / SS, box[3] + stroke / SS)

        def draw(d: ImageDraw.ImageDraw, ox: int, oy: int, fill=fill, sw=stroke) -> None:
            kw = dict(stroke_width=sw, stroke_fill=stroke_fill) if sw else {}
            for i, (ln, w) in enumerate(zip(lines, widths)):
                lx = {"left": x, "center": x - w / 2, "right": x - w}[align] * SS + ox
                base_y = (top + i * lh) * SS + asc + oy
                if spacing == 0:
                    d.text((lx, base_y), ln, font=f, fill=fill, anchor="ls", **kw)
                    continue
                for j, ch in enumerate(ln):  # cumulative advance keeps kerning; spacing adds tracking
                    d.text((lx + f.getlength(ln[:j]) + j * spacing, base_y), ch, font=f, fill=fill, anchor="ls", **kw)

        if shadow:  # soft Onyx shadow from the caption token, for text over footage
            sh = TOKENS["captions"]["phrase"]["shadow"]
            ink = PALETTE["onyx"] + (255,)
            off = self.px(sh["offsetYPx"])
            self._layer(lambda d, ox, oy: draw(d, ox, oy + int(off * SS), fill=ink), alpha * sh["opacity"], draw_box,
                        blur=self.px(sh["blurPx"]) / 2)
        self._layer(draw, alpha, draw_box)
        tb = TextBox(s, box, essential, overflow, round(px))
        self.boxes.append(tb)
        return tb

    def to_image(self) -> Image.Image:
        # box-average the 2x supersample: exact, and unlike Lanczos it never rings past the palette colors
        return self.img.resize((self.fmt.w, self.fmt.h), Image.BOX)

    def rgba_bytes(self) -> bytes:
        return self.to_image().tobytes()
