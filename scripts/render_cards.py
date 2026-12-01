"""Render each B-roll card in edit.json to work/<video>/cards/NN_<card>.mov.

Usage: python3 scripts/render_cards.py work/<video>/ [--only <card>] [--stills]
--stills writes one PNG per card at 5/25/60/95% instead of video, for a quick look.
With preset broll.layout "pip", each card is composited with the speaker from base.mov (see pip_layout.py), so
render_segments.py must run first.
"""
import argparse
import importlib
import subprocess
import time
from multiprocessing import Pool
from pathlib import Path

from PIL import Image

from cards.common import Canvas, camera
from common import load_edit
from pip_layout import composite

SDR_TAGS = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]


def base_frames(base: Path, start: float, n: int, w: int, h: int):
    """Yield n rgb24 frames of base.mov from `start` (the speaker under this card)."""
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{start:.4f}", "-i", str(base), "-frames:v", str(n),
                           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-"], stdout=subprocess.PIPE)
    size, last = w * h * 3, None
    for _ in range(n):
        buf = ff.stdout.read(size)
        last = buf if len(buf) == size else last  # past the end of base: hold the last frame
        yield last
    ff.stdout.close()
    ff.wait()


def render_component(idx: int, item: dict, canvas: dict, out_dir: Path, stills: bool) -> str:
    """A Quiet Confidence component (branding/components) as a card or transparent overlay."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "branding"))
    import render as brand_render
    from brand import format_for
    name, fmt_name = item["component"], format_for(canvas["width"], canvas["height"]).name
    dur, theme, params = item["end"] - item["start"], item.get("theme", "dark"), item.get("params", {})
    label = f"{idx:02d}_{name}"
    if stills:
        for pct in (5, 25, 60, 95):
            brand_render.still(name, fmt_name, theme, params, t=dur * pct / 100).save(out_dir / f"{label}_{pct}.png")
    else:
        brand_render.write_clip(name, fmt_name, theme, dur, params, out_dir / f"{label}.mov", item.get("overlay"))
    return label


def render(job: tuple) -> str:
    idx, item, style, canvas, out_dir, stills = job
    if "component" in item:
        return render_component(idx, item, canvas, out_dir, stills)
    if item.get("theme") in style.get("themes", {}):  # brand presets: per-card light/dark palette
        style = {**style, **style["themes"][item["theme"]]}
    if item["card"] == "split_compare":  # two videos side by side under the speaker (split_compare.py)
        from split_compare import render_split
        return render_split(idx, item, style, canvas, out_dir, stills)
    mod = importlib.import_module(f"cards.{item['card']}")
    dur, fps, w, h = item["end"] - item["start"], canvas["fps"], canvas["width"], canvas["height"]
    name = f"{idx:02d}_{item['card']}"
    pip_cfg = style.get("pip") if style.get("layout") == "pip" else None
    base = out_dir.parent / "base.mov"

    def card_frame(t: float) -> bytes:
        c = Canvas(style, w, h, item.get("params"))
        mod.draw(c, t, dur)
        return c.frame(camera(t, dur, style["motion"]))

    if stills:
        for pct in (5, 25, 60, 95):
            t = dur * pct / 100
            frame = card_frame(t)
            if pip_cfg:
                face = next(base_frames(base, item["start"] + t, 1, w, h))
                frame = composite(frame, face, t, dur, pip_cfg, tuple(style["bg"]), w, h, item.get("grow_back", True))
            Image.frombytes("RGB", (w, h), frame).save(out_dir / f"{name}_{pct}.png")
        return name
    ff = subprocess.Popen(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", *SDR_TAGS,
         str(out_dir / f"{name}.mov")],
        stdin=subprocess.PIPE)
    n = round(dur * fps)
    faces = base_frames(base, item["start"], n, w, h) if pip_cfg else iter([None] * n)
    for i, face in zip(range(n), faces):
        frame = card_frame(i / fps)
        if pip_cfg:
            frame = composite(frame, face, i / fps, dur, pip_cfg, tuple(style["bg"]), w, h, item.get("grow_back", True))
        ff.stdin.write(frame)
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError(f"ffmpeg failed on {name}")
    return name


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video_dir", type=Path)
    ap.add_argument("--only")
    ap.add_argument("--stills", action="store_true")
    args = ap.parse_args()
    edit, preset = load_edit(args.video_dir)
    out_dir = args.video_dir / ("check" if args.stills else "cards")
    out_dir.mkdir(exist_ok=True)
    jobs = [(i, item, preset["broll"], preset["canvas"], out_dir, args.stills)
            for i, item in enumerate(edit["broll"])
            if not args.only or args.only in (item.get("card"), item.get("component"))]
    if not jobs:
        print("no B-roll cards in edit.json: nothing to render")
        return
    t0 = time.time()
    with Pool(len(jobs)) as pool:
        for name in pool.imap_unordered(render, jobs):
            print("rendered", name)
    print(f"{len(jobs)} cards in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
