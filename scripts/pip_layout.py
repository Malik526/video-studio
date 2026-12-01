"""Face-to-corner B-roll layout ("pip"): the speaker shrinks into a rounded tile while the card rises behind them.

At a card's first frame the speaker is still full screen, so the cut in is invisible. Over `transition` seconds the
face resizes from the bottom-right toward the top-left into the tile, and the card content slides up from below.
At the end the same move plays in reverse. The speaker keeps talking in the tile the whole time.

Config (preset broll.pip): {"tile": [x, y, w, h], "radius": 44, "border": 8, "transition": 0.45,
                            "face_y": 0.38, "content_shift": 200, "rise": 500}
"""
from PIL import Image, ImageDraw

from cards.common import ease_in_out, prog


def _lerp(a: float, b: float, p: float) -> float:
    return a + (b - a) * p


def amount(t: float, dur: float, transition: float, grow_back: bool = True) -> float:
    """0 = full-screen speaker, 1 = speaker in the tile. grow_back=False holds the tile to the end (closing card)."""
    out = 1 - ease_in_out(prog(t, dur - transition, dur)) if grow_back else 1.0
    return min(ease_in_out(prog(t, 0, transition)), out)


def composite(card: bytes, face: bytes, t: float, dur: float, cfg: dict, bg: tuple, w: int, h: int,
              grow_back: bool = True) -> bytes:
    p = amount(t, dur, cfg["transition"], grow_back)
    if p <= 0.001:
        return face

    out = Image.new("RGB", (w, h), bg)
    card_img = Image.frombytes("RGB", (w, h), card)
    out.paste(card_img, (0, int(cfg["content_shift"] + (1 - p) * cfg["rise"])))

    tx, ty, tw, th = cfg["tile"]
    dx, dy = _lerp(0, tx, p), _lerp(0, ty, p)
    dw, dh = _lerp(w, tw, p), _lerp(h, th, p)
    # crop the source to the tile's current shape, full width, drifting toward the face
    cw = w
    ch = min(h, cw * dh / dw)
    cy = _lerp(h / 2, h * cfg["face_y"], p)
    y0 = min(max(cy - ch / 2, 0), h - ch)
    face_img = Image.frombytes("RGB", (w, h), face).resize((max(1, round(dw)), max(1, round(dh))), Image.BICUBIC,
                                                           box=(0, y0, cw, y0 + ch))

    radius = round(cfg["radius"] * p)
    border = round(cfg["border"] * p)
    mask = Image.new("L", face_img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, face_img.width - 1, face_img.height - 1], radius=radius, fill=255)
    if border:
        ImageDraw.Draw(out).rounded_rectangle(
            [dx - border, dy - border, dx + face_img.width + border, dy + face_img.height + border],
            radius=radius + border, fill=(255, 255, 255), outline=(205, 205, 205), width=2)
    out.paste(face_img, (round(dx), round(dy)), mask)
    return out.tobytes()
