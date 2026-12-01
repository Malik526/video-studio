"""Cut, color-convert, brightness-match and frame each segment, then join them into base.mov.

Usage: python3 scripts/render_segments.py work/<video>/
HDR (HLG/PQ) clips are tone-mapped to SDR bt709; SDR clips pass through untouched. preset.color.grade (optional)
is applied after that, and preset.color.finish (e.g. film grain) after scaling to the canvas.

Framing is either a static punch-in per segment ("zoom", the talking-head style) or, when preset.cuts.slow_zoom is
set, a slow push across each source clip: the zoom runs from slow_zoom.from at the clip's first kept frame to
slow_zoom.to at its last, so jump cuts inside one shot keep the same continuous move. A segment's "anchor": [x, y]
(0-1, default [0.5, 0.5]) is the point the push heads toward; use a high anchor for a head near the top of frame.
A segment's "hold" freezes its last frame for that many seconds (e.g. to give an end title room on a short shot).
A segment's "volume" (default 1) scales its own audio, e.g. 0 for a B-roll shot played under music only.
"""
import argparse
import json
import re
import statistics
import subprocess
import time
from pathlib import Path

from common import load_edit, run, timeline

SDR_TAGS = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]


def probe_transfer(clip: Path) -> str:
    res = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=color_transfer", "-of", "json", str(clip)], capture_output=True, text=True)
    streams = json.loads(res.stdout).get("streams", [{}])
    return streams[0].get("color_transfer", "")


def color_filter(clip: Path, preset: dict) -> str:
    hdr = probe_transfer(clip) in {"arib-std-b67", "smpte2084"}
    return preset["color"]["hdr_to_sdr"] if hdr else "format=yuv420p"


def frame_filter(seg: dict, preset: dict) -> str:
    """Punch-in crop biased toward the face, then scale to the canvas."""
    w, h, bias = preset["canvas"]["width"], preset["canvas"]["height"], preset["cuts"]["face_y_bias"]
    z = seg.get("zoom", 1.0)
    crop = f"crop=trunc(iw/{z}/2)*2:trunc(ih/{z}/2)*2:(iw-ow)/2:(ih-oh)*{bias}," if z != 1.0 else ""
    return f"{crop}scale={w}:{h}:flags=lanczos,setsar=1"


def slow_zoom_ranges(segs: list[dict], zoom: dict) -> list[tuple[float, float]]:
    """(zoom at segment start, zoom at segment end), progressing across each clip's kept range."""
    span: dict[str, tuple[float, float]] = {}
    for s in segs:
        lo, hi = span.get(s["clip"], (s["in"], s["in"] + s["dur"]))
        span[s["clip"]] = (min(lo, s["in"]), max(hi, s["in"] + s["dur"]))

    def z(clip: str, t: float) -> float:
        lo, hi = span[clip]
        return zoom["from"] + (zoom["to"] - zoom["from"]) * (t - lo) / (hi - lo)
    return [(z(s["clip"], s["in"]), z(s["clip"], s["in"] + s["dur"])) for s in segs]


def slow_zoom_filter(seg: dict, preset: dict, z0: float, z1: float) -> str:
    """Per-frame push-in: scale to cover the canvas at 2x times the zoom, crop toward the anchor, scale down.

    Working at 2x halves the size of each per-frame step, so the move reads as smooth, not steppy.
    """
    w, h = preset["canvas"]["width"], preset["canvas"]["height"]
    ax, ay = seg.get("anchor", [0.5, 0.5])
    z = f"({z0:.5f}+{z1 - z0:.5f}*t/{seg['dur']:.4f})"
    return (f"scale=w='trunc({2 * w}*{z}/2)*2':h='trunc({2 * h}*{z}/2)*2':eval=frame:"
            f"force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop={2 * w}:{2 * h}:'(iw-{2 * w})*{ax}':'(ih-{2 * h})*{ay}',"
            f"scale={w}:{h}:flags=lanczos,setsar=1")


