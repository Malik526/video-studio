"""'Attached to the outcome': a chain pulls on a trophy, then snaps."""
import math

from .common import Canvas, ease_out, prog

SNAP = 0.95  # seconds into the card
K = 1.35  # trophy scale
HX, HY = 452, 800  # where the chain meets the trophy handle
LINK = 60


def trophy(c: Canvas, x: float, y: float) -> None:
    c.arc(x - 130 * K, y - 30 * K, 58 * K, 90, 270, "accent", 18 * K)
    c.arc(x + 130 * K, y - 30 * K, 58 * K, -90, 90, "accent", 18 * K)
    c.polygon([(x - 140 * K, y - 100 * K), (x + 140 * K, y - 100 * K), (x + 95 * K, y + 70 * K),
               (x - 95 * K, y + 70 * K)], "accent")
    c.ellipse(x, y + 70 * K, 95 * K, 40 * K, fill="accent")
    c.rect(x - 22 * K, y + 90 * K, x + 22 * K, y + 170 * K, "accent")
    c.rect(x - 90 * K, y + 165 * K, x + 90 * K, y + 205 * K, "accent", radius=10 * K)
    c.text("1", x, y - 10 * K, int(90 * K), color="spot", kind="head")


def link(c: Canvas, x: float, y: float, i: int, alpha: float = 1.0) -> None:
    if i % 2 == 0:
        c.ellipse(x, y, 40, 22, outline="fg", width=12, alpha=alpha)
    else:
        c.line([(x - 32, y), (x + 32, y)], "fg", 15, alpha=alpha)


def draw(c: Canvas, t: float, dur: float) -> None:
    c.headline(t, "ATTACHED TO", "THE OUTCOME")
    tx, ty = 690, 820
    trophy(c, tx, ty + 6 * math.sin(t * 9) * (t < SNAP))

    n = int((HX + 60) / LINK)  # runs off the left edge, like something is pulling on it
    if t < SNAP:
        tug = 4 * math.sin(t * 40)  # tension jitter
        for i in range(n):
            link(c, HX - i * LINK, HY + tug * (i % 2), i)
        return

    dt = t - SNAP
    c.shake(t, SNAP)
    brk = n // 2
    # handle side swings down from the trophy
    swing = math.pi - (math.pi * 0.42) * ease_out(prog(dt, 0, 0.35)) + 0.12 * math.sin(dt * 18) * (1 - prog(dt, 0, 0.6))
    for i in range(brk):
        d = i * LINK
        link(c, HX + d * math.cos(swing), HY + d * math.sin(swing), i)
    # loose end falls away
    fall = 0.5 * 5200 * dt ** 2
    for i in range(brk + 1, n):
        link(c, HX - i * LINK - 60 * dt, HY + fall, i, alpha=1 - prog(dt, 0.2, 0.5))
    # burst at the break
    burst = 1 - prog(dt, 0, 0.2)
    bx = HX - brk * LINK
    for k in range(8):
        a = k * math.pi / 4
        r0, r1 = 20 + 60 * (1 - burst), 50 + 110 * (1 - burst)
        c.line([(bx + r0 * math.cos(a), HY + r0 * math.sin(a)), (bx + r1 * math.cos(a), HY + r1 * math.sin(a))],
               "accent", 8, alpha=burst)
