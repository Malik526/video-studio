"""'Outside of your control': you in a small circle, outcomes on a spinning red ring out of reach."""
from .common import Canvas, ease_back, ease_out, prog

CX, CY, R_YOU, R_OUT = 540, 820, 140, 330


def person(c: Canvas, x: float, y: float, color="fg") -> None:
    c.circle(x, y - 40, 38, fill=color)
    c.ellipse(x, y + 52, 70, 46, fill=color)
    c.rect(x - 80, y + 52, x + 80, y + 110, "spot")  # flatten the shoulders' lower half


def draw(c: Canvas, t: float, dur: float) -> None:
    c.headline(t, "OUTSIDE", "YOUR CONTROL")
    grow = ease_back(prog(t, 0.0, 0.3))
    r = R_OUT * (0.55 + 0.45 * grow)
    spin = t * 70
    for k in range(15):  # dashed ring
        a = spin + k * 24
        c.arc(CX, CY, r, a, a + 14, "bad", 14, alpha=ease_out(prog(t, 0, 0.15)))
    c.circle(CX, CY, R_YOU, outline="muted", width=5, alpha=0.7)
    person(c, CX, CY)
    c.text("YOU", CX, CY + R_YOU - 34, 34, color="muted", kind="bold")
    c.text("OUTCOMES", CX, CY + R_OUT + 72, 66, color="bad", kind="head", alpha=ease_out(prog(t, 0.2, 0.45)))
