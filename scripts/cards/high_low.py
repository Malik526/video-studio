"""Emotional swing chart (v1): a spike labelled TOO HIGH, a dip labelled TOO LOW, then a level line."""
import math

from .common import Canvas, ease_in_out, ease_out, mix, prog

X0, X1, BASE, AMP = 110, 970, 760, 320
PEAK_X, DIP_X = 0.28, 0.62


def bump(x: float, c: float, w: float) -> float:
    d = (x - c) / w
    return 0.5 * (1 + math.cos(math.pi * d)) if abs(d) < 1 else 0.0


def y_at(x: float) -> float:
    return BASE - AMP * bump(x, PEAK_X, 0.17) + AMP * bump(x, DIP_X, 0.17)


def reveal(t: float, dur: float) -> float:
    """How far along the chart (0..1) the line has been drawn at time t."""
    if t < 2.4:
        return 0.42 * ease_in_out(prog(t, 0.1, 1.1))
    if t < 5.4:
        return 0.42 + 0.38 * ease_in_out(prog(t, 2.4, 4.6))
    return 0.80 + 0.20 * ease_out(prog(t, 5.4, 6.4))


def draw(c: Canvas, t: float, dur: float) -> None:
    calm = prog(t, 5.4, 6.0)
    top_a = ease_out(prog(t, 0.0, 0.4)) * (1 - calm)
    c.text("YOUR EMOTIONS", 540, 300, 50, color="muted", alpha=top_a, kind="bold")
    c.text("STAY LEVEL", 540, 300, 92, color="accent", alpha=ease_out(prog(t, 6.0, 6.4)))

    c.line([(X0, BASE), (X1, BASE)], "muted", 3, alpha=0.25)
    xr = reveal(t, dur)
    swing = mix(c.style["fg"], c.style["muted"], calm * 0.7)
    steps = 160
    pts = [(X0 + (X1 - X0) * i / steps * xr, y_at(i / steps * xr)) for i in range(steps + 1)]
    flat_from = next((i for i, (x, _) in enumerate(pts) if (x - X0) / (X1 - X0) > 0.80), None)
    swing_pts = pts[: flat_from + 1] if flat_from is not None else pts
    if len(swing_pts) > 1:
        c.line(swing_pts, swing, 10)
    if flat_from is not None and len(pts) - flat_from > 1:
        c.line(pts[flat_from:], "accent", 12)
        c.circle(*pts[-1], 14, fill="accent")
    elif len(pts) > 1:
        c.circle(*pts[-1], 14, fill="fg")

    hi = ease_out(prog(t, 0.6, 1.0)) * (1 - calm * 0.6)
    c.text("TOO HIGH", X0 + (X1 - X0) * PEAK_X, BASE - AMP - 70, 58, color="accent", alpha=hi)
    lo = ease_out(prog(t, 4.3, 4.7)) * (1 - calm * 0.6)
    c.text("TOO LOW", X0 + (X1 - X0) * DIP_X, BASE + AMP + 70, 58, color="bad", alpha=lo)
