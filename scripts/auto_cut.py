"""Tight, clean cuts for the simple talking-head style: keep only the speech, trimmed close to the words.

Usage: python3 scripts/auto_cut.py work/<video>/ [--preset talking-head-simple] [--force]

For each clip in raw/ (file-name order) it measures where speech actually is (ffmpeg silencedetect, more exact at
the edges than Whisper's word times), merges speech separated by pauses shorter than `max_gap`, drops stretches with
no transcribed words (breaths, rustle), and pads each kept stretch by `pad_in` / `pad_out` seconds. Pauses longer
than `max_gap` inside a clip are cut out, and those jump cuts alternate a small punch-in (preset cuts.punch_in) so
they read as intentional. Writes edit.json (refuses to overwrite an existing one without --force).

Retakes, false starts and wrong words are a judgment call: read show_timings.py and delete or trim segments by hand.
Settings live in the preset under cuts.auto: pad_in, pad_out, max_gap, silence_db, min_silence.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

from common import ROOT

VIDEO_EXTS = {".mov", ".mp4", ".m4v"}


def silences(clip: Path, db: float, min_len: float) -> tuple[list[tuple[float, float]], float]:
    """Silent stretches [(start, end)] and the clip duration."""
    out = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(clip), "-af", f"silencedetect=n={db}dB:d={min_len}",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                str(clip)], capture_output=True, text=True).stdout.strip())
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", out)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]
    if len(ends) < len(starts):  # silent to the end of the clip
        ends.append(dur)
    return list(zip(starts, ends)), dur


def speech_spans(sil: list[tuple[float, float]], dur: float) -> list[tuple[float, float]]:
    """The complement of the silent stretches."""
    spans, t = [], 0.0
    for a, b in sorted(sil):
        if a > t:
            spans.append((t, a))
        t = max(t, b)
    if t < dur:
        spans.append((t, dur))
    return spans


def plan_clip(spans: list[tuple[float, float]], words: list[dict], dur: float, pad_in: float, pad_out: float,
              max_gap: float) -> list[tuple[float, float]]:
    """Keep spans that hold transcribed words, merge across short pauses, pad, clamp and de-overlap."""
    def has_words(a: float, b: float) -> bool:
        """A real word mostly inside the span (Whisper often stretches a clip's first word back over a click at
        0:00, so a bare overlap would keep that click as a cut)."""
        for w in words:
            if not re.search(r"\w", w["w"]):
                continue
            overlap = min(b, w["e"]) - max(a, w["s"])
            if overlap > 0 and (overlap >= 0.15 or overlap >= 0.5 * (w["e"] - w["s"])):
                return True
        return False

    kept = [(a, b) for a, b in spans if b - a >= 0.05 and has_words(a, b)]
    merged: list[list[float]] = []
    for a, b in kept:
        if merged and a - merged[-1][1] < max_gap:
            merged[-1][1] = b
        else:
            merged.append([a, b])
    out: list[tuple[float, float]] = []
    for a, b in merged:
        a, b = max(0.0, a - pad_in), min(dur, b + pad_out)
        if out and a <= out[-1][1]:  # padding made two cuts touch: keep them as one
            out[-1] = (out[-1][0], b)
        else:
            out.append((a, b))
    return [(round(a, 2), round(b, 2)) for a, b in out]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video_dir", type=Path)
    ap.add_argument("--preset", default="talking-head-simple")
    ap.add_argument("--force", action="store_true", help="overwrite an existing edit.json")
    args = ap.parse_args()
    vdir = args.video_dir
    edit_path = vdir / "edit.json"
    if edit_path.exists() and not args.force:
        raise SystemExit(f"{edit_path} exists; pass --force to replace it")
    preset = json.loads((ROOT / "presets" / f"{args.preset}.json").read_text())
    cfg = preset["cuts"]["auto"]
    punch = preset["cuts"].get("punch_in", 1.0)
    transcript = json.loads((vdir / "transcript.json").read_text())
    clips = sorted(p for p in (vdir / "raw").iterdir() if p.suffix.lower() in VIDEO_EXTS)

    segments, kept_total, raw_total = [], 0.0, 0.0
    for clip in clips:
        sil, dur = silences(clip, cfg["silence_db"], cfg["min_silence"])
        raw_total += dur
        words = transcript.get(clip.name, {}).get("words", [])
        plan = plan_clip(speech_spans(sil, dur), words, dur, cfg["pad_in"], cfg["pad_out"], cfg["max_gap"])
        for i, (a, b) in enumerate(plan):
            # alternate framing on jump cuts inside one clip; a new clip starts wide again
            segments.append({"clip": clip.name, "in": a, "out": b, "zoom": punch if i % 2 else 1.0})
            kept_total += b - a
        print(f"{clip.name}: {len(plan)} cut(s), kept {sum(b - a for a, b in plan):.2f}s of {dur:.2f}s")

    edit = {"preset": args.preset, "title": vdir.name, "segments": segments, "broll": [], "caption_fixes": {},
            "sfx": {"in": None, "out": None}}
    edit_path.write_text(json.dumps(edit, indent=1))
    print(f"edit.json: {len(segments)} segments, {kept_total:.1f}s kept of {raw_total:.1f}s raw")


if __name__ == "__main__":
    main()
