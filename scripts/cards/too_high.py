"""'Don't get too high': a green line rockets up to the top of the chart."""
from .common import Canvas, ease_out, prog
from .trend import draw_trend

PTS = [(130, 1120), (270, 1010), (360, 1060), (500, 860), (590, 920), (740, 700), (820, 740), (930, 600)]


def draw(c: Canvas, t: float, dur: float) -> None:
    c.headline(t, "DON'T GET", "TOO HIGH")
    tip = draw_trend(c, t, PTS, "good")
    pop = ease_out(prog(t, 0.5, 0.7))
    c.text("+ +", tip[0] - 40, tip[1] - 80, int(70 * pop), color="good", kind="head")
