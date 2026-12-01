"""SpokenCaption: one phrase of spoken captions (the burned-in production captions are rendered by
scripts/captions.py with the same tokens; this component draws the identical look for previews and stills).

Params: text (required), highlight (list of words shown in Sand), position ("bottom" | "middle" | "top"),
scrim (bool: Onyx panel behind the phrase).
"""
from brand import SS, TOKENS, Frame, ease_out_cubic, font, prog

NAME, OVERLAY, DEFAULT_DURATION = "SpokenCaption", True, 2.0
SAMPLE = {"text": "Find joy in the opportunity to do the work.", "highlight": ["joy"], "position": "bottom"}


def render(fr: Frame, t: float, dur: float, p: dict) -> None:
    cap = TOKENS["captions"]["phrase"]
    x0, y0, x1, y1 = fr.fmt.safe
    a = ease_out_cubic(prog(t, 0, cap["animationDurationMs"] / 1000))
    rise = (1 - a) * fr.px(10)
    max_w = x1 - x0
    # measure with the real caption font, then draw word by word so highlighted words can change color
    probe = fr.text(p["text"], -10_000, -10_000, cap["fontSize"], "linen", weight=cap["weight"],
                    max_width=max_w, max_lines=cap["maxLines"], line_height=cap["lineHeight"],
                    tracking_em=cap["letterSpacingEm"], alpha=0, essential=False)
    fr.boxes.pop()
    size = probe.size
    f = font("functional", cap["weight"], round(size * SS))
    spacing = cap["letterSpacingEm"] * size * SS
    lines = fr._wrap(p["text"], f, spacing, max_w * SS)
    lh = size * cap["lineHeight"]
    asc, desc = f.getmetrics()
    block_h = lh * (len(lines) - 1) + (asc + desc) / SS
    pos = p.get("position", "bottom")
    top = {"bottom": y1 - block_h, "middle": (y0 + y1) / 2 - block_h / 2, "top": y0}[pos] + rise
    cx = (x0 + x1) / 2
    hl = {w.lower().strip(".,!?") for w in p.get("highlight", [])}
    if p.get("scrim"):
        widest = max(fr._width(ln, f, spacing) for ln in lines) / SS
        pad = fr.px(22)
        fr.scrim((cx - widest / 2 - pad, top - pad * 0.7, cx + widest / 2 + pad, top + block_h + pad * 0.7),
                 alpha=0.55 * a, radius=fr.px(14))
    for i, ln in enumerate(lines):
        words = ln.split(" ")
        lw = fr._width(ln, f, spacing) / SS
        x = cx - lw / 2
        for w in words:  # each word is recorded as its own text box for the safe-zone check
            color = "sand" if w.lower().strip(".,!?") in hl else "linen"
            fr.text(w, x, top + i * lh, size / fr.fmt.scale, color, weight=cap["weight"], align="left",
                    max_width=10_000, max_lines=1, tracking_em=cap["letterSpacingEm"], alpha=a, shadow=True,
                    min_scale=1.0)
            x += (fr._width(w + " ", f, spacing) + spacing) / SS
