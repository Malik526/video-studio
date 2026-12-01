"""Shared trend-line chart used by the too_high / too_low cards: a jagged line drawn fast, arrow at the tip."""
import math

from .common import Canvas, ease_out, prog

LEFT, RIGHT, TOP, BOTTOM = 130, 950, 560, 1160


def grid(c: Canvas) -> None:
    for k in range(5):
        y = TOP + (BOTTOM - TOP) * k / 4
        c.line([(LEFT, y), (RIGHT, y)], "muted", 2, alpha=0.18, caps=False)


def draw_trend(c: Canvas, t: float, pts: list, color: str, draw_end: float = 0.55) -> tuple:
    """Draw the polyline up to its revealed length; return the tip (x, y)."""
    grid(c)
    seg = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    goal = sum(seg) * ease_out(prog(t, 0.08, draw_end))
    shown, run = [pts[0]], 0.0
    for (a, b), L in zip(zip(pts, pts[1:]), seg):
        if run + L >= goal:
            f = (goal - run) / L if L else 0
            shown.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
            break
        shown.append(b)
        run += L
    c.line(shown, color, 14)
    tip, prev = shown[-1], shown[-2] if len(shown) > 1 else pts[0]
    ang = math.atan2(tip[1] - prev[1], tip[0] - prev[0])
    head = [(tip[0] + 46 * math.cos(ang), tip[1] + 46 * math.sin(ang)),
            (tip[0] + 34 * math.cos(ang + 2.4), tip[1] + 34 * math.sin(ang + 2.4)),
            (tip[0] + 34 * math.cos(ang - 2.4), tip[1] + 34 * math.sin(ang - 2.4))]
    c.polygon(head, color)
    return tip
