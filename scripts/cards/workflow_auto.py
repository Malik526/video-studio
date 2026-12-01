"""'I figured out how to automate my entire content workflow': an AUTO switch flips on and RECORD → EDIT → POST
light up one after another."""
from .common import Canvas, ease_back, ease_in_out, ease_out, prog

STEPS = ("RECORD", "EDIT", "POST")
SWITCH_AT = 0.35  # on "automate"


def draw(c: Canvas, t: float, dur: float) -> None:
    a = ease_out(prog(t, 0.0, 0.3))
    c.text("CONTENT WORKFLOW", 540, 330 + 30 * (1 - a), 70, alpha=a)

    on = ease_in_out(prog(t, SWITCH_AT, SWITCH_AT + 0.25))
    sx, sy = 540, 470
    c.rect(sx - 90, sy - 44, sx + 90, sy + 44, "accent" if on > 0.5 else "muted", radius=44, alpha=a)
    c.circle(sx - 46 + 92 * on, sy, 34, fill="spot", alpha=a)
    c.text("AUTO", sx + 160, sy + 2, 44, color="accent" if on > 0.5 else "muted", alpha=a, anchor="lm")

    for i, step in enumerate(STEPS):
        y = 640 + i * 190
        lit = prog(t, SWITCH_AT + 0.35 + i * 0.35, SWITCH_AT + 0.55 + i * 0.35)
        show = ease_out(prog(t, 0.1 + i * 0.1, 0.4 + i * 0.1))
        c.rect(260, y - 62, 820, y + 62, "accent" if lit > 0.5 else "fg", radius=32, alpha=show)
        c.text(step, 540, y + 2, 56, color="spot", alpha=show)
        k = ease_back(lit)
        if k > 0.01:  # check mark as each step completes on its own
            c.line([(760 - 18 * k, y), (772, y + 16 * k), (772 + 30 * k, y - 22 * k)], "spot", 10)
        if i < len(STEPS) - 1:
            c.line([(540, y + 66), (540, y + 124)], "muted", 6, alpha=show)
