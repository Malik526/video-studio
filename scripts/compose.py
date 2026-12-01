"""Lay the B-roll cards over base.mov, burn in captions, mix voice + music + transition sounds, export final.mp4.

Usage: python3 scripts/compose.py work/<video>/ [--out PATH]
Needs base.mov (render_segments.py), cards/ (render_cards.py) and captions.ass (captions.py);
uses audio/music_bed.wav (music_bed.py) and audio/sfx.wav (sfx_track.py) when present.
"""
import argparse
import json
import time
from pathlib import Path

from common import load_edit, run, timeline

SDR_TAGS = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]


def audio_mix(preset: dict, bed_inputs: list[int]) -> str:
    """Graph from input 0's audio (the voice) plus bed inputs to a [mix] label, beds at their pre-set levels."""
    voice = f"[0:a]{preset['audio']['voice_filters']},aresample=48000[voice]"
    if not bed_inputs:
        return f"{voice};[voice]anull[mix]"
    pads = "".join(f"[{i}:a]" for i in bed_inputs)
    return f"{voice};[voice]{pads}amix=inputs={len(bed_inputs) + 1}:normalize=0:duration=first[mix]"


def linear_loudnorm(inputs: list[str], graph: str, master: str) -> str:
    """Two-pass loudnorm: measure the mix, then return a loudnorm that applies one constant gain (linear=true).

    Single-pass loudnorm rides the level up and down, which pumps quiet gaps and room tone.
    """
    log = run(["ffmpeg", "-hide_banner", "-nostats", *inputs, "-filter_complex",
               f"{graph};[mix]{master}:print_format=json[o]", "-map", "[o]", "-f", "null", "-"])
    m = json.loads(log[log.rindex("{"):log.rindex("}") + 1])
    return (f"{master}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
            f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video_dir", type=Path)
    ap.add_argument("--out", type=Path, help="write here instead of work/<video>/final.mp4")
    args = ap.parse_args()
    vdir = args.video_dir
    edit, preset = load_edit(vdir)
    fade = preset.get("broll", {}).get("transition", 0)
    total = timeline(edit, preset["canvas"]["fps"])[-1]["t1"]
    ex = preset["export"]
    # optional open from / close to black (cinematic style); audio follows the close
    v_fade = "".join([f",fade=t=in:d={ex['fade_in']}" if ex.get("fade_in") else "",
                      f",fade=t=out:st={total - ex['fade_out']:.3f}:d={ex['fade_out']}" if ex.get("fade_out") else ""])
    a_fade = f",afade=t=out:st={total - ex['fade_out']:.3f}:d={ex['fade_out']}" if ex.get("fade_out") else ""

    inputs, chains, last = ["-i", str(vdir / "base.mov")], [], "0:v"
    for i, item in enumerate(edit["broll"]):
        inputs += ["-i", str(vdir / "cards" / f"{i:02d}_{item.get('card') or item['component']}.mov")]
        d, s = item["end"] - item["start"], item["start"]
        fades = (f"format=yuva420p,fade=t=in:st=0:d={fade}:alpha=1,fade=t=out:st={d - fade:.3f}:d={fade}:alpha=1,"
                 if fade > 0 else "")  # 0 = hard cut; the card's own entry motion is the transition
        chains.append(f"[{i + 1}:v]{fades}setpts=PTS-STARTPTS+{s}/TB[c{i}]")
        chains.append(f"[{last}][c{i}]overlay=eof_action=pass:enable='between(t,{s},{item['end']})'[v{i}]")
        last = f"v{i}"
    cap = preset["captions"]
    chains.append(f"[{last}]subtitles={vdir / 'captions.ass'}:fontsdir={cap['fonts_dir']}{v_fade},format=yuv420p[vout]")
    # voice, plus the music bed and transition sounds when their steps produced them, mixed at their set levels
    beds = [p for p in (vdir / "audio" / "music_bed.wav", vdir / "audio" / "sfx.wav") if p.exists()]
    first = len(inputs) // 2
    for p in beds:
        inputs += ["-i", str(p)]
    chains.append(audio_mix(preset, [first + i for i in range(len(beds))]))
    # measure the mix in an audio-only pass first, so the final loudness change is one steady gain
    audio_inputs = ["-i", str(vdir / "base.mov"), *[a for p in beds for a in ("-i", str(p))]]
    master = linear_loudnorm(audio_inputs, audio_mix(preset, [1 + i for i in range(len(beds))]),
                             preset["audio"]["master"])
    chains.append(f"[mix]{master}{a_fade}[aout]")

    out = args.out or vdir / "final.mp4"
    t0 = time.time()
    run(["ffmpeg", "-hide_banner", "-y", *inputs, "-filter_complex", ";".join(chains),
         "-map", "[vout]", "-map", "[aout]", "-c:v", ex["vcodec"], *ex["vopts"], *SDR_TAGS,
         *ex["acodec_opts"], "-movflags", "+faststart", str(out)])
    print(f"{out} exported in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
