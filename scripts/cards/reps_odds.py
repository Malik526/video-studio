"""'More reps, better odds': reps fill a grid while the probability bar and number climb."""
from .common import Canvas, ease_back, ease_in_out, prog

COLS, ROWS, GAP, R = 6, 4, 118, 36
GRID_TOP = 620
P_PER_REP = 0.08


def draw(c: Canvas, t: float, dur: float) -> None:
    c.headline(t, "MORE REPS", "BETTER ODDS")
    total = COLS * ROWS
    reps = total * ease_in_out(prog(t, 0.15, dur - 0.5))
    done = int(reps)

    x0 = 540 - GAP * (COLS - 1) / 2
    for i in range(total):
        cx, cy = x0 + (i % COLS) * GAP, GRID_TOP + (i // COLS) * GAP
        if i < done:
            c.circle(cx, cy, R * ease_back(min(1.0, (reps - i) * 1.4)), fill="accent")
        else:
            c.circle(cx, cy, R, outline="muted", width=4, alpha=0.45)

    chance = 1 - (1 - P_PER_REP) ** reps
    bar_y, bx0, bx1 = 1130, 140, 940
    c.text("PROBABILITY", bx0, bar_y - 50, 44, color="muted", kind="bold", anchor="lm")
    c.text(f"{round(chance * 100)}%", bx1, bar_y - 52, 64, color="good", kind="head", anchor="rm")
    c.rect(bx0, bar_y, bx1, bar_y + 46, "muted", alpha=0.3, radius=23)
    if chance > 0.02:
        c.rect(bx0, bar_y, bx0 + (bx1 - bx0) * chance, bar_y + 46, "good", radius=23)
