"""ProductCallout: a product or tool, shown as it really looks, with one clear benefit.

Params: product (required), feature (required), image (path to a real product photo/screenshot; exempt from the
palette and never recolored), description, category, disclosure (e.g. "Gifted by ...", "My own product").
"""
from brand import Frame, fade_out, reveal

NAME, OVERLAY, DEFAULT_DURATION = "ProductCallout", False, 4.0
SAMPLE = {"product": "PickleBatch", "feature": "Upload once. Post to Instagram, TikTok and YouTube.",
          "description": "Schedule a week of videos into one queue.", "category": "Made by Malik",
          "disclosure": "My own product", "image": None}


def render(fr: Frame, t: float, dur: float, p: dict) -> None:
    x0, y0, x1, y1 = fr.fmt.safe
    W, H = fr.fmt.w, fr.fmt.h
    out = fade_out(t, dur)
    r_img, r_cat, r_name, r_feat, r_desc = (reveal(t, d) for d in (0.0, 0.1, 0.18, 0.3, 0.42))
    rise = fr.px(20)
    img = p.get("image")
    cb = fr.content_bottom
    if fr.fmt.portrait:
        img_box = (x0, y0, x1, fr.at(0.46))
        tx, ty, tw = x0, (img_box[3] + fr.px(56)) if img else fr.at(0.25), x1 - x0
    else:
        img_box = (x0, y0, x0 + (x1 - x0) * 0.5, cb)
        tx = (img_box[2] + fr.px(64)) if img else x0
        tw, ty = x1 - tx, fr.at(0.08 if img else 0.15)
    if img:
        fr.image(img, img_box, radius=fr.px(18), alpha=r_img * out)
    y = ty
    if p.get("category"):
        tb = fr.text(p["category"], tx, y + (1 - r_cat) * rise * 0.5, 28, "secondary", role="technical",
                     weight=500, upper=True, tracking_em=0.08, align="left", max_width=tw, max_lines=1,
                     alpha=r_cat * out, on="background")
        y = tb.box[3] + fr.px(22)
    tb = fr.text(p["product"], tx, y, 84, "foreground", role="display", weight=600, align="left", max_width=tw,
                 max_lines=2, line_height=1.05, alpha=r_name * out, dy=(1 - r_name) * rise, on="background")
    y = tb.box[3] + fr.px(30)
    fr.rect((tx, y, tx + fr.px(56) * r_name, y + fr.px(4)), "decorative", alpha=out)
    y += fr.px(34)
    tb = fr.text(p["feature"], tx, y, 44, "foreground", weight=600, align="left", max_width=tw, max_lines=3,
                 line_height=1.2, alpha=r_feat * out, dy=(1 - r_feat) * rise * 0.6, on="background")
    y = tb.box[3] + fr.px(20)
    if p.get("description"):
        fr.text(p["description"], tx, y, 34, "secondary", weight=500, align="left", max_width=tw, max_lines=3,
                line_height=1.3, alpha=r_desc * out, dy=(1 - r_desc) * rise * 0.6, on="background")
    if p.get("disclosure"):
        fr.text(p["disclosure"], tx, fr.content_bottom, 24, "secondary", role="technical", weight=400, upper=True,
                tracking_em=0.08, align="left", valign="bottom", max_width=tw, max_lines=1, alpha=r_desc * out,
                on="background")
