"""'Do the reps' card (v1): a grid of reps fills while the probability bar climbs."""
from .common import Canvas, ease_back, ease_in_out, ease_out, prog

COLS, ROWS, GAP, R = 6, 5, 120, 34
GRID_TOP = 540
P_PER_REP = 0.06  # each rep adds a small, compounding chance


def draw(c: Canvas, t: float, dur: float) -> None:
    a = ease_out(prog(t, 0.0, 0.4))
    c.text("DO THE REPS", 540, 330 + 40 * (1 - a), 92, alpha=a)

    total = COLS * ROWS
    reps = total * ease_in_out(prog(t, 0.35, dur - 0.9))
    done = int(reps)
    c.text(f"REP {done}", 540, 432, 40, color="muted", alpha=a, kind="bold")

    x0 = 540 - GAP * (COLS - 1) / 2
    for i in range(total):
        cx, cy = x0 + (i % COLS) * GAP, GRID_TOP + (i // COLS) * GAP
        if i < done:
            pop = ease_back(min(1.0, (reps - i) * 1.5))
            c.circle(cx, cy, R * pop, fill="accent")
        else:
            c.circle(cx, cy, R, outline="muted", width=4, alpha=0.45 * a)

    chance = 1 - (1 - P_PER_REP) ** reps
    bar_y, bx0, bx1 = 1150, 150, 930
    c.text("PROBABILITY", bx0, bar_y - 52, 42, color="muted", alpha=a, kind="bold", anchor="lm")
    c.text(f"{round(chance * 100)}%", bx1, bar_y - 52, 52, color="accent", alpha=a, anchor="rm")
    c.rect(bx0, bar_y, bx1, bar_y + 44, "muted", alpha=0.3 * a, radius=22)
    if chance > 0.01:
        c.rect(bx0, bar_y, bx0 + (bx1 - bx0) * chance, bar_y + 44, "accent", radius=22)
