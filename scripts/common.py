"""Shared helpers: load a video's edit plan with its preset, run ffmpeg, build the timeline."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_edit(video_dir: Path) -> tuple[dict, dict]:
    """Return (edit, preset) for a work/<video>/ folder."""
    edit = json.loads((video_dir / "edit.json").read_text())
    preset = json.loads((ROOT / "presets" / f"{edit['preset']}.json").read_text())
    if preset.get("brand"):
        apply_brand(preset, edit.get("palette"))
    return edit, preset


def apply_brand(preset: dict, palette: str | None = None) -> None:
    """Fill a "brand": true preset from branding/brand.tokens.json (Quiet Confidence), so brand values live in one
    place: neutral editorial grade (+ optional grain), the 1.00 -> 1.04 push, brand fonts for libass, and component
    card overlays faded at the brand fade time."""
    tokens = json.loads((ROOT / "branding" / "brand.tokens.json").read_text())
    grading, motion = tokens["grading"]["ffmpeg"], tokens["motion"]
    color = preset.setdefault("color", {})
    color["grade"] = grading["grade"]
    if color.pop("grain", False):
        color["finish"] = grading["grain"]
    cuts = preset.setdefault("cuts", {})
    if cuts.get("slow_zoom") == "brand":
        cuts["slow_zoom"] = {"from": motion["pushInStartScale"], "to": motion["pushInEndScale"]}
    palette = palette or tokens["defaultPalette"]
    if palette not in tokens["palettes"]:
        raise ValueError(f"unknown brand palette '{palette}': choose from {list(tokens['palettes'])}")
    caps = preset.setdefault("captions", {})
    caps["fonts_dir"] = str(ROOT / "branding" / "fonts")
    caps["palette"] = palette
    broll = preset.setdefault("broll", {})
    broll.update(brand_card_style(tokens, palette))


def brand_card_style(tokens: dict, palette: str | None = None) -> dict:
    """Style for the animated cards (scripts/cards) in a brand palette (edit.json "palette": "neutral" | "warm"):
    dark by default, "theme": "light" per card. A color token is a palette color name or [a, b, k] = color a mixed
    k of the way toward color b."""
    import sys
    sys.path.insert(0, str(ROOT / "branding"))
    from brand import FONTS_DIR, FONT_FILES, hex_rgb

    pal = tokens["palettes"][palette or tokens["defaultPalette"]]
    colors = {name: hex_rgb(v) for name, v in pal["colors"].items()}

    def rgb(v):
        if isinstance(v, str):
            return list(colors[v])
        a, b, k = colors[v[0]], colors[v[1]], v[2]
        return [round(x + (y - x) * k) for x, y in zip(a, b)]

    cards = tokens["cards"]
    themes = {name: {key: rgb(v) for key, v in pal["cards"][name].items()} for name in ("dark", "light")}
    fonts = {f"font_{kind}": str(FONTS_DIR / FONT_FILES[(role, weight, False)])
             for kind, (role, weight) in cards["fonts"].items()}
    return {**fonts, **themes["dark"], "themes": themes, "motion": cards["motion"], "palette_lock": True,
            "transition": cards["transitionMs"] / 1000}


def run(cmd: list[str]) -> str:
    """Run a command, raise with its stderr on failure, return stderr (ffmpeg logs there)."""
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"{cmd[0]} failed:\n{res.stderr[-3000:]}")
    return res.stderr


def timeline(edit: dict, fps: int = 30) -> list[dict]:
    """Segments with frame count n and output-timeline start/end t0/t1.

    Durations snap to whole frames so video, audio, captions and cards share one clock.
    A segment's optional "hold" (seconds) freezes its last frame for that long after "out".
    """
    t, out = 0.0, []
    for seg in edit["segments"]:
        n = round((seg["out"] - seg["in"] + seg.get("hold", 0)) * fps)
        dur = n / fps
        out.append({**seg, "n": n, "dur": dur, "t0": round(t, 4), "t1": round(t + dur, 4)})
        t += dur
    return out
