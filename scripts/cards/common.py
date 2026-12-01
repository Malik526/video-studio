"""Drawing kit shared by the B-roll cards.

Cards draw in 1080x1920 coordinates on a 2x supersampled canvas (S) for smooth edges.
Alpha is faked by blending toward the background colour, which is fine on the card backdrop.
How hard cards move is set by the preset's broll.motion (camera punch/push, shake, headline bounce);
zeros give the calm v1 feel, the v2 values give hard-hitting entries (see presets/talking-head.json).
"""
import math
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

S = 2  # supersample factor


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def prog(t: float, a: float, b: float) -> float:
    """0..1 progress of t through [a, b]."""
    return clamp((t - a) / (b - a)) if b > a else float(t >= b)


def ease_out(p: float) -> float:
    return 1 - (1 - p) ** 3


def ease_in(p: float) -> float:
    return p ** 3


def ease_in_out(p: float) -> float:
    return 4 * p ** 3 if p < 0.5 else 1 - (-2 * p + 2) ** 3 / 2


def ease_back(p: float) -> float:
    c = 1.70158
    return 1 + (c + 1) * (p - 1) ** 3 + c * (p - 1) ** 2


def mix(c1, c2, a: float) -> tuple:
    return tuple(int(x + (y - x) * a) for x, y in zip(c1, c2))


def camera(t: float, dur: float, motion: dict) -> float:
    """Zoom factor: optional entry hit (lands zoomed in, snaps back), then an optional slow push."""
    hit = motion["punch"] * (1 - ease_out(prog(t, 0.0, 0.22)))
    return 1 + hit + motion["push"] * prog(t, 0.0, dur)


def shake(t: float, at: float, amp: float = 14, length: float = 0.18, scale: float = 1.0) -> tuple:
    """Decaying camera shake offset (x, y) starting at time `at`; `scale` 0 disables it."""
    p = prog(t, at, at + length)
    if p <= 0 or p >= 1 or scale <= 0:
        return 0.0, 0.0
    k = amp * scale * (1 - p)
    return k * math.sin(t * 90), k * math.cos(t * 77)


@lru_cache(maxsize=64)
def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, max(1, size) * S)


