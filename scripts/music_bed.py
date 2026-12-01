"""Build work/<video>/audio/music_bed.wav: the chosen track looped/trimmed to the video, levelled against the voice.

Usage: python3 scripts/music_bed.py work/<video>/ [--track-file PATH]
edit.json "music": {"track": null, "mood": "calm", "rotate": "cycle", "level": 5, "start": null}
  level is the CapCut/Instagram slider feel (3 = barely there, 8 = present); it maps to dB under the voice.
The music sits at that level while the speaker talks and lifts a few dB in pauses; fades in and out.
No "music" block in edit.json, or no track found -> no bed (and the export has no music).
"""
import argparse
import json
from pathlib import Path

import numpy as np

from audio_io import RATE, db, load, lufs, lufs_of, rms, save, speech_mask
from captions import placed_words
from common import load_edit
from music_pick import pick, remember


def under_voice_db(level: float) -> float:
    """Slider 3 -> 26 dB under the voice, 5 -> ~23, 8 -> 18 (roughly 3-8% volume on a 100 = original scale)."""
    return 26 - 1.6 * (min(10.0, max(1.0, level)) - 3)


def skip_intro(track: np.ndarray, floor_db: float = -40) -> int:
    """Index of the first 50 ms block that isn't near-silence, so the bed doesn't open on dead air."""
    block = RATE // 20
    for i in range(0, len(track) - block, block):
        if db(rms(track[i:i + block])) > floor_db:
            return i
    return 0


def fit_length(track: np.ndarray, n: int, xfade: float) -> np.ndarray:
    """Loop with a crossfade until the track covers n samples, then cut to n."""
    x = int(xfade * RATE)
    out = track.copy()
    while len(out) < n:
        ramp = np.linspace(0, 1, x, dtype=np.float32)[:, None]
        overlap = out[-x:] * (1 - ramp) + track[:x] * ramp
        out = np.concatenate([out[:-x], overlap, track[x:]])
    return out[:n]


def envelope(words: list[dict], n: int, speech_db: float, lift_db: float, fade_in: float, fade_out: float) -> np.ndarray:
    ctrl_rate = 100
    hop = RATE // ctrl_rate
    talking = speech_mask(words, n)[::hop]
    gain_db = np.where(talking, speech_db, speech_db + lift_db).astype(np.float32)
    k = np.ones(20, dtype=np.float32) / 20  # 0.2 s ramps between speech and pauses
    gain_db = np.convolve(np.pad(gain_db, (10, 9), mode="edge"), k, mode="valid")
    gain = np.interp(np.arange(n), np.arange(len(gain_db)) * hop, 10 ** (gain_db / 20)).astype(np.float32)
    t = np.arange(n) / RATE
    gain *= np.clip(t / fade_in, 0, 1) * np.clip((n / RATE - t) / fade_out, 0, 1)
    return gain


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video_dir", type=Path)
    ap.add_argument("--track-file", type=Path, help="use this file instead of the library (testing)")
    args = ap.parse_args()
    vdir = args.video_dir.resolve()
    edit, preset = load_edit(vdir)
    out_dir = vdir / "audio"
    out_dir.mkdir(exist_ok=True)
    bed_path = out_dir / "music_bed.wav"
    bed_path.unlink(missing_ok=True)

    music = edit.get("music")
    if music is None:
        print("no music block in edit.json: skipping music")
        return
    cfg = preset["music"]
    track_path = args.track_file or pick(vdir.name, music)
    if track_path is None:
        print(f"no track found (mood={music.get('mood')!r}); add some to Drive music/ and run pull_library.py")
        return

    voice = load(vdir / "base.mov")
    n = len(voice)
    start = music.get("start")
    track = load(track_path, start or 0)
    if start is None:
        track = track[skip_intro(track):]
    track = fit_length(track, n, cfg["loop_crossfade"])

    words = placed_words(edit, json.loads((vdir / "transcript.json").read_text()))
    level = music.get("level", cfg["default_level"])
    voice_lufs, track_lufs = lufs(vdir / "base.mov"), lufs_of(track, out_dir / "_track.wav")
    speech_db = voice_lufs - under_voice_db(level) - track_lufs
    bed = track * envelope(words, n, speech_db, cfg["pause_lift_db"], cfg["fade_in"], cfg["fade_out"])[:, None]

    # correct once against what the music actually does under the speech (a whole-track average misses busy passages)
    talking = speech_mask(words, n)
    target = under_voice_db(level)
    voice_talk = lufs_of(voice[talking], out_dir / "_v.wav")
    first_gap = voice_talk - lufs_of(bed[talking], out_dir / "_b.wav")
    bed *= 10 ** ((first_gap - target) / 20)
    gap = voice_talk - lufs_of(bed[talking], out_dir / "_b.wav")
    save(bed_path, bed)
    if not args.track_file:
        remember(vdir.name, track_path)
    print(f"music: {track_path.name} | level {level} -> target {target:.1f} dB under voice | "
          f"measured {gap:.1f} LU under voice while talking (was {first_gap:.1f} before correction)")


if __name__ == "__main__":
    main()
