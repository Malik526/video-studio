"""'The outcome is not your job' card (v1): headline, then a red stamp on the line 'It's not your job'."""
from .common import Canvas, ease_back, ease_out, prog

STAMP_AT = 2.0  # seconds into the card, lines up with "It's not your job"


def draw(c: Canvas, t: float, dur: float) -> None:
    a = ease_out(prog(t, 0.0, 0.35))
    c.text("THE OUTCOME", 540, 640 + 50 * (1 - a), 104, alpha=a)

    b = ease_out(prog(t, 0.9, 1.3))
    c.text("is out of your hands", 540, 790, 52, color="muted", alpha=b, kind="bold")

    s = prog(t, STAMP_AT - 0.15, STAMP_AT + 0.1)
    if s > 0:
        k = ease_back(s)
        w, h = 620 * k, 130 * k
        c.rect(540 - w / 2, 1010 - h / 2, 540 + w / 2, 1010 + h / 2, "bad", radius=24 * k)
        c.text("NOT YOUR JOB", 540, 1012, int(64 * k) or 1, color="fg")
