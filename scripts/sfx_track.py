"""Build work/<video>/audio/sfx.wav: a transition sound on every B-roll card, peak landing on the cut.

Usage: python3 scripts/sfx_track.py work/<video>/
Sound per card comes from edit.json "sfx": {"in": "<name>", "out": null}, else the preset's sfx.in / sfx.out.
<name> is a file stem in library/sfx (pulled from Drive sfx/); "whoosh" with no such file uses the built-in synth.
Every instance is levelled the same, a fixed amount under the voice.
"""
import argparse
from pathlib import Path

import numpy as np

from audio_io import AUDIO_EXTS, RATE, load, lufs, lufs_of, save
from common import ROOT, load_edit
from whoosh import make as synth_whoosh

LIB = ROOT / "library" / "sfx"


def sound(name: str) -> tuple[np.ndarray, str]:
    hits = sorted(p for p in LIB.glob("*") if p.stem == name and p.suffix.lower() in AUDIO_EXTS) if LIB.exists() else []
    if hits:
        return load(hits[0]), hits[0].name
    if name == "whoosh":
        return synth_whoosh(), "built-in whoosh"
    raise FileNotFoundError(f"sound effect '{name}' not in {LIB} (run pull_library.py?)")


def peak_index(clip: np.ndarray) -> int:
    """Loudest 10 ms block: the moment that should hit the cut."""
    block = RATE // 100
    energy = [float(np.mean(clip[i:i + block] ** 2)) for i in range(0, len(clip) - block, block)]
    return int(np.argmax(energy)) * block


def place(track: np.ndarray, clip: np.ndarray, at: float) -> None:
    start = int(at * RATE) - peak_index(clip)
    a, b = max(0, start), min(len(track), start + len(clip))
    if b > a:
        track[a:b] += clip[a - start:b - start]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video_dir", type=Path)
    args = ap.parse_args()
    vdir = args.video_dir.resolve()
    edit, preset = load_edit(vdir)
    cfg = {**preset["sfx"], **edit.get("sfx", {})}
    out_dir = vdir / "audio"
    out_dir.mkdir(exist_ok=True)
    out = out_dir / "sfx.wav"
    out.unlink(missing_ok=True)
    if not edit["broll"] or not (cfg.get("in") or cfg.get("out")):
        print("no B-roll or no transition sound set: skipping sfx")
        return

    voice_lufs = lufs(vdir / "base.mov")
    n = len(load(vdir / "base.mov"))
    track = np.zeros((n, 2), dtype=np.float32)
    used = []
    for key, when in (("in", "start"), ("out", "end")):
        if not cfg.get(key):
            continue
        clip, label = sound(cfg[key])
        gain = 10 ** ((voice_lufs - cfg["under_voice_db"] - lufs_of(clip, out_dir / "_sfx.wav")) / 20)
        for item in edit["broll"]:
            place(track, clip * gain, item[when])
        used.append(f"{key}: {label} x{len(edit['broll'])}")
    save(out, track)
    print(f"sfx: {', '.join(used)} | {cfg['under_voice_db']} LU under voice ({voice_lufs} LUFS)")


if __name__ == "__main__":
    main()
