"""Circle of control (v1): outcomes ring sits outside your control, inputs core is where the glory lives."""
import math

from .common import Canvas, ease_back, ease_out, prog

CX, CY, R_OUT, R_IN = 540, 700, 380, 190


def draw(c: Canvas, t: float, dur: float) -> None:
    # outer ring sweeps in, then turns red as "outside of your control" lands
    sweep = ease_out(prog(t, 0.0, 0.9))
    red = prog(t, 1.4, 2.0) * (1 - prog(t, 3.0, 3.5) * 0.6)
    ring = tuple(int(m + (b - m) * red) for m, b in zip(c.style["muted"], c.style["bad"]))
    if sweep > 0:
        c.arc(CX, CY, R_OUT, -90, -90 + 360 * sweep, ring, 12)
    c.text("OUTCOMES", CX, CY - 288, 56, color=ring, alpha=ease_out(prog(t, 0.4, 0.9)))

    warn = ease_out(prog(t, 1.3, 1.8)) * (1 - prog(t, 3.0, 3.3))
    c.text("OUTSIDE YOUR CONTROL", CX, 1150, 50, color="bad", alpha=warn)

    # inputs core pops in on "and you must get all your glory..."
    pop = prog(t, 3.1, 3.6)
    if pop > 0:
        r = R_IN * ease_back(pop)
        pulse = 0.5 + 0.5 * math.sin(max(0.0, t - 3.6) * 4)
        glow = prog(t, 3.6, 4.0)
        c.circle(CX, CY, r + 26 + 10 * pulse, outline="accent", width=5, alpha=0.35 * glow)
        c.circle(CX, CY, r, fill="accent")
        c.text("INPUTS", CX, CY + 4, max(1, int(62 * ease_back(pop))), color="bg")

    good = ease_out(prog(t, 4.6, 5.0))
    c.text("YOUR GLORY LIVES HERE", CX, 1150, 50, color="accent", alpha=good)
