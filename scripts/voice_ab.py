"""Render short listening samples of different voice-processing chains, mixed with the video's music bed.

Usage: python3 scripts/voice_ab.py work/<video>/ [--start 0] [--dur 12]
Writes work/<video>/ab/<name>.m4a (each loudness-matched to -14 LUFS, so you judge tone, not volume) and prints
an artifact score: how unevenly each chain changes the background between words compared with the untouched voice.
A low, steady change is a clean cleanup; a large spread is the warbly, "robotic" gating sound.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from audio_io import RATE, load, speech_mask
from captions import placed_words
from common import load_edit, run
from compose import linear_loudnorm

PRESENCE = "highpass=f=90,equalizer=f=300:t=q:w=1:g=-2.5,equalizer=f=3500:t=q:w=1.2:g=3"
# slow, shallow expander: eases the background down ~6 dB between words instead of chopping it like a denoiser
EXPANDER = "volume=10dB,agate=threshold=0.025:ratio=3:range=0.35:attack=15:release=300,volume=-10dB"
CHAINS = {
    "A_clean": "highpass=f=80",
    "B_v1_denoise": "highpass=f=80,afftdn=nf=-25",
    "C_presence_eq": PRESENCE,
    "D_presence_eq_soft_expander": f"{PRESENCE},{EXPANDER}",
    "E_presence_eq_light_denoise": f"afftdn=nr=6:nf=-45,{PRESENCE}",
}


def block_levels(x: np.ndarray) -> np.ndarray:
    blk = RATE // 50
    return np.array([20 * np.log10(np.sqrt(np.mean(x[i:i + blk] ** 2)) + 1e-9) for i in range(0, len(x) - blk, blk)])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video_dir", type=Path)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--dur", type=float, default=12.0)
    args = ap.parse_args()
    vdir = args.video_dir.resolve()
    out_dir = vdir / "ab"
    out_dir.mkdir(exist_ok=True)
    bed = vdir / "audio" / "music_bed.wav"
    span = ["-ss", str(args.start), "-t", str(args.dur)]

    voices = {}
    for name, chain in CHAINS.items():
        inputs = [*span, "-i", str(vdir / "base.mov")] + ([*span, "-i", str(bed)] if bed.exists() else [])
        mix = "[voice][1:a]amix=inputs=2:normalize=0:duration=first[mix]" if bed.exists() else "[voice]anull[mix]"
        graph = f"[0:a]{chain},aresample=48000[voice];{mix}"
        master = linear_loudnorm(inputs, graph, "loudnorm=I=-14:TP=-1.0:LRA=20")
        run(["ffmpeg", "-hide_banner", "-y", *inputs, "-filter_complex", f"{graph};[mix]{master}[o]",
             "-map", "[o]", "-c:a", "aac", "-b:a", "192k", str(out_dir / f"{name}.m4a")])
        # voice-only version of the same chain, for the artifact score
        run(["ffmpeg", "-hide_banner", "-y", *span, "-i", str(vdir / "base.mov"), "-vn", "-af", chain,
             "-ac", "2", "-ar", str(RATE), str(out_dir / f"_{name}.wav")])
        voices[name] = load(out_dir / f"_{name}.wav")[:, 0]
        (out_dir / f"_{name}.wav").unlink()

    n = min(len(v) for v in voices.values())
    ref = block_levels(voices["A_clean"][:n])
    # background between words: blocks outside the transcript's speech, minus the digital silence of cut fades
    edit, _ = load_edit(vdir)
    words = [{**w, "s": w["s"] - args.start, "e": w["e"] - args.start}
             for w in placed_words(edit, json.loads((vdir / "transcript.json").read_text()))]
    talking = speech_mask(words, n, merge_gap=0.25, pad=0.05)[:: RATE // 50][: len(ref)]
    quiet = ~talking & (ref > -75)
    for name, v in voices.items():
        d = ref[quiet] - block_levels(v[:n])[quiet]
        print(f"{name:28s} background change between words: avg {d.mean():5.1f} dB, unevenness {d.std():4.1f} dB")


if __name__ == "__main__":
    main()
