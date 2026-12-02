"""Music-driven photo/video montage, timed on the song's own clock.

Usage: python3 scripts/montage.py work/<montage>/ [--stills]
Reads work/<montage>/montage.json:
{
 "song": "library/music/<mood>/<track>.mp3",
 "start": 133.30, "end": 165.70,                # song seconds the montage spans
 "fade_in": 0.5, "fade_out": 1.2,
 "items": [
  {"photo": "photos/Baby-pic-1.png", "from": 133.30, "to": 137.10,    # song seconds
   "crop": [x0, y0, x1, y1],                  # optional source crop (pixels)
   "anchor": [0.5, 0.4],                       # where the 9:16 cover-crop sits in the source
   "push": [1.0, 1.04],                        # subtle slow push across the hold (brand motion)
   "title": {"text": "...", "y": 0.18, "at": 134.84}},           # editorial title; y = centre height 0..1
  {"video": "raw/Grad-vid-1.MOV", "from": 149.10, "to": 152.26, "src_in": 3.25, "speed": 1.0, "hdr": true}
 ]
}
Cuts land on whole frames of the song clock. Titles use the brand's Playfair Display (editorial role) in Linen with
the soft Onyx shadow, and reveal with the brand's text timing. The montage audio is the song section, loudness
matched to -14 LUFS.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image

from common import ROOT, run

sys.path.insert(0, str(ROOT / "branding"))
from brand import Frame, fmt, reveal  # noqa: E402

W, H, FPS = 1080, 1920, 30
SDR = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
HDR_TO_SDR = ("zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=mobius:param=0.3:desat=0,"
              "zscale=t=bt709:m=bt709:r=tv,format=yuv420p")


def frame_of(t: float, start: float) -> int:
    return round((t - start) * FPS)


def cover_box(sw: int, sh: int, anchor: tuple[float, float]) -> tuple[int, int, int, int]:
    """Largest 9:16 box inside a sw x sh image, placed at anchor."""
    if sw / sh > W / H:
        cw, ch = round(sh * W / H), sh
    else:
        cw, ch = sw, round(sw * H / W)
    x = round((sw - cw) * anchor[0])
    y = round((sh - ch) * anchor[1])
    return x, y, x + cw, y + ch


def photo_frames(item: dict, vdir: Path, n: int):
    """Yield n RGB frames: the cover-cropped photo with a slow push toward the anchor."""
    src = Image.open(vdir / item["photo"]).convert("RGB")
    if item.get("crop"):
        src = src.crop(tuple(item["crop"]))
    ax, ay = item.get("anchor", [0.5, 0.5])
    x0, y0, x1, y1 = cover_box(src.width, src.height, (ax, ay))
    z0, z1 = item.get("push", [1.0, 1.04])
    base = src.crop((x0, y0, x1, y1))
    big = base.resize((W * 2, H * 2), Image.LANCZOS)  # work at 2x so the push moves smoothly
    for i in range(n):
        z = z0 + (z1 - z0) * (i / max(n - 1, 1))
        cw, ch = W * 2 / z, H * 2 / z
        cx, cy = (W * 2 - cw) * ax, (H * 2 - ch) * ay
        yield big.crop((cx, cy, cx + cw, cy + ch)).resize((W, H), Image.LANCZOS)


def title_layer(text: str, y: float, t: float) -> Image.Image | None:
    """Transparent title overlay at local time t since its reveal (None before it)."""
    if t < 0:
        return None
    fr = Frame(fmt("vertical"), "dark", transparent=True)
    x0, _, x1, _ = fr.fmt.safe
    a, dy = reveal(t), (1 - reveal(t)) * 16
    kw = dict(role="display", weight=600, valign="middle", max_width=(x1 - x0) * 0.9, max_lines=3, line_height=1.12)
    box = fr.text(text, (x0 + x1) / 2, H * y, 64, "linen", alpha=0, essential=False, **kw).box  # measure
    pad_x, pad_y = 34, 22
    # soft Onyx scrim (allowed by the guide for text over photographs) keeps every title readable on bright photos
    fr.scrim((box[0] - pad_x, box[1] - pad_y + dy, box[2] + pad_x, box[3] + pad_y + dy), alpha=0.42 * a, radius=18)
    fr.text(text, (x0 + x1) / 2, H * y, 64, "linen", alpha=a, dy=dy, shadow=True, **kw)
    return fr.to_image()


def render_item(item: dict, idx: int, vdir: Path, start: float, out_dir: Path, stills: bool) -> Path:
    f0, f1 = frame_of(item["from"], start), frame_of(item["to"], start)
    n = f1 - f0
    out = out_dir / f"item{idx:02d}.mov"
    if "video" in item:  # the one live clip: trimmed (and optionally re-timed), tone-mapped, cover-cropped
        speed = item.get("speed", 1.0)
        src_len = n / FPS * speed
        vf = (f"{HDR_TO_SDR + ',' if item.get('hdr') else ''}setpts=PTS/{speed},"
              f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},fps={FPS}")
        run(["ffmpeg", "-hide_banner", "-y", "-ss", f"{item['src_in']:.3f}", "-t", f"{src_len + 0.2:.3f}",
             "-i", str(vdir / item["video"]), "-an", "-vf", vf, "-frames:v", str(n), "-c:v", "libx264",
             "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", *SDR, str(out)])
        return out
    # one title, or several in sequence ("titles": [{"text", "y", "at", "until"}]) — e.g. a build-up line that
    # replaces the photo's title on a musical hit; the outgoing title cuts, the incoming one reveals
    titles = item.get("titles") or ([item["title"]] if item.get("title") else [])
    ff = None if stills else subprocess.Popen(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264",
         "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", *SDR, str(out)], stdin=subprocess.PIPE)
    for i, img in enumerate(photo_frames(item, vdir, n)):
        song_t = start + (f0 + i) / FPS
        for title in titles:
            if song_t >= title.get("until", float("inf")):
                continue
            layer = title_layer(title["text"], title["y"], song_t - title.get("at", item["from"] + 0.1))
            if layer:
                img = img.convert("RGBA")
                img.alpha_composite(layer)
                img = img.convert("RGB")
        if stills:
            if i == min(n - 1, round(n * item.get("still_at", 0.7))):
                img.save(out_dir / f"item{idx:02d}.png")
                return out_dir / f"item{idx:02d}.png"
            continue
        ff.stdin.write(img.tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError(f"ffmpeg failed on item {idx}")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video_dir", type=Path)
    ap.add_argument("--stills", action="store_true", help="one PNG per item (70% through it) instead of video")
    args = ap.parse_args()
    vdir = args.video_dir
    m = json.loads((vdir / "montage.json").read_text())
    start, end = m["start"], m["end"]
    items = m["items"]
    for a, b in zip(items, items[1:]):  # holds must tile the song exactly, cut to cut
        assert abs(a["to"] - b["from"]) < 1e-6, f"gap or overlap between {a} and {b}"
    assert abs(items[0]["from"] - start) < 1e-6 and abs(items[-1]["to"] - end) < 1e-6
    out_dir = vdir / ("check" if args.stills else "items")
    out_dir.mkdir(exist_ok=True)
    parts = [render_item(it, i, vdir, start, out_dir, args.stills) for i, it in enumerate(items)]
    if args.stills:
        print("stills:", ", ".join(p.name for p in parts))
        return
    n_total = frame_of(end, start)
    dur = n_total / FPS
    song = ROOT / m["song"]
    inputs = [a for p in parts for a in ("-i", str(p))]
    concat = "".join(f"[{i}:v]" for i in range(len(parts))) + f"concat=n={len(parts)}:v=1:a=0[cat]"
    vfade = f"[cat]fade=t=in:d={m.get('fade_in', 0)},fade=t=out:st={dur - m.get('fade_out', 0):.3f}:d={m.get('fade_out', 0)}[v]"
    afade = (f"[{len(parts)}:a]afade=t=in:d={m.get('fade_in', 0)},"
             f"afade=t=out:st={dur - m.get('fade_out', 0):.3f}:d={m.get('fade_out', 0)}")
    # two-pass loudness: measure the song section, then normalise linearly to -14 LUFS
    meas = run(["ffmpeg", "-hide_banner", "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", str(song),
                "-af", "loudnorm=I=-14:TP=-1.0:LRA=20:print_format=json", "-f", "null", "-"])
    st = json.loads(meas[meas.rindex("{"):meas.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.0:LRA=20:linear=true:measured_I={st['input_i']}:measured_TP={st['input_tp']}:"
          f"measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:offset={st['target_offset']}")
    out = vdir / "final.mp4"
    run(["ffmpeg", "-hide_banner", "-y", *inputs, "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", str(song),
         "-filter_complex", f"{concat};{vfade};{afade},{ln},aresample=48000[a]", "-map", "[v]", "-map", "[a]",
         "-frames:v", str(n_total), "-c:v", "h264_nvenc", "-preset", "p6", "-rc", "vbr", "-cq", "19", "-b:v", "0",
         "-profile:v", "high", "-pix_fmt", "yuv420p", *SDR, "-c:a", "aac", "-b:a", "192k", "-shortest", str(out)])
    print(f"{out}: {dur:.2f}s, {len(parts)} items")


if __name__ == "__main__":
    main()
