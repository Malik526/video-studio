"""'Or too low': a red line crashes to the bottom of the chart, with a jolt when it lands."""
from .common import Canvas
from .trend import draw_trend

PTS = [(130, 600), (260, 700), (350, 660), (480, 860), (580, 820), (720, 1040), (800, 1000), (930, 1150)]
LAND = 0.55


def draw(c: Canvas, t: float, dur: float) -> None:
    c.headline(t, "OR TOO", "LOW")
    draw_trend(c, t, PTS, "bad", draw_end=LAND)
    c.shake(t, LAND, amp=16)
