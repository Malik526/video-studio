"""'The outcome... it's not your job': a job sheet gets slammed with a NOT YOUR JOB stamp."""
from PIL import Image, ImageDraw

from .common import S, Canvas, ease_in, ease_out, font, prog

SLAM = 0.85  # seconds into the card, on "It's not your job"
SLAM_LEN = 0.12


def job_sheet(c: Canvas, t: float) -> None:
    rise = 80 * (1 - ease_out(prog(t, 0.0, 0.25)))
    x0, y0, x1, y1 = 300, 560 + rise, 780, 1180 + rise
    c.rect(x0, y0, x1, y1, "fg", radius=22)
    c.rect(450, y0 - 34, 630, y0 + 30, "muted", radius=14)
    c.text("JOB:", x0 + 50, y0 + 110, 56, color="spot", kind="head", anchor="lm")
    c.text("THE OUTCOME", x0 + 50, y0 + 180, 56, color="spot", kind="head", anchor="lm")
    for k in range(4):
        c.rect(x0 + 50, y0 + 270 + k * 70, x1 - 50 - (k % 2) * 90, y0 + 292 + k * 70, "muted", alpha=0.6, radius=11)


def stamp_layer(c: Canvas, scale: float) -> Image.Image:
    w, h = int(720 * scale * S), int(200 * scale * S)
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    red = tuple(c.style["bad"]) + (235,)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(26 * scale * S), outline=red, width=int(16 * scale * S))
    d.text((w / 2, h / 2), "NOT YOUR JOB", font=font(c.style["font_head"], int(90 * scale)), fill=red, anchor="mm")
    return layer


def draw(c: Canvas, t: float, dur: float) -> None:
    c.headline(t, "THE OUTCOME")
    job_sheet(c, t)
    p = prog(t, SLAM - SLAM_LEN, SLAM)
    if p > 0:
        scale = 2.4 - 1.4 * ease_in(p)
        c.paste_rotated(stamp_layer(c, scale), 545, 900, 9)
        c.shake(t, SLAM, amp=18)