@lru_cache(maxsize=4)
def backdrop(bg: tuple, spot: tuple, w: int, h: int) -> Image.Image:
    """Base colour with a soft radial glow of `spot` behind the content (lighter spot = v1 lift)."""
    small = Image.new("RGB", (w // 16, h // 16))
    cx, cy, reach = small.width / 2, small.height * 0.38, small.height * 0.55
    px = small.load()
    for y in range(small.height):
        for x in range(small.width):
            d = min(1.0, ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 / reach)
            px[x, y] = mix(bg, spot, (1 - d) ** 2)
    return small.resize((w, h), Image.BICUBIC)


@lru_cache(maxsize=4)
def dotted(bg: tuple, spot: tuple, dot: tuple, w: int, h: int, gap: int) -> Image.Image:
    """Backdrop with a faint dot grid (the light 'whiteboard' look), gap in output pixels."""
    img = backdrop(bg, spot, w, h).copy()
    d = ImageDraw.Draw(img)
    r = 2 * S
    for y in range(gap * S // 2, h, gap * S):
        for x in range(gap * S // 2, w, gap * S):
            d.ellipse([x - r, y - r, x + r, y + r], fill=dot)
    return img


class Canvas:
    def __init__(self, style: dict, w: int = 1080, h: int = 1920, params: dict | None = None):
        self.style, self.w, self.h = style, w, h
        self.params = params or {}  # per-use wording from edit.json broll[].params, for reusable cards
        self.bg = tuple(style["spot"])  # objects sit on the spotlight, so fake alpha blends toward it
        if style.get("dots"):
            self.img = dotted(tuple(style["bg"]), tuple(style["spot"]), tuple(style["dots"]), w * S, h * S, 40).copy()
        else:
            self.img = backdrop(tuple(style["bg"]), tuple(style["spot"]), w * S, h * S).copy()
        self.d = ImageDraw.Draw(self.img)
        self.offset = (0.0, 0.0)

    def col(self, name_or_rgb, alpha: float = 1.0) -> tuple:
        rgb = tuple(self.style[name_or_rgb]) if isinstance(name_or_rgb, str) else name_or_rgb
        return mix(self.bg, rgb, clamp(alpha))

    def _font(self, kind: str, size: int):
        return font(self.style[{"heavy": "font_heavy", "bold": "font_bold", "head": "font_head"}[kind]], size)

    def text(self, txt: str, x: float, y: float, size: int, color="fg", alpha=1.0,
             kind="heavy", anchor="mm", stroke=0) -> None:
        if alpha <= 0.01:  # an invisible pass would still paint bg-coloured glyphs over other text
            return
        self.d.text((x * S, y * S), txt, font=self._font(kind, size), fill=self.col(color, alpha), anchor=anchor,
                    stroke_width=stroke * S, stroke_fill=self.col("ink", alpha) if stroke else None)

    def shake(self, t: float, at: float, amp: float = 14) -> None:
        """Shake the frame from `at`, scaled by the preset's motion.shake (0 = never)."""
        self.offset = shake(t, at, amp, scale=self.style["motion"]["shake"])

    def headline(self, t: float, line1: str, line2: str = "", y: float = 270, size: int = 132) -> None:
        """Condensed two-line headline, white then yellow.

        With motion.headline_bounce each line drops in with overshoot; otherwise it fades up gently.
        """
        bounce = self.style["motion"]["headline_bounce"]
        for i, (txt, color) in enumerate(((line1, "fg"), (line2, "accent"))):
            if not txt:
                continue
            if bounce:
                p = prog(t, 0.04 + i * 0.08, 0.30 + i * 0.08)
                k = ease_back(p)
                self.text(txt, 540, y + i * size * 0.98 - 60 * (1 - k), int(size * (0.7 + 0.3 * k)),
                          color=color, alpha=min(1.0, p * 3), kind="head")
            else:
                p = ease_out(prog(t, i * 0.12, 0.4 + i * 0.12))
                self.text(txt, 540, y + i * size * 0.98 + 30 * (1 - p), size, color=color, alpha=p, kind="head")

    def rect(self, x0, y0, x1, y1, color, alpha=1.0, radius=0, outline=None, width=0) -> None:
        if alpha <= 0.01:
            return
        self.d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=radius * S,
                                 fill=self.col(color, alpha) if color else None,
                                 outline=self.col(outline, alpha) if outline else None, width=int(width * S))

    def circle(self, cx, cy, r, fill=None, outline=None, width=0, alpha=1.0) -> None:
        if alpha <= 0.01 or r <= 0:
            return
        box = [(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S]
        self.d.ellipse(box, fill=self.col(fill, alpha) if fill else None,
                       outline=self.col(outline, alpha) if outline else None, width=int(width * S))

    def ellipse(self, cx, cy, rx, ry, fill=None, outline=None, width=0, alpha=1.0) -> None:
        if alpha <= 0.01:
            return
        box = [(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S]
        self.d.ellipse(box, fill=self.col(fill, alpha) if fill else None,
                       outline=self.col(outline, alpha) if outline else None, width=int(width * S))

    def arc(self, cx, cy, r, start, end, color, width, alpha=1.0) -> None:
        if alpha <= 0.01:
            return
        box = [(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S]
        self.d.arc(box, start, end, fill=self.col(color, alpha), width=int(width * S))

    def polygon(self, pts, color, alpha=1.0) -> None:
        if alpha > 0.01:
            self.d.polygon([(x * S, y * S) for x, y in pts], fill=self.col(color, alpha))

    def line(self, pts, color, width, alpha=1.0, caps=True) -> None:
        if alpha <= 0.01 or len(pts) < 2:
            return
        self.d.line([(x * S, y * S) for x, y in pts], fill=self.col(color, alpha), width=int(width * S), joint="curve")
        if caps:
            for x, y in (pts[0], pts[-1]):
                self.circle(x, y, width / 2, fill=color, alpha=alpha)

    def paste_rotated(self, layer: Image.Image, cx: float, cy: float, angle: float) -> None:
        """Paste an RGBA layer (drawn at S scale) centred on (cx, cy), rotated by angle degrees."""
        rot = layer.rotate(angle, resample=Image.BICUBIC, expand=True)
        self.img.paste(rot, (int(cx * S - rot.width / 2), int(cy * S - rot.height / 2)), rot)

    def frame(self, zoom: float = 1.0) -> bytes:
        """Final frame: apply camera zoom/offset about the centre, downsample to output size."""
        W, H = self.img.size
        cw, ch = W / zoom, H / zoom
        ox, oy = self.offset
        x0 = clamp((W - cw) / 2 - ox * S, 0, W - cw)  # shake can't push the crop off the canvas
        y0 = clamp((H - ch) / 2 - oy * S, 0, H - ch)
        return self.img.resize((self.w, self.h), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch)).tobytes()
