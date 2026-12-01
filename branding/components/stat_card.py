"""StatCard: one real number with clear hierarchy. Never invent statistics: value and context are required and
the value is shown exactly as given (no count-up through made-up intermediate numbers).

Params: metric (required, e.g. "Edit time"), value (required, e.g. "55 s"), context (required), source, date.
"""
from brand import BrandError, Frame, fade_out, reveal

NAME, OVERLAY, DEFAULT_DURATION = "StatCard", False, 3.5
SAMPLE = {"metric": "Edit time per video", "value": "55 s", "context": "from upload to a finished, captioned cut",
          "source": "My video-studio pipeline", "date": "2026-11-26"}


def render(fr: Frame, t: float, dur: float, p: dict) -> None:
    for key in ("metric", "value", "context"):
        if not str(p.get(key, "")).strip():
            raise BrandError(f"StatCard needs a real '{key}' — never invent statistics")
    x0, y0, x1, y1 = fr.fmt.safe
    out = fade_out(t, dur)
    r_m, r_v, r_c, r_s = (reveal(t, d) for d in (0.0, 0.12, 0.3, 0.45))
    rise = fr.px(24)
    w = (x1 - x0) * (1.0 if fr.fmt.portrait else 0.7)
    cy = fr.at(0.45 if fr.fmt.portrait else 0.38)
    value = fr.text(p["value"], x0, cy, 210 if fr.fmt.portrait else 150, "foreground", role="display", weight=600, align="left",
                    valign="middle", max_width=w, max_lines=1, line_height=1.0, alpha=r_v * out,
                    dy=(1 - r_v) * rise, on="background", min_scale=0.45)
    fr.text(p["metric"], x0, value.box[1] - fr.px(34), 30, "secondary", role="technical", weight=500, upper=True,
            tracking_em=0.1, align="left", valign="bottom", max_width=w, max_lines=2, alpha=r_m * out,
            on="background")
    fr.rect((x0, value.box[3] + fr.px(34), x0 + fr.px(64) * r_c, value.box[3] + fr.px(38)), "decorative",
            alpha=out)
    fr.text(p["context"], x0, value.box[3] + fr.px(66), 44, "foreground", weight=500, align="left", max_width=w,
            max_lines=3, line_height=1.25, alpha=r_c * out, dy=(1 - r_c) * rise * 0.5, on="background")
    src = " · ".join(s for s in (p.get("source"), p.get("date")) if s)
    if src:
        fr.text(src, x0, fr.content_bottom, 26, "secondary", role="technical", weight=400, align="left", valign="bottom",
                max_width=w, max_lines=2, alpha=r_s * out, on="background")
