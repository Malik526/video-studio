"""EndCard: optional closing identity. Defaults to "Malik Stewart" / "Find joy in the work.".

Params: name, motto, cta, handle. Optional in short-form videos — never added automatically.
"""
from brand import TOKENS, Frame, fade_out, reveal

NAME, OVERLAY, DEFAULT_DURATION = "EndCard", False, 3.0
SAMPLE = {"cta": "New videos every week"}  # add "handle" only with Malik's real handle


def render(fr: Frame, t: float, dur: float, p: dict) -> None:
    x0, y0, x1, y1 = fr.fmt.safe
    ident = TOKENS["identity"]
    out = fade_out(t, dur)
    r_n, r_r, r_m, r_c = (reveal(t, d) for d in (0.0, 0.18, 0.3, 0.5))
    rise = fr.px(20)
    cx, cy = (x0 + x1) / 2, fr.at(0.45 if fr.fmt.portrait else 0.4)
    name = fr.text(p.get("name", ident["name"]), cx, cy, 96, "foreground", role="display", weight=600,
                   valign="bottom", max_lines=2, line_height=1.05, alpha=r_n * out, dy=(1 - r_n) * rise,
                   on="background")
    fr.rect((cx - fr.px(36) * r_r, cy + fr.px(30), cx + fr.px(36) * r_r, cy + fr.px(34)), "decorative", alpha=out)
    motto = fr.text(p.get("motto", ident["motto"]), cx, cy + fr.px(66), 48, "secondary", role="display", weight=500,
                    italic=True, max_lines=2, alpha=r_m * out, dy=(1 - r_m) * rise * 0.5, on="background")
    y = motto.box[3] + fr.px(70)
    if p.get("cta"):
        tb = fr.text(p["cta"], cx, y, 40, "foreground", weight=600, max_lines=2, alpha=r_c * out, on="background")
        y = tb.box[3] + fr.px(20)
    if p.get("handle"):
        fr.text(p["handle"], cx, y, 28, "secondary", role="technical", weight=500, max_lines=1, alpha=r_c * out,
                on="background")
