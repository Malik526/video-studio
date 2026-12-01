"""Print each clip's words with start times and the pauses between them.

Usage: python3 scripts/show_timings.py work/<video>/ [--gap 0.25]
"""
import argparse
import json
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video_dir", type=Path)
    ap.add_argument("--gap", type=float, default=0.25)
    args = ap.parse_args()

    transcript = json.loads((args.video_dir / "transcript.json").read_text())
    for clip, data in transcript.items():
        print(f"== {clip} ({data['duration']}s)")
        prev_end, parts = 0.0, []
        for w in data["words"]:
            if w["s"] - prev_end > args.gap:
                parts.append(f"[{w['s'] - prev_end:.2f}]")
            parts.append(f"{w['w']}@{w['s']:.2f}-{w['e']:.2f}")
            prev_end = w["e"]
        parts.append(f"[tail {data['duration'] - prev_end:.2f}]")
        print(" ".join(parts))


if __name__ == "__main__":
    main()
