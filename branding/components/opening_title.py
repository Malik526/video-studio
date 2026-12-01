"""OpeningTitle: editorial hook at the start of a video.

Params: headline (required), subtitle, series, episode, style ("editorial" = Playfair Display, "technical" =
Manrope Bold for product/technical hooks), overlay (draw over footage instead of a card).
"""
from brand import Frame, fade_out, reveal

NAME, OVERLAY, DEFAULT_DURATION = "OpeningTitle", False, 3.0
SAMPLE = {"headline": "Find joy in the work.", "subtitle": "What I learned building an app on nights and weekends",
          "series": "Reflections", "episode": 3, "style": "editorial"}


def render(fr: Frame, t: float, dur: float, p: dict) -> None:
    x0, y0, x1, y1 = fr.fmt.safe
    out = fade_out(t, dur)
    rise = fr.px(24)
    on = None if fr.transparent else "background"
    shadow = fr.transparent
    # block sits a little above the optical centre of the safe area, left-aligned like an editorial page
    cy = fr.at(0.5 if fr.fmt.portrait else 0.44)
    width = (x1 - x0) * (0.92 if fr.fmt.portrait else 0.62)

    meta = " · ".join(s for s in (p.get("series", ""), f"EP {int(p['episode']):02d}" if p.get("episode") else "") if s)
    r_rule, r_meta, r_head, r_sub = reveal(t, 0.0), reveal(t, 0.08), reveal(t, 0.16), reveal(t, 0.36)

    technical = p.get("style") == "technical"
    head = fr.text(p["headline"], x0, cy, 100, "foreground", role="functional" if technical else "display",
                   weight=700 if technical else 600, align="left", valign="middle", max_width=width, max_lines=3,
                   line_height=1.08, tracking_em=-0.02 if technical else -0.01, alpha=r_head * out,
                   dy=(1 - r_head) * rise, shadow=shadow, on=on)
    top = head.box[1]
    if meta:
        fr.text(meta, x0, top - fr.px(36), 28, "secondary", role="technical", weight=500, align="left",
                valign="bottom", upper=True, tracking_em=0.08, alpha=r_meta * out, dy=(1 - r_meta) * rise * 0.5,
                shadow=shadow, on=on, max_lines=1)
        rule_y = top - fr.px(36) - fr.px(28) * 1.6 - fr.px(30)
    else:
        rule_y = top - fr.px(40)
    fr.rect((x0, rule_y, x0 + fr.px(72) * r_rule, rule_y + fr.px(4)), "decorative", alpha=out)
    if p.get("subtitle"):
        fr.text(p["subtitle"], x0, head.box[3] + fr.px(34), 40, "secondary", role="functional", weight=500,
                align="left", max_width=width, max_lines=3, line_height=1.25, alpha=r_sub * out,
                dy=(1 - r_sub) * rise * 0.6, shadow=shadow, on=on)
