"""Tests for the simple style's tight-cut planner (scripts/auto_cut.py). Run: python3 -m pytest -q tests"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from auto_cut import plan_clip, speech_spans  # noqa: E402


def w(text, s, e):
    return {"w": text, "s": s, "e": e}


def test_speech_spans_are_the_gaps_between_silences():
    assert speech_spans([(0, 0.5), (2.0, 2.6), (4.0, 5.0)], 5.0) == [(0.5, 2.0), (2.6, 4.0)]
    assert speech_spans([], 3.0) == [(0.0, 3.0)]


def test_cuts_hug_the_words_and_drop_long_pauses():
    spans = [(0.5, 2.0), (2.2, 3.0), (4.5, 6.0)]  # 0.2 s pause (kept), 1.5 s pause (cut)
    words = [w("hi", 0.6, 1.0), w("there", 2.3, 2.9), w("again", 4.6, 5.9)]
    plan = plan_clip(spans, words, dur=7.0, pad_in=0.08, pad_out=0.12, max_gap=0.35)
    assert plan == [(0.42, 3.12), (4.42, 6.12)]


def test_spans_without_words_are_dropped():
    spans = [(0.5, 1.5), (2.5, 2.8), (4.0, 5.0)]  # the middle one is a breath with no transcript
    words = [w("one", 0.6, 1.4), w("two", 4.1, 4.9), w("-", 2.5, 2.8)]
    plan = plan_clip(spans, words, dur=6.0, pad_in=0.08, pad_out=0.12, max_gap=0.35)
    assert plan == [(0.42, 1.62), (3.92, 5.12)]


def test_a_click_under_a_stretched_first_word_is_not_a_cut():
    """Whisper stretched "If" back to 0:00 over a 0.1 s click before the real speech (seen on IMG_3307)."""
    spans = [(0.0, 0.10), (0.52, 3.50)]
    words = [w("If", 0.0, 0.64), w("you", 0.64, 0.72), w("line,", 2.94, 3.34)]
    plan = plan_clip(spans, words, dur=3.93, pad_in=0.08, pad_out=0.12, max_gap=0.35)
    assert plan == [(0.44, 3.62)]


def test_padding_clamps_to_the_clip_and_merges_touching_cuts():
    spans = [(0.02, 1.0), (1.4, 2.98)]  # 0.4 s pause: separate, but the pads make them touch
    words = [w("a", 0.1, 0.9), w("b", 1.5, 2.9)]
    plan = plan_clip(spans, words, dur=3.0, pad_in=0.2, pad_out=0.25, max_gap=0.35)
    assert plan == [(0.0, 3.0)]
