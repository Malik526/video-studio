"""Transcribe every clip in a video's raw/ folder with word-level timestamps.

Usage: python3 scripts/transcribe.py work/<video>/ [--model base]
Writes work/<video>/transcript.json: {clip: {duration, words: [{w, s, e, p}]}}
"""
import argparse
import ctypes
import json
import time
from pathlib import Path

VIDEO_EXTS = {".mov", ".mp4", ".m4v"}


def preload_cuda_libs() -> None:
    """cuBLAS/cuDNN come from pip (nvidia-* wheels), which aren't on the loader path; load them up front."""
    try:
        import nvidia.cublas.lib
        import nvidia.cudnn.lib
    except ImportError:
        return
    for mod in (nvidia.cublas.lib, nvidia.cudnn.lib):
        for so in sorted(Path(list(mod.__path__)[0]).glob("lib*.so.*")):
            ctypes.CDLL(str(so), mode=ctypes.RTLD_GLOBAL)


preload_cuda_libs()
from faster_whisper import WhisperModel  # noqa: E402  (after the CUDA preload)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video_dir", type=Path)
    ap.add_argument("--model", default="base")
    ap.add_argument("--device", default="cuda", choices=["cuda", "cpu"])
    ap.add_argument("--vocab", default="PickleBatch", help="names Whisper should know (comma-separated); '' for none")
    args = ap.parse_args()
    prompt = "Um, uh, so, like, you know."  # keeps fillers in the text so they can be cut
    if args.vocab:
        prompt += f" I talk about {args.vocab}."

    clips = sorted(p for p in (args.video_dir / "raw").iterdir() if p.suffix.lower() in VIDEO_EXTS)
    t0 = time.time()
    compute_type = "float16" if args.device == "cuda" else "int8"
    model = WhisperModel(args.model, device=args.device, compute_type=compute_type)
    out = {}
    for clip in clips:
        segments, info = model.transcribe(
            str(clip), language="en", word_timestamps=True, vad_filter=False,
            initial_prompt=prompt,
        )
        words = [
            {"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3), "p": round(w.probability, 3)}
            for seg in segments for w in seg.words
        ]
        out[clip.name] = {"duration": round(info.duration, 3), "words": words}
        print(f"{clip.name}: {' '.join(x['w'] for x in words)}")
    (args.video_dir / "transcript.json").write_text(json.dumps(out, indent=1))
    print(f"transcribed {len(clips)} clips in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
