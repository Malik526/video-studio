"""'Posting on multiple accounts wore me down': three platform uploads loop while an energy battery drains to red."""
from .common import Canvas, ease_in_out, ease_out, mix, prog

PLATFORMS = ("INSTAGRAM", "TIKTOK", "YOUTUBE")
DRAINED_AT = 2.5  # seconds in, on "would wear me down"


def draw(c: Canvas, t: float, dur: float) -> None:
    a = ease_out(prog(t, 0.0, 0.35))
    c.text("POSTING EVERYWHERE", 540, 330 + 30 * (1 - a), 74, alpha=a)

    for i, name in enumerate(PLATFORMS):  # each upload bar fills and restarts: the same job, over and over
        y = 500 + i * 130
        row = ease_out(prog(t, 0.1 + i * 0.12, 0.45 + i * 0.12))
        c.text(name, 160, y, 40, color="fg", alpha=row, kind="bold", anchor="lm")
        c.rect(480, y - 16, 920, y + 16, "muted", alpha=0.3 * row, radius=16)
        fill = ((t * (0.9 + 0.25 * i)) + i * 0.3) % 1.0
        if row > 0.5 and fill > 0.03:
            c.rect(480, y - 16, 480 + 440 * fill, y + 16, "accent", alpha=row, radius=16)

    level = 1 - 0.95 * ease_in_out(prog(t, 0.3, DRAINED_AT))
    low = prog(t, DRAINED_AT - 0.6, DRAINED_AT)
    color = mix(c.style["accent"], c.style["bad"], low)
    bx0, by0, bx1, by1 = 290, 920, 740, 1110
    c.text("ENERGY", 540, 875, 40, color="muted", alpha=a, kind="bold")
    c.rect(bx0, by0, bx1, by1, None, outline="fg", width=8, radius=24, alpha=a)
    c.rect(bx1 + 6, 985, bx1 + 30, 1045, "fg", alpha=a, radius=6)
    if level > 0.02:
        c.rect(bx0 + 18, by0 + 18, bx0 + 18 + (bx1 - bx0 - 36) * level, by1 - 18, color, radius=14)
    c.text(f"{round(level * 100)}%", 540, 1170, 56, color=color, alpha=a)
