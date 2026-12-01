"""'I took some of these colorways and gave it to the video editor I built with Claude Code': two palette rows pop
in, then fly down into an editor window, whose tracks fill with each palette and split into version A and B.

params: palettes ([[hex, ...], [hex, ...]], real colors), labels (["A", "B"]), editor ("MY VIDEO EDITOR"),
sub ("built with Claude Code"), fly_at (seconds into the card when the swatches fly into the editor)
"""
from .chat_prompt import DEFAULT_PALETTES, hex_rgb
from .common import Canvas, ease_back, ease_in_out, ease_out, prog

ROW_Y = (520, 660)
TRACK_Y = (1050, 1160)
SW_X0, SW_STEP = 330, 150


def draw(c: Canvas, t: float, dur: float) -> None:
    p = c.params
    fly = p.get("fly_at", 2.5)
    pals = p.get("palettes", DEFAULT_PALETTES)
    labels = p.get("labels", ["A", "B"])
    a = ease_out(prog(t, 0.0, 0.3))
    c.text(p.get("headline", "MY COLORWAYS"), 540, 330 + 30 * (1 - a), 76, alpha=a)

    # editor window appears just before the swatches fly in
    ed = ease_out(prog(t, fly - 0.5, fly - 0.1))
    if ed > 0:
        c.rect(120, 880 + 60 * (1 - ed), 960, 1260 + 60 * (1 - ed), None, alpha=ed, radius=36, outline="muted",
               width=3)
        c.text(p.get("editor", "MY VIDEO EDITOR"), 170, 940 + 60 * (1 - ed), 40, alpha=ed, anchor="lm")
        c.text(p.get("sub", "built with Claude Code"), 910, 940 + 60 * (1 - ed), 28, color="muted", alpha=ed,
               anchor="rm", kind="bold")
        for r in range(2):  # empty tracks with a version label
            ty = TRACK_Y[r] + 60 * (1 - ed)
            c.rect(250, ty - 38, 920, ty + 38, "muted", alpha=0.25 * ed, radius=14)
            c.text(labels[r], 190, ty, 52, alpha=ed)

    for r, pal in enumerate(pals):
        lab = ease_out(prog(t, 0.15 + r * 0.3, 0.45 + r * 0.3))
        c.text(labels[r], 200, ROW_Y[r], 60, alpha=lab * (1 - ease_in_out(prog(t, fly, fly + 0.4))))
        for i, hx in enumerate(pal):
            pop = ease_back(prog(t, 0.2 + r * 0.3 + i * 0.08, 0.5 + r * 0.3 + i * 0.08))
            move = ease_in_out(prog(t, fly + i * 0.06 + r * 0.12, fly + 0.6 + i * 0.06 + r * 0.12))
            # each swatch travels from its row into its slot on the track and becomes a clip block
            sx, sy = SW_X0 + i * SW_STEP, ROW_Y[r]
            tx, ty = 250 + 8 + i * 166 + 75, TRACK_Y[r]
            x, y = sx + (tx - sx) * move, sy + (ty - sy) * move
            if move < 1:
                c.circle(x, y, 54 * pop * (1 - 0.35 * move), fill=hex_rgb(hx), outline="muted", width=2)
            else:
                c.rect(tx - 75, ty - 30, tx + 75, ty + 30, hex_rgb(hx), radius=10)

    done = ease_back(prog(t, fly + 1.3, fly + 1.6))  # two versions rendered
    if done > 0:
        c.rect(540 - 210 * done, 1316 - 36 * done, 540 + 210 * done, 1316 + 36 * done, "accent", radius=36 * done)
        c.text(p.get("result", "2 VERSIONS"), 540, 1318, int(42 * done) or 1, color="spot")
