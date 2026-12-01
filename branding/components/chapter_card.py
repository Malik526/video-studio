"""ChapterCard: oversized editorial chapter number, title, optional description; lots of negative space.

Params: number (required), title (required), description, label (default "Chapter").
"""
from brand import TOKENS, Frame, ease_out_cubic, fade_out, prog, reveal

NAME, OVERLAY, DEFAULT_DURATION = "ChapterCard", False, 3.0
SAMPLE = {"number": 2, "title": "Do the work.", "description": "Trust God with the outcome."}


def render(fr: Frame, t: float, dur: float, p: dict) -> None:
    x0, y0, x1, y1 = fr.fmt.safe
    tr = TOKENS["motion"]["chapterTransitionMs"] / 1000
    enter = ease_out_cubic(prog(t, 0, tr))
    out = fade_out(t, dur) * enter
    rise = fr.px(28)
    r_title, r_desc = reveal(t, 0.12), reveal(t, 0.28)
    cy = fr.at(0.55 if fr.fmt.portrait else 0.5)
    w = (x1 - x0) * (0.95 if fr.fmt.portrait else 0.6)
    label = f"{p.get('label', 'Chapter')} {int(p['number']):02d}"
    num = fr.text(f"{int(p['number']):02d}", x0, cy - fr.px(40), 240 if fr.fmt.portrait else 150, "secondary",
                  role="display", weight=500,
                  italic=True, align="left", valign="bottom", max_lines=1, alpha=out,
                  dy=(1 - enter) * rise, essential=False, line_height=1.0)
    fr.text(label, x0, num.box[1] - fr.px(18), 28, "secondary", role="technical", weight=500, upper=True,
            tracking_em=0.12, align="left", valign="bottom", max_lines=1, alpha=out, on="background")
    fr.rect((x0, cy - fr.px(10), x0 + fr.px(72) * enter, cy - fr.px(6)), "decorative", alpha=out)
    title = fr.text(p["title"], x0, cy + fr.px(22), 84, "foreground", role="display", weight=600, align="left",
                    max_width=w, max_lines=2, line_height=1.06, alpha=r_title * out * enter,
                    dy=(1 - r_title) * rise * 0.6, on="background")
    if p.get("description"):
        fr.text(p["description"], x0, title.box[3] + fr.px(26), 40, "secondary", weight=500, align="left",
                max_width=w, max_lines=3, line_height=1.25, alpha=r_desc * out, dy=(1 - r_desc) * rise * 0.5,
                on="background")
