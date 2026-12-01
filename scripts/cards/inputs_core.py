"""'Get your joy from the inputs': a glowing INPUTS core pops in and sends out ripples."""
import math

from .common import Canvas, ease_back, prog

CX, CY, R = 540, 880, 170


def draw(c: Canvas, t: float, dur: float) -> None:
    c.headline(t, "JOY FROM", "THE INPUTS")
    pop = ease_back(prog(t, 0.05, 0.32))
    for k in range(3):  # ripples, staggered
        p = ((t - 0.25) * 0.9 + k / 3) % 1 if t > 0.25 else 0
        if p > 0:
            c.circle(CX, CY, R + 210 * p, outline="accent", width=7, alpha=(1 - p) * 0.8)
    for k in range(4):  # orbiting reps
        a = t * 2.2 + k * math.pi / 2
        c.circle(CX + 265 * math.cos(a), CY + 265 * math.sin(a), 20 * pop, fill="fg")
    c.circle(CX, CY, R * pop, fill="accent")
    c.text("INPUTS", CX, CY + 4, int(64 * pop), color="spot", kind="heavy")
