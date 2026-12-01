"""'Post to Instagram, TikTok and YouTube, all from one place, all with one video': one video fans out to three.

Each platform lights up as it's named; the headline then swaps to ONE PLACE, then ONE VIDEO.
"""
from .common import Canvas, ease_out, prog

VX, VY = 300, 760
TARGETS = (("INSTAGRAM", 560, 0.25), ("TIKTOK", 760, 1.30), ("YOUTUBE", 960, 2.20))  # name, y, seconds in
HEADLINES = (("POST EVERYWHERE", 0.0, 2.85), ("ALL FROM ONE PLACE", 2.95, 4.35), ("ALL WITH ONE VIDEO", 4.45, 99))


def draw(c: Canvas, t: float, dur: float) -> None:
    for text, a, b in HEADLINES:
        alpha = ease_out(prog(t, a, a + 0.3)) * (1 - prog(t, b - 0.1, b))
        c.text(text, 540, 340, 70, alpha=alpha)

    show = ease_out(prog(t, 0.0, 0.3))
    focus = prog(t, 4.45, 4.75)  # "one video" moment: the source tile gets the accent
    c.rect(VX - 120, VY - 150, VX + 120, VY + 150, "accent" if focus > 0.5 else "fg", radius=26, alpha=show)
    c.polygon([(VX - 30, VY - 45), (VX - 30, VY + 45), (VX + 45, VY)], "spot", alpha=show)
    c.text("1 VIDEO", VX, VY + 200, 40, color="accent" if focus > 0.5 else "muted", alpha=show, kind="bold")

    for name, y, at in TARGETS:
        p = ease_out(prog(t, at - 0.15, at + 0.25))
        x0 = VX + 120
        x1 = x0 + (640 - x0) * p
        c.line([(x0, VY), (x1, VY + (y - VY) * p)], "accent", 6, alpha=p)
        lit = prog(t, at, at + 0.2)
        c.rect(640, y - 50, 980, y + 50, "accent" if lit > 0.5 else "muted", radius=50, alpha=0.35 + 0.65 * max(lit, 0.3))
        c.text(name, 810, y + 2, 40, color="spot" if lit > 0.5 else "fg", kind="bold")
