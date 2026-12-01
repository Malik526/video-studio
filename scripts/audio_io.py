"""Audio helpers for the music and SFX steps: decode to numpy, write WAV, measure loudness, find speech."""
import re
import subprocess
from pathlib import Path

import numpy as np

RATE = 48000

AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg"}


def load(path: Path, start: float = 0.0) -> np.ndarray:
    """Decode any audio/video file to float32 stereo at RATE, shape (n, 2)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-i", str(path), "-vn", "-ac", "2",
                          "-ar", str(RATE), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()


def save(path: Path, audio: np.ndarray) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "-",
                    "-c:a", "pcm_f32le", str(path)], input=audio.astype(np.float32).tobytes(), check=True)


def lufs(path: Path) -> float:
    """Integrated loudness (EBU R128) of a file."""
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af", "ebur128",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    vals = re.findall(r"I:\s+(-?[0-9.]+) LUFS", log)
    return float(vals[-1])


def lufs_of(audio: np.ndarray, tmp: Path) -> float:
    save(tmp, audio)
    try:
        return lufs(tmp)
    finally:
        tmp.unlink(missing_ok=True)


def db(x: float) -> float:
    return 20 * np.log10(max(x, 1e-9))


def rms(audio: np.ndarray) -> float:
    return float(np.sqrt(np.mean(audio ** 2))) if len(audio) else 0.0


def speech_mask(words: list[dict], length: int, merge_gap: float = 0.5, pad: float = 0.1) -> np.ndarray:
    """Boolean per-sample mask of when the speaker is talking (words merged across short gaps)."""
    mask = np.zeros(length, dtype=bool)
    spans: list[list[float]] = []
    for w in words:
        if spans and w["s"] - spans[-1][1] < merge_gap:
            spans[-1][1] = w["e"]
        else:
            spans.append([w["s"], w["e"]])
    for s, e in spans:
        mask[max(0, int((s - pad) * RATE)): int((e + pad) * RATE)] = True
    return mask
