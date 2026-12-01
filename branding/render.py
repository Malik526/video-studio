"""Render Quiet Confidence components to stills or video clips.

  python3 branding/render.py stills                      # every component x format x theme -> previews/stills/
  python3 branding/render.py clip ChapterCard --format vertical --theme light --dur 3 \
      --params '{"number": 1, "title": "Begin"}' --out /tmp/chapter.mov

Overlay components (captions, lower thirds) are rendered with transparency (PNG-in-MOV); cards are opaque H.264.
For stills, overlays are composited over a sample footage frame from previews/assets/footage_<format>.png if present.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402

import components  # noqa: E402
from brand import TOKENS, fmt  # noqa: E402

PREVIEWS = ROOT / "previews"
ASSETS = PREVIEWS / "assets"
SDR_TAGS = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]


def sample_params(name: str) -> dict:
    p = dict(components.module(name).SAMPLE)
    for key, asset in (("image", f"{name}_image.png"),):  # real sample images when the preview assets exist
        if key in p and (ASSETS / asset).exists():
            p[key] = str(ASSETS / asset)
    return p


def still(name: str, format_name: str, theme: str, params: dict | None = None, t: float | None = None) -> Image.Image:
    mod = components.module(name)
    dur = mod.DEFAULT_DURATION
    t = min(dur - 0.4, 1.6) if t is None else t
    fr = components.render_frame(name, format_name, theme, t, dur, params or sample_params(name))
    img = fr.to_image()
    if mod.OVERLAY:
        bg_path = ASSETS / f"footage_{format_name}.png"
        f = fmt(format_name)
        bg = Image.open(bg_path).convert("RGBA").resize((f.w, f.h)) if bg_path.exists() else \
            Image.new("RGBA", (f.w, f.h), (90, 90, 90, 255))
        bg.alpha_composite(img)
        img = bg
    return img.convert("RGB")


def write_clip(name: str, format_name: str, theme: str, dur: float, params: dict, out: Path,
               overlay: bool | None = None) -> Path:
    """Render a component to a video file: transparent PNG-in-MOV for overlays, H.264 for full-frame cards."""
    mod = components.module(name)
    over = mod.OVERLAY if overlay is None else overlay
    f, fps = fmt(format_name), TOKENS["canvas"]["defaultFps"]
    n = round(dur * fps)
    if over:
        codec = ["-c:v", "png", "-pix_fmt", "rgba"]
    else:
        codec = ["-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "veryfast",
                 "-crf", "14", "-pix_fmt", "yuv420p", *SDR_TAGS]
    ff = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt",
                           "rgba", "-s", f"{f.w}x{f.h}", "-r", str(fps), "-i", "-", *codec, str(out)],
                          stdin=subprocess.PIPE)
    for i in range(n):
        fr = components.render_frame(name, format_name, theme, i / fps, dur, params, overlay=over)
        ff.stdin.write(fr.rgba_bytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError(f"ffmpeg failed rendering {name}")
    return out


def contact_sheet(paths: list[Path], cols: int, width: int, out: Path) -> None:
    ims = [Image.open(p) for p in paths]
    h = round(width * ims[0].height / ims[0].width)
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * width + (cols + 1) * 12, rows * h + (rows + 1) * 12), (60, 60, 60))
    for i, im in enumerate(ims):
        sheet.paste(im.resize((width, h), Image.LANCZOS), (12 + (i % cols) * (width + 12), 12 + (i // cols) * (h + 12)))
    sheet.save(out, quality=90)


def cmd_stills() -> None:
    out = PREVIEWS / "stills"
    out.mkdir(parents=True, exist_ok=True)
    for format_name in TOKENS["canvas"]["formats"]:
        made = []
        for name in components.NAMES:
            themes = ["dark"] if components.module(name).OVERLAY else ["light", "dark"]
            for theme in themes:
                path = out / f"{format_name}_{name}_{theme}.png"
                still(name, format_name, theme).save(path)
                made.append(path)
        cols = 6 if format_name == "vertical" else 4
        contact_sheet(made, cols, 360 if format_name == "vertical" else 480, PREVIEWS / f"sheet_{format_name}.jpg")
        print(f"{format_name}: {len(made)} stills")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("stills")
    c = sub.add_parser("clip")
    c.add_argument("name")
    c.add_argument("--format", default="vertical")
    c.add_argument("--theme", default="dark")
    c.add_argument("--dur", type=float)
    c.add_argument("--params", default=None)
    c.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if args.cmd == "stills":
        cmd_stills()
    else:
        params = json.loads(args.params) if args.params else sample_params(args.name)
        dur = args.dur or components.module(args.name).DEFAULT_DURATION
        print(write_clip(args.name, args.format, args.theme, dur, params, args.out))


if __name__ == "__main__":
    main()
