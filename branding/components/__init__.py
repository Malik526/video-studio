"""Quiet Confidence components. Each module defines:

- NAME, OVERLAY (True: transparent frame drawn over footage; False: a full-frame card), DEFAULT_DURATION
- SAMPLE: representative params used for previews and tests
- render(fr, t, dur, p): draw one frame at time t (seconds) of a component lasting dur seconds

Use render_frame() to get a finished Frame; params override SAMPLE-free defaults inside each module.
"""
from __future__ import annotations

import importlib

from brand import Frame, fmt as get_fmt

NAMES = ["OpeningTitle", "SpokenCaption", "LowerThird", "ProductCallout", "ChapterCard", "StatCard",
         "TechnicalOverlay", "EndCard", "Thumbnail"]
MODULES = {
    "OpeningTitle": "opening_title", "SpokenCaption": "spoken_caption", "LowerThird": "lower_third",
    "ProductCallout": "product_callout", "ChapterCard": "chapter_card", "StatCard": "stat_card",
    "TechnicalOverlay": "technical_overlay", "EndCard": "end_card", "Thumbnail": "thumbnail",
}


def module(name: str):
    if name not in MODULES:
        raise KeyError(f"unknown component {name}; choose from {NAMES}")
    return importlib.import_module(f"components.{MODULES[name]}")


def render_frame(name: str, format_name: str, theme: str, t: float, dur: float | None, params: dict,
                 overlay: bool | None = None) -> Frame:
    mod = module(name)
    over = mod.OVERLAY if overlay is None else overlay
    fr = Frame(get_fmt(format_name), "dark" if over else theme, transparent=over)
    mod.render(fr, t, dur if dur is not None else mod.DEFAULT_DURATION, params)
    return fr
