"""Thumbnail: one focal image, one short headline, strong contrast. A still: t and dur are ignored.

Params: headline (required, keep it to a few words), image (subject photo; exempt from the palette), category.
Render in the format of the destination (vertical / landscape / square).
"""
from brand import Frame

NAME, OVERLAY, DEFAULT_DURATION = "Thumbnail", False, 1.0
SAMPLE = {"headline": "I built my own video editor", "category": "Build Log", "image": None}


def render(fr: Frame, t: float, dur: float, p: dict) -> None:
    W, H = fr.fmt.w, fr.fmt.h
    x0, y0, x1, y1 = fr.fmt.safe
    img = p.get("image")
    lines = 3
    if W <= H:  # vertical and square: image on top, headline panel below
        split = H * (0.6 if fr.fmt.portrait else 0.46)
        if img:
            fr.image(img, (0, 0, W, split))
        panel = (0, split, W, H)
        tx, ty, tw = x0, split + fr.px(56), x1 - x0
        lines = 3 if fr.fmt.portrait else 2
    else:
        split = W * 0.46
        if img:
            fr.image(img, (split, 0, W, H))
        panel = (0, 0, split, H)
        tx, ty, tw = x0, y0 + (y1 - y0) * 0.22, split - x0 - fr.px(60)
    fr.rect(panel, "background")
    y = ty
    if p.get("category"):
        tb = fr.text(p["category"], tx, y, 30, "secondary", role="technical", weight=500, upper=True,
                     tracking_em=0.1, align="left", max_width=tw, max_lines=1, on="background")
        y = tb.box[3] + fr.px(26)
    fr.text(p["headline"], tx, y, 112, "foreground", role="display", weight=600, align="left", max_width=tw,
            max_lines=lines, line_height=1.04, tracking_em=-0.01, on="background")
