"""LowerThird: name + description over footage.

Params: name (required), description, category, position ("left" | "right"), y (reference px from the top of the
safe area to the bottom of the lower third; default sits just above the caption zone).
"""
from brand import Frame, fade_out, reveal

NAME, OVERLAY, DEFAULT_DURATION = "LowerThird", True, 4.0
SAMPLE = {"name": "Malik Stewart", "description": "Software engineer · Creator of PickleBatch", "category": "Build Log"}


def render(fr: Frame, t: float, dur: float, p: dict) -> None:
    x0, y0, x1, y1 = fr.fmt.safe
    out = fade_out(t, dur)
    r_bar, r_name, r_desc = reveal(t, 0.0), reveal(t, 0.1), reveal(t, 0.22)
    slide = fr.px(16)
    right = p.get("position") == "right"
    max_w = (x1 - x0) * (0.85 if fr.fmt.portrait else 0.45)
    bottom = y0 + fr.px(p["y"]) if p.get("y") else y1 - fr.px(230 if fr.fmt.portrait else 150)
    pad, bar = fr.px(28), fr.px(5)
    # measure first (alpha 0) so the panel hugs the text
    probes = [fr.text(p["name"], 0, 0, 44, "linen", weight=700, align="left", max_width=max_w, max_lines=1,
                      alpha=0, essential=False)]
    if p.get("description"):
        probes.append(fr.text(p["description"], 0, 0, 32, "sand", weight=500, align="left", max_width=max_w,
                              max_lines=2, alpha=0, essential=False))
    if p.get("category"):
        probes.append(fr.text(p["category"], 0, 0, 24, "sand", role="technical", weight=500, upper=True,
                              tracking_em=0.1, align="left", max_width=max_w, max_lines=1, alpha=0, essential=False))
    del fr.boxes[-len(probes):]
    gaps = fr.px(12)
    heights = [b.box[3] - b.box[1] for b in probes]
    inner_h = sum(heights) + gaps * (len(probes) - 1)
    inner_w = max(b.box[2] - b.box[0] for b in probes)
    top = bottom - inner_h - 2 * pad
    left = x1 - inner_w - 2 * pad - bar if right else x0
    fr.scrim((left, top, left + bar + inner_w + 2 * pad, bottom), alpha=0.62 * r_bar * out, radius=fr.px(6))
    bar_h = (bottom - top) * r_bar
    fr.rect((left, bottom - bar_h, left + bar, bottom), "sand", alpha=out)
    tx = left + bar + pad
    y = top + pad
    order = [("category", 24, "sand", "technical", 500, r_desc), ("name", 44, "linen", "functional", 700, r_name),
             ("description", 32, "sand", "functional", 500, r_desc)]
    for key, size, color, role, weight, r in order:
        if not p.get(key):
            continue
        tb = fr.text(p[key], tx - (1 - r) * slide, y, size, color, role=role, weight=weight, align="left",
                     max_width=max_w, max_lines=2 if key == "description" else 1, alpha=r * out, on="onyx",
                     upper=key == "category", tracking_em=0.1 if key == "category" else 0)
        y = tb.box[3] + gaps
