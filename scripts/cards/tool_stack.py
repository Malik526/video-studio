"""'An internal tool using Claude, Python, and multiple internal softwares': the tool's parts stack up into one
'MY EDITING TOOL' block as each is named."""
from .common import Canvas, ease_back, ease_out, prog

# label, seconds in (lined up with the narration), colour key or rgb
PARTS = (("CLAUDE", 1.25, (217, 119, 87)), ("PYTHON", 2.0, (55, 118, 171)),
         ("FFMPEG", 2.9, "fg"), ("WHISPER", 3.35, (34, 170, 95)))
LOCKED = ("accent", "fg", "fg", "accent")  # brand presets (palette_lock): alternate the two light palette colors


def draw(c: Canvas, t: float, dur: float) -> None:
    a = ease_out(prog(t, 0.0, 0.3))
    c.text("MY EDITING TOOL", 540, 330 + 30 * (1 - a), 76, alpha=a)
    c.text("built in-house", 540, 410, 40, color="muted", alpha=a, kind="bold")

    for i, (label, at, color) in enumerate(PARTS):
        if c.style.get("palette_lock"):
            color = LOCKED[i]
        k = ease_back(prog(t, at - 0.1, at + 0.25))
        if k <= 0:
            continue
        x = 300 if i % 2 == 0 else 780
        y = 600 + (i // 2) * 210
        w, h = 400 * k, 160 * k
        c.rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, color, radius=30 * k)
        c.text(label, x, y + 2, int(56 * k) or 1, color="spot")

    done = ease_out(prog(t, 3.9, 4.3))  # everything joins into one tool
    c.rect(100, 1010, 980, 1150, None, outline="accent", width=8, radius=36, alpha=done)
    c.text("= 1 TOOL THAT EDITS FOR ME", 540, 1082, 46, color="accent", alpha=done)
