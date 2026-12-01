"""CTA end card: a comment bubble types out a keyword, then the waitlist line appears.

Wording comes from edit.json params (defaults are the original 'comment APP' version):
{"headline": "WANT ACCESS?", "word": "APP", "link": "JOIN THE WAITLIST", "sub": "link in bio",
 "type_at": 0.2, "link_at": 1.85}
"""
from .common import Canvas, ease_back, ease_out, prog


def draw(c: Canvas, t: float, dur: float) -> None:
    p = c.params
    word = p.get("word", "APP")
    type_at, link_at = p.get("type_at", 0.2), p.get("link_at", 1.85)

    a = ease_out(prog(t, 0.0, 0.3))
    c.text(p.get("headline", "WANT ACCESS?"), 540, 360 + 30 * (1 - a), 80, alpha=a)

    pop = ease_back(prog(t, 0.05, 0.4))
    if pop > 0:
        x0, y0, x1, y1 = 170, 560, 910, 760
        c.rect(x0, y0, x0 + (x1 - x0) * pop, y1, "fg", radius=40)
        c.polygon([(x0 + 70, y1 - 2), (x0 + 130, y1 - 2), (x0 + 60, y1 + 50)], "fg", alpha=pop)
        c.circle(x0 + 90, (y0 + y1) / 2, 50 * pop, fill="muted")
        typed = word[: int((len(word) + 1) * prog(t, type_at + 0.15, type_at + 0.75))]
        caret = "|" if int(t * 3) % 2 == 0 and len(typed) < len(word) else ""
        size = 84 if len(word) <= 5 else 70
        c.text(typed + caret, x0 + 180, (y0 + y1) / 2 + 4, size, color="spot", alpha=pop, anchor="lm")
        sent = ease_back(prog(t, type_at + 0.8, type_at + 1.1))
        c.circle(x1 - 70, (y0 + y1) / 2, 40 * sent, fill="accent")
        c.polygon([(x1 - 88, (y0 + y1) / 2 - 20), (x1 - 88, (y0 + y1) / 2 + 20), (x1 - 52, (y0 + y1) / 2)],
                  "spot", alpha=sent)

    link = ease_out(prog(t, link_at, link_at + 0.4))
    c.text(p.get("link", "JOIN THE WAITLIST"), 540, 930 + 20 * (1 - link), 64 if len(p.get("link", "")) < 20 else 52,
           color="accent", alpha=link)
    c.text(p.get("sub", "link in bio"), 540, 1010, 44, color="muted", alpha=link, kind="bold")
