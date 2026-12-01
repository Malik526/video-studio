"""'So I solved this by creating PickleBatch... a web-based app': jar icon pops in, name and tagline follow."""
from .common import Canvas, ease_back, ease_out, prog

JX, JY = 540, 610
PICKLE = (34, 120, 62)
GLINT = (150, 238, 180)


def jar(c: Canvas, k: float) -> None:
    w, h = 280 * k, 340 * k
    c.rect(JX - w / 2, JY - h / 2 + 40 * k, JX + w / 2, JY + h / 2, "good", radius=50 * k)
    c.rect(JX - w / 2 - 12 * k, JY - h / 2 - 20 * k, JX + w / 2 + 12 * k, JY - h / 2 + 50 * k, "accent", radius=16 * k)
    for i in range(4):  # whole pickles standing in the jar
        c.ellipse(JX - 90 * k + i * 60 * k, JY + 45 * k, 22 * k, 105 * k, fill=PICKLE)
    c.rect(JX - w / 2 + 26 * k, JY - h / 2 + 80 * k, JX - w / 2 + 44 * k, JY + h / 2 - 40 * k, GLINT,
           radius=9 * k)  # glass highlight (solid colour: fake alpha would blend toward the bg, not the jar)


def draw(c: Canvas, t: float, dur: float) -> None:
    pop = prog(t, 0.0, 0.4)
    if pop > 0:
        jar(c, ease_back(pop))
    name = ease_out(prog(t, 0.35, 0.75))
    c.text("PICKLEBATCH", 540, 900 + 30 * (1 - name), 96, alpha=name)

    tag = ease_out(prog(t, 1.4, 1.8))  # on "is a web-based app": a little browser window
    bw, by = 520, 1065
    c.rect(540 - bw / 2, by - 60, 540 + bw / 2, by + 60, None, outline="muted", width=4, radius=20, alpha=tag)
    c.line([(540 - bw / 2, by - 22), (540 + bw / 2, by - 22)], "muted", 4, alpha=tag, caps=False)
    for i in range(3):
        c.circle(540 - bw / 2 + 30 + i * 24, by - 41, 7, fill="muted", alpha=tag)
    c.text("web-based app", 540, by + 20, 46, color="accent", alpha=tag, kind="bold")
