"""Side-by-side comparison card: the speaker shrinks into a strip at the top while two videos (e.g. palette A and
palette B versions) rise up next to each other and play in sync, then the speaker grows back to full screen.

edit.json broll item:
{"card": "split_compare", "start": 27.4, "end": 36.5,
 "a": "work/<video A>/final.mp4", "b": "work/<video B>/final.mp4", "from": 4.6,   # source time both start at
 "labels": [{"letter": "A", "name": "ONYX / SAND", "fill": "#D6CEC0", "ink": "#191919"},
            {"letter": "B", "name": "ESPRESSO / HONEY", "fill": "#B68A45", "ink": "#392F28"}]}
The first and last frames equal the speaker full screen, so the cut in and out is invisible; the move is the
transition (like the pip layout). The compared videos are muted: the speaker keeps talking over them.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from cards.common import ease_in_out, prog
from common import ROOT

SDR_TAGS = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
STRIP_H = 640          # speaker strip height when split
TILE_W, TILE_H = 486, 864
TILE_Y, GAP = 724, 36
MOVE = 0.55            # seconds for the shrink / grow move
FACE_Y = 0.3           # where to keep the face when cropping the speaker into the strip


def frames(path: Path, start: float, n: int, w: int, h: int):
    """Yield n rgb24 frames of `path` from `start`, scaled to cover w x h (centre crop); hold the last frame."""
    vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{start:.4f}", "-i", str(path), "-frames:v", str(n),
                           "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    size, last = w * h * 3, bytes(w * h * 3)
    for _ in range(n):
        buf = ff.stdout.read(size)
        last = buf if len(buf) == size else last
        yield Image.frombytes("RGB", (w, h), last)
    ff.stdout.close()
    ff.wait()


def hex_rgb(h: str) -> tuple:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rounded(img: Image.Image, radius: int) -> Image.Image:
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, img.width - 1, img.height - 1], radius=radius, fill=255)
    out = img.convert("RGBA")
    out.putalpha(mask)
    return out


def speaker_in(face: Image.Image, w: int, h: int) -> Image.Image:
    """The full-frame speaker cropped to a w x h window around the face, scaled to fill it."""
    W, H = face.size
    ch = min(H, W * h / w)
    cy = min(max(H * FACE_Y + ch * 0.02, ch / 2), H - ch / 2)
    crop = face.crop((0, int(cy - ch / 2), W, int(cy + ch / 2)))
    return crop.resize((w, max(1, int(h))), Image.LANCZOS)


def render_split(idx: int, item: dict, style: dict, canvas: dict, out_dir: Path, stills: bool) -> str:
    w, h, fps = canvas["width"], canvas["height"], canvas["fps"]
    dur = item["end"] - item["start"]
    n = round(dur * fps)
    name = f"{idx:02d}_split_compare"
    base = out_dir.parent / "base.mov"
    bg = tuple(style["bg"])
    font = ImageFont.truetype(style["font_heavy"], 54)
    small = ImageFont.truetype(style["font_bold"], 26)
    labels = item.get("labels", [{"letter": "A", "name": "", "fill": "#D6CEC0", "ink": "#191919"},
                                 {"letter": "B", "name": "", "fill": "#B68A45", "ink": "#392F28"}])
    src = [ROOT / item["a"], ROOT / item["b"]]
    xs = [(w - 2 * TILE_W - GAP) // 2, (w - 2 * TILE_W - GAP) // 2 + TILE_W + GAP]

    def compose(i: int, face: Image.Image, tiles: list[Image.Image]) -> Image.Image:
        t = i / fps
        p = min(ease_in_out(prog(t, 0, MOVE)), 1 - ease_in_out(prog(t, dur - MOVE, dur)))
        if p <= 0.001:
            return face
        out = Image.new("RGB", (w, h), bg)
        # speaker: full frame -> strip at the top
        sh = h + (STRIP_H - h) * p
        out.paste(speaker_in(face, w, sh), (0, 0))
        d = ImageDraw.Draw(out)
        for k, (tile, lab) in enumerate(zip(tiles, labels)):
            # tiles rise from below, B a beat after A
            q = min(ease_in_out(prog(t, 0.08 * k, MOVE + 0.08 * k)),
                    1 - ease_in_out(prog(t, dur - MOVE - 0.08 * (1 - k), dur - 0.08 * (1 - k))))
            if q <= 0.001:
                continue
            y = int(TILE_Y + (1 - q) * (h - TILE_Y + 40))
            fill, ink = hex_rgb(lab["fill"]), hex_rgb(lab["ink"])
            d.rounded_rectangle([xs[k] - 5, y - 5, xs[k] + TILE_W + 5, y + TILE_H + 5], radius=30, fill=fill)
            out.paste(rounded(tile, 26), (xs[k], y), rounded(tile, 26))
            # letter badge straddling the tile's top edge, palette name beside it
            bx, by = xs[k] + 58, y
            d.ellipse([bx - 44, by - 44, bx + 44, by + 44], fill=fill, outline=bg, width=6)
            d.text((bx, by + 2), lab["letter"], font=font, fill=ink, anchor="mm")
            if lab.get("name"):
                d.rounded_rectangle([bx + 50, by - 22, bx + 60 + small.getlength(lab["name"]) + 18, by + 22],
                                    radius=22, fill=bg)
                d.text((bx + 68, by + 1), lab["name"], font=small, fill=fill, anchor="lm")
        return out

    if stills:
        for pct in (5, 30, 60, 95):
            i = int(n * pct / 100)
            face = next(frames(base, item["start"] + i / fps, 1, w, h))
            tiles = [next(frames(s, item.get("from", 0) + i / fps, 1, TILE_W, TILE_H)) for s in src]
            compose(i, face, tiles).save(out_dir / f"{name}_{pct}.png")
        return name
    ff = subprocess.Popen(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", *SDR_TAGS,
         str(out_dir / f"{name}.mov")], stdin=subprocess.PIPE)
    faces = frames(base, item["start"], n, w, h)
    a_frames = frames(src[0], item.get("from", 0), n, TILE_W, TILE_H)
    b_frames = frames(src[1], item.get("from", 0), n, TILE_W, TILE_H)
    for i, (face, ta, tb) in enumerate(zip(faces, a_frames, b_frames)):
        ff.stdin.write(compose(i, face, [ta, tb]).tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError(f"ffmpeg failed on {name}")
    return name
