"""'To literally do all my editing for me': clips snap into an edit timeline on their own, captions and B-roll
tracks fill in, then AUTO-EDITED lands."""
from .common import Canvas, ease_back, ease_out, prog

TRACKS = (("CAPTIONS", 230), ("B-ROLL", 150), ("VIDEO", 0))  # label, colour shift
TL_X0, TL_X1, TL_Y = 150, 960, 600


def draw(c: Canvas, t: float, dur: float) -> None:
    a = ease_out(prog(t, 0.0, 0.3))
    c.text("EDITING ITSELF", 540, 330 + 30 * (1 - a), 80, alpha=a)

    playhead = TL_X0 + (TL_X1 - TL_X0) * prog(t, 0.4, dur - 0.6)
    for r, (label, _) in enumerate(TRACKS):
        y = TL_Y + r * 150
        c.text(label, TL_X0, y - 62, 30, color="muted", alpha=a, kind="bold", anchor="lm")
        c.rect(TL_X0, y - 40, TL_X1, y + 40, "muted", radius=14, alpha=0.3 * a)  # theme-aware track
        n = (6, 3, 4)[r]
        for i in range(n):  # blocks fly in from the right and snap into place
            at = 0.3 + r * 0.35 + i * 0.12
            k = ease_back(prog(t, at, at + 0.3))
            if k <= 0:
                continue
            seg = (TL_X1 - TL_X0) / n
            x0 = TL_X0 + i * seg + 6 + (1 - k) * 300
            locked = c.style.get("palette_lock")  # brand presets: palette colors only
            color = ("accent", "muted" if locked else (34, 170, 95), "fg")[r]
            c.rect(x0, y - 32, x0 + seg - 12, y + 32, color, radius=10)
    c.line([(playhead, TL_Y - 80), (playhead, TL_Y + 340)], "bad", 6, alpha=a)

    stamp = ease_back(prog(t, 2.5, 2.8))  # on "absolutely insane"
    if stamp > 0:
        c.rect(540 - 300 * stamp, 1080 - 60 * stamp, 540 + 300 * stamp, 1080 + 60 * stamp, "accent", radius=60 * stamp)
        c.text("AUTO-EDITED", 540, 1082, int(64 * stamp) or 1, color="spot")