def measure_luma(clip: Path, seg: dict, color: str) -> float:
    log = run(["ffmpeg", "-hide_banner", "-ss", str(seg["in"]), "-to", str(seg["out"]), "-i", str(clip),
               "-vf", f"{color},fps=2,scale=270:-2,signalstats,metadata=print:key=lavfi.signalstats.YAVG",
               "-an", "-f", "null", "-"])
    vals = [float(v) for v in re.findall(r"YAVG=([0-9.]+)", log)]
    return statistics.mean(vals)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video_dir", type=Path)
    args = ap.parse_args()
    vdir = args.video_dir
    edit, preset = load_edit(vdir)
    segs = timeline(edit, preset["canvas"]["fps"])
    out_dir = vdir / "segments"
    out_dir.mkdir(exist_ok=True)
    t_start = time.time()

    colors = [color_filter(vdir / "raw" / s["clip"], preset) for s in segs]
    gains = [1.0] * len(segs)
    if preset["color"]["match_brightness"]:
        # one gain per source clip, so cuts within a take never shift brightness
        per_clip: dict[str, list[float]] = {}
        for s, c in zip(segs, colors):
            per_clip.setdefault(s["clip"], []).append(measure_luma(vdir / "raw" / s["clip"], s, c))
        clip_luma = {k: statistics.mean(v) for k, v in per_clip.items()}
        ref = statistics.median(clip_luma.values())
        clip_gain = {k: round((ref - 16) / (y - 16), 4) for k, y in clip_luma.items()}
        gains = [clip_gain[s["clip"]] for s in segs]
        print("luma per clip:", {k: round(v, 1) for k, v in clip_luma.items()}, "-> gains", clip_gain)

    fade = preset["cuts"]["audio_fade"]
    slow = preset["cuts"].get("slow_zoom")
    zooms = slow_zoom_ranges(segs, slow) if slow else [None] * len(segs)
    grade = f",{preset['color']['grade']}" if preset["color"].get("grade") else ""
    finish = f",{preset['color']['finish']}" if preset["color"].get("finish") else ""
    for i, (seg, color, gain, zr) in enumerate(zip(segs, colors, gains, zooms)):
        dur = seg["dur"]
        match = f",lutyuv=y=clip(16+(val-16)*{gain}\\,16\\,235)" if abs(gain - 1) > 0.01 else ""
        framing = slow_zoom_filter(seg, preset, *zr) if zr else frame_filter(seg, preset)
        # "hold": freeze the last kept frame (before the zoom, so the slow push keeps moving over the still)
        hold = seg.get("hold", 0)
        pad_v = (f"trim=duration={seg['out'] - seg['in']:.4f},tpad=stop_mode=clone:stop_duration={hold},"
                 if hold else "")
        pad_a = f"atrim=duration={seg['out'] - seg['in']:.4f},apad=whole_dur={dur:.4f}," if hold else ""
        vf = f"{pad_v}{color}{match}{grade},{framing}{finish},fps={preset['canvas']['fps']}"
        af = (f"{pad_a}volume={seg.get('volume', 1)},afade=t=in:d={fade},afade=t=out:st={dur - fade:.3f}:d={fade},"
              f"aresample=48000")
        dst = out_dir / f"seg{i:02d}.mp4"
        run(["ffmpeg", "-hide_banner", "-y", "-ss", str(seg["in"]), "-i", str(vdir / "raw" / seg["clip"]),
             "-vf", vf, "-af", af, "-frames:v", str(seg["n"]), "-t", f"{dur:.4f}",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", *SDR_TAGS,
             "-c:a", "pcm_s16le", "-ac", "2", str(dst.with_suffix(".mov"))])
        if hold:  # in the same pass ffmpeg stops the padded audio early, so pad it to full length afterwards
            tmp = dst.with_name(dst.stem + "_pad.mov")
            run(["ffmpeg", "-hide_banner", "-y", "-i", str(dst.with_suffix(".mov")), "-c:v", "copy",
                 "-af", f"apad=whole_dur={dur:.4f}", "-t", f"{dur:.4f}", "-c:a", "pcm_s16le", str(tmp)])
            tmp.replace(dst.with_suffix(".mov"))
        framing_note = f"slow zoom {zr[0]:.3f}->{zr[1]:.3f}" if zr else f"zoom {seg.get('zoom', 1.0)}"
        print(f"seg{i:02d} {seg['clip']} {seg['in']}-{seg['out']} {framing_note} gain {gain}")
    # concat filter, not the concat demuxer: stream-copying mov segments added ~1 frame per cut and drifted A/V sync
    seg_files = [out_dir / f"seg{i:02d}.mov" for i in range(len(segs))]
    inputs = [arg for f in seg_files for arg in ("-i", str(f))]
    pads = "".join(f"[{i}:v][{i}:a]" for i in range(len(seg_files)))
    run(["ffmpeg", "-hide_banner", "-y", *inputs, "-filter_complex", f"{pads}concat=n={len(seg_files)}:v=1:a=1[v][a]",
         "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", *SDR_TAGS,
         "-c:a", "pcm_s16le", str(vdir / "base.mov")])
    print(f"base.mov: {segs[-1]['t1']}s, rendered in {time.time() - t_start:.1f}s")


if __name__ == "__main__":
    main()
