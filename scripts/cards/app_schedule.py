"""'My app called PickleBatch to automatically schedule and post': a phone mockup running a schedule screen
that fills its week with posts."""
from .common import Canvas, ease_back, ease_out, prog

PX0, PY0, PX1, PY1 = 320, 440, 760, 1250  # phone body (kept clear of the boxed captions in the pip layout)
DAYS = ("M", "T", "W", "T", "F", "S", "S")
PLATFORM_COLORS = ((225, 48, 108), (20, 20, 24), (230, 33, 23))  # pink, black, red dots for the three platforms
BODY, SCREEN, INK, SLOT = (22, 22, 28), (250, 250, 248), (22, 22, 28), (236, 236, 232)


def device_colors(c: Canvas) -> tuple:
    """Fixed phone colors, or palette ones in brand presets (palette_lock): ink body, light screen."""
    if c.style.get("palette_lock"):
        s = c.style
        screen = s["spot"] if sum(s["spot"]) > 600 else s["fg"]
        slot = s["bg"] if sum(s["bg"]) > 600 else s["accent"]  # light card: its background; dark card: sand
        return tuple(s["ink"]), tuple(screen), tuple(s["ink"]), tuple(slot)
    return BODY, SCREEN, INK, SLOT


def phone(c: Canvas, k: float) -> tuple:
    """Draw the phone frame scaled by k from its centre; return the screen rect."""
    BODY, SCREEN, _, _ = device_colors(c)
    cx, cy = (PX0 + PX1) / 2, (PY0 + PY1) / 2
    w, h = (PX1 - PX0) * k, (PY1 - PY0) * k
    # fixed device colours (not theme colours) so the phone reads the same on light and dark cards
    c.rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, BODY, radius=70 * k, outline="muted", width=4)
    sx0, sy0, sx1, sy1 = cx - w / 2 + 18 * k, cy - h / 2 + 18 * k, cx + w / 2 - 18 * k, cy + h / 2 - 18 * k
    c.rect(sx0, sy0, sx1, sy1, SCREEN, radius=54 * k)
    c.rect(cx - 70 * k, sy0 + 14 * k, cx + 70 * k, sy0 + 50 * k, BODY, radius=18 * k)  # dynamic island
    return sx0, sy0, sx1, sy1


def draw(c: Canvas, t: float, dur: float) -> None:
    head = ease_out(prog(t, 0.0, 0.3))
    c.text("PICKLEBATCH", 540, 330 + 30 * (1 - head), 80, alpha=head)

    k = ease_back(prog(t, 0.05, 0.45))
    if k <= 0:
        return
    sx0, sy0, sx1, sy1 = phone(c, k)
    if k < 0.98:
        return
    _, _, INK, SLOT = device_colors(c)
    locked = c.style.get("palette_lock")
    label = INK if locked else "muted"  # brand: small labels in ink, so they stay readable on the light screen
    dots = tuple(tuple(c.style[k]) for k in ("ink", "muted", "bad")) if locked else PLATFORM_COLORS
    c.text("Schedule", sx0 + 40, sy0 + 120, 46, color=INK, anchor="lm")
    c.text("This week", sx0 + 40, sy0 + 170, 30, color=label, kind="bold", anchor="lm")

    col_w = (sx1 - sx0 - 60) / 7
    for d, name in enumerate(DAYS):  # posts drop into the week one by one, on "automatically schedule"
        x = sx0 + 30 + col_w * (d + 0.5)
        c.text(name, x, sy0 + 240, 28, color=label, kind="bold")
        for r in range(3):
            slot_t = 1.0 + (d * 3 + r) * 0.07
            p = ease_back(prog(t, slot_t, slot_t + 0.2))
            y = sy0 + 310 + r * 90
            c.rect(x - col_w * 0.38, y - 34, x + col_w * 0.38, y + 34, SLOT, radius=14)
            if p > 0:
                c.circle(x, y, 18 * p, fill=dots[(d + r) % 3])

    btn = ease_out(prog(t, 0.6, 0.9))
    by = sy1 - 110
    c.rect(sx0 + 40, by - 44, sx1 - 40, by + 44, "accent", radius=44, alpha=btn)
    c.text("Upload once", (sx0 + sx1) / 2, by + 2, 38, color="spot", alpha=btn, kind="bold")
