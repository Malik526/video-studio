"""Synthesised whoosh: the fallback transition sound when library/sfx has no file for it.

Filtered noise whose brightness and level swell into a peak then drop away, panned left to right.
"""
import numpy as np

from audio_io import RATE

DUR, PEAK = 0.75, 0.48  # seconds; the peak is what lines up with the cut


def make(seed: int = 7) -> np.ndarray:
    n = int(DUR * RATE)
    t = np.arange(n) / RATE
    rng = np.random.default_rng(seed)
    noise = rng.standard_normal((n, 2)).astype(np.float32)

    rise = np.clip(t / PEAK, 0, 1) ** 2.2
    fall = np.clip(1 - (t - PEAK) / (DUR - PEAK), 0, 1) ** 1.6
    amp = np.where(t < PEAK, rise, fall)
    cutoff = 250 + 5500 * amp  # opens up as it swells, closes as it leaves

    lo = np.zeros_like(noise)
    hi_state = np.zeros(2, dtype=np.float32)
    lo_state = np.zeros(2, dtype=np.float32)
    a_hp = np.exp(-2 * np.pi * 180 / RATE)
    for i in range(n):  # one-pole low-pass with a moving cutoff, then strip the rumble
        a = np.exp(-2 * np.pi * cutoff[i] / RATE)
        lo_state = (1 - a) * noise[i] + a * lo_state
        hi_state = (1 - a_hp) * lo_state + a_hp * hi_state
        lo[i] = lo_state - hi_state

    pan = np.clip(t / DUR, 0, 1)
    out = lo * amp[:, None]
    out[:, 0] *= np.cos(pan * np.pi / 2) * 1.2
    out[:, 1] *= np.sin(pan * np.pi / 2 + 0.25) * 1.2
    return (out / np.abs(out).max() * 0.9).astype(np.float32)
