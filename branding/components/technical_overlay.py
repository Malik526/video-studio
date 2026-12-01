"""TechnicalOverlay: build-log card for projects, code and AI workflows. Always dark (Onyx or Graphite), Linen text,
IBM Plex Mono for technical detail.

Params: project (required), status (required), code (list of lines) or screenshot (image path), meta (list of
"KEY: value" strings), background ("onyx" | "graphite"), date.
"""
from brand import Frame, fade_out, reveal

NAME, OVERLAY, DEFAULT_DURATION = "TechnicalOverlay", False, 4.5
SAMPLE = {"project": "video-studio", "status": "Shipping", "date": "2026-11-30",
          "code": ["$ python3 transcribe.py work/vid3", "transcribed 5 clips in 3.1s",
                   "$ python3 render_segments.py work/vid3", "base.mov: 36.77s, rendered in 202s"],
          "meta": ["STACK: Python · FFmpeg · Whisper", "GPU: CUDA"]}


def render(fr: Frame, t: float, dur: float, p: dict) -> None:
    x0, y0, x1, y1 = fr.fmt.safe
    W, H = fr.fmt.w, fr.fmt.h
    bg = p.get("background", "onyx")
    fr.rect((0, 0, W, H), bg)
    panel = "graphite" if bg == "onyx" else "onyx"
    sec = "sand" if bg == "onyx" else "linen"  # Sand only reads on Onyx
    out = fade_out(t, dur)
    r_h, r_p, r_s = reveal(t, 0.0), reveal(t, 0.1), reveal(t, 0.22)
    rise = fr.px(18)
    w = x1 - x0
    head = " · ".join(s for s in ("Build log", p.get("date")) if s)
    tb = fr.text(head, x0, y0 + fr.px(10), 28, sec, role="technical", weight=500, upper=True, tracking_em=0.1,
                 align="left", max_lines=1, alpha=r_h * out, on=bg)
    tb = fr.text(p["project"], x0, tb.box[3] + fr.px(26), 76, "linen", weight=700, align="left", max_width=w,
                 max_lines=2, line_height=1.05, tracking_em=-0.02, alpha=r_p * out, dy=(1 - r_p) * rise, on=bg)
    # status chip: outline and mono label in the secondary color
    chip_y = tb.box[3] + fr.px(28)
    label = fr.text(p["status"], x0 + fr.px(48), chip_y + fr.px(14), 26, sec, role="technical",
                    weight=500, upper=True, tracking_em=0.08, align="left", max_lines=1, alpha=r_s * out, on=bg)
    fr.circle(x0 + fr.px(30), (label.box[1] + label.box[3]) / 2, fr.px(6), sec, alpha=r_s * out)
    fr.rect((x0, chip_y, label.box[2] + fr.px(22), label.box[3] + fr.px(14)), None, radius=fr.px(40),
            outline=sec, width=fr.px(2), alpha=r_s * out)
    top = label.box[3] + fr.px(56)
    y1 = fr.content_bottom  # keep the caption band clear
    bottom = y1 - fr.px(40 * (len(p.get("meta", [])) + 1)) if p.get("meta") else y1
    if p.get("screenshot"):
        fr.image(p["screenshot"], (x0, top, x1, bottom), radius=fr.px(14), alpha=r_s * out, fit="contain")
    elif p.get("code"):
        lines = p["code"]
        pad = fr.px(30)
        size = 30 if fr.fmt.portrait else 28
        size = min(size, (bottom - top - fr.px(8) - 2 * pad) / len(lines) / 1.6 / fr.fmt.scale)  # fit the panel
        line_h = fr.px(size) * 1.6
        box_h = pad * 2 + line_h * len(lines)
        fr.rect((x0, top, x1, top + box_h), panel, radius=fr.px(16), alpha=r_s * out)
        for i, ln in enumerate(lines):  # lines type in one after another
            r = reveal(t, 0.35 + i * 0.25)
            color = "linen"  # Linen is the only approved text color on the code panel
            fr.text(ln, x0 + pad, top + pad + i * line_h, size, color, role="technical",
                    weight=400, align="left", max_width=w - 2 * pad, max_lines=1, alpha=r * out, on=panel,
                    min_scale=0.6)
    for i, m in enumerate(p.get("meta", [])):
        fr.text(m, x0, y1 - fr.px(40) * (len(p["meta"]) - 1 - i), 26, sec, role="technical", weight=400,
                align="left", valign="bottom", max_width=w, max_lines=1, alpha=r_s * out, on=bg)
