"""'I prompted it to define what my personal brand style may look like': a chat window where the prompt types out,
the assistant 'thinks', then answers with a brand name and two palettes of swatches.

params: headline, prompt, answer, palettes ([[hex, ...], [hex, ...]] — shown as content, so they keep their real
colors), labels (["A", "B"]), type_at, answer_at
"""
from .common import Canvas, ease_back, ease_out, prog

DEFAULT_PALETTES = [["#191919", "#626262", "#D6CEC0", "#F5F2EC"], ["#392F28", "#B68A45", "#E8D7B8", "#FAF5EB"]]


def hex_rgb(h: str) -> tuple:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def draw(c: Canvas, t: float, dur: float) -> None:
    p = c.params
    type_at, answer_at = p.get("type_at", 0.45), p.get("answer_at", 2.9)
    a = ease_out(prog(t, 0.0, 0.3))
    c.text(p.get("headline", "ASKING CHATGPT"), 540, 330 + 30 * (1 - a), 72, alpha=a)

    win = ease_out(prog(t, 0.05, 0.4))  # chat window frame
    c.rect(110, 450 + 40 * (1 - win), 970, 1290, None, alpha=win, radius=44, outline="muted", width=3)

    # the prompt types into a bubble on the right
    bub = ease_back(prog(t, type_at, type_at + 0.3))
    if bub > 0:
        prompt = p.get("prompt", "Define my personal brand style.")
        n = int(len(prompt) * prog(t, type_at + 0.2, type_at + 1.6))
        shown = prompt[:n] + ("|" if n < len(prompt) and int(t * 4) % 2 == 0 else "")
        x1, y0 = 920, 510
        c.rect(x1 - 600 * bub, y0, x1, y0 + 170, "accent", radius=36)
        lines = _wrap(shown, 22)
        for i, ln in enumerate(lines[:2]):
            c.text(ln, x1 - 560, y0 + 58 + i * 58, 44, color="spot", alpha=bub, anchor="lm", kind="bold")

    # the answer: three dots, then the brand name and two palettes
    think = prog(t, answer_at - 0.7, answer_at)
    reply = ease_back(prog(t, answer_at - 0.75, answer_at - 0.45))
    if reply > 0:
        x0, y0 = 160, 730
        c.rect(x0, y0, x0 + 700 * reply, y0 + 500, "fg", radius=36)
        if think < 1:
            for i in range(3):
                bounce = abs(((t * 3 + i * 0.33) % 1) - 0.5) * 24
                c.circle(x0 + 80 + i * 50, y0 + 80 - bounce, 13, fill="muted", alpha=reply)
        else:
            ans = ease_out(prog(t, answer_at, answer_at + 0.35))
            c.text(p.get("answer", "Quiet Confidence."), x0 + 50, y0 + 80, 54, color="ink", alpha=ans, anchor="lm")
            labels = p.get("labels", ["A", "B"])
            for r, pal in enumerate(p.get("palettes", DEFAULT_PALETTES)):
                row_y = y0 + 210 + r * 150
                lab = ease_out(prog(t, answer_at + 0.3 + r * 0.35, answer_at + 0.6 + r * 0.35))
                c.text(labels[r], x0 + 70, row_y, 52, color="ink", alpha=lab)
                for i, hx in enumerate(pal):
                    k = ease_back(prog(t, answer_at + 0.35 + r * 0.35 + i * 0.08, answer_at + 0.65 + r * 0.35 + i * 0.08))
                    c.circle(x0 + 180 + i * 125, row_y, 50 * k, fill=hex_rgb(hx), outline="muted", width=2)


def _wrap(s: str, n: int) -> list:
    words, lines, cur = s.split(" "), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > n:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + [cur]
