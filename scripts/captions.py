"""Build word-by-word captions (ASS) on the output timeline from transcript.json + edit.json.

Usage: python3 scripts/captions.py work/<video>/
Groups words into short chunks (breaking on punctuation) and highlights the word being spoken.
"""
import argparse
import json
import re
from pathlib import Path

from PIL import ImageFont

from common import load_edit, timeline


def ass_time(t: float) -> str:
    cs = max(0, round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def placed_words(edit: dict, transcript: dict) -> list[dict]:
    """Words that fall inside the kept segments, moved onto the output timeline. Muted segments
    ("volume": 0, e.g. a reused shot held under music) get no captions."""
    words = []
    for seg in timeline(edit):
        if seg.get("volume", 1) == 0:
            continue
        for w in transcript[seg["clip"]]["words"]:
            if not re.search(r"\w", w["w"]):  # punctuation-only "words" (e.g. a lone "-" at a cut-off) aren't spoken
                continue
            mid = (w["s"] + w["e"]) / 2
            # Whisper often stretches a clip's first word back to 0:00, so its midpoint can fall before a tight
            # cut although it is spoken inside it: also keep a word that starts before the cut but ends well inside
            # (tight cuts can leave only ~0.15 s of such a word after the cut, so the bar is 0.1 s)
            stretched_in = w["s"] < seg["in"] and w["e"] - seg["in"] >= 0.1 and w["e"] <= seg["out"]
            if seg["in"] <= mid <= seg["out"] or stretched_in:
                words.append({"w": w["w"], "s": seg["t0"] + max(0.0, w["s"] - seg["in"]),
                              "e": seg["t0"] + min(seg["out"], w["e"]) - seg["in"]})
    return words


def apply_fixes(words: list[dict], fixes: dict) -> None:
    """Swap misheard phrases. Counts may differ: the new words share the old span's timing evenly,
    and the last old word's trailing punctuation is kept."""
    for wrong, right in fixes.items():
        bad, good = wrong.lower().split(), right.split()
        i = 0
        while i <= len(words) - len(bad):
            norm = [re.sub(r"[^\w']", "", w["w"]).lower() for w in words[i:i + len(bad)]]
            if norm != bad:
                i += 1
                continue
            s, e = words[i]["s"], words[i + len(bad) - 1]["e"]
            # keep only the last old word's trailing punctuation (".org." -> ".", "-9." -> ".")
            trail = re.search(r"[^\w']*$", words[i + len(bad) - 1]["w"]).group()
            step = (e - s) / len(good)
            new = [{"w": g, "s": s + k * step, "e": s + (k + 1) * step} for k, g in enumerate(good)]
            new[-1]["w"] += trail
            words[i:i + len(bad)] = new
            i += len(good)


def chunks(words: list[dict], max_words: int) -> list[list[dict]]:
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) == max_words or w["w"][-1] in ".,!?":
            out.append(cur)
            cur = []
    return out + ([cur] if cur else [])


class Fitter:
    """Measures caption lines the way libass sizes them (Fontsize = ascent + descent, not em)."""

    def __init__(self, cap: dict):
        probe = ImageFont.truetype(cap["font_file"], 1000)
        asc, desc = probe.getmetrics()
        self.font = ImageFont.truetype(cap["font_file"], round(cap["size"] * 1000 / (asc + desc)))
        self.max_width = cap["max_width"] - 2 * cap["outline"]

    def width(self, group: list[dict]) -> float:
        return self.font.getlength(" ".join(w["w"].upper() for w in group))

    def split(self, group: list[dict]) -> list[list[dict]]:
        """Break a chunk that would overflow the frame into smaller ones."""
        if len(group) == 1 or self.width(group) <= self.max_width:
            return [group]
        mid = len(group) // 2
        return self.split(group[:mid]) + self.split(group[mid:])

    def scale(self, group: list[dict]) -> int:
        """Percent font scale for a single word that is still too wide."""
        return min(100, int(100 * self.max_width / self.width(group)))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video_dir", type=Path)
    args = ap.parse_args()
    edit, preset = load_edit(args.video_dir)
    cap, canvas = preset["captions"], preset["canvas"]
    transcript = json.loads((args.video_dir / "transcript.json").read_text())
    words = placed_words(edit, transcript)
    apply_fixes(words, edit.get("caption_fixes", {}))
    if preset.get("brand"):  # personal brand (Quiet Confidence): phrase captions from branding/brand.tokens.json
        import brand_captions
        print(brand_captions.write(edit, preset, words, args.video_dir / "captions.ass"))
        return

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {canvas['width']}
PlayResY: {canvas['height']}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{cap['font']},{cap['size']},{cap['color']},&H000000FF,&H00000000,&H64000000,0,0,0,0,100,100,1,0,1,{cap['outline']},{cap['shadow']},5,40,40,0,1
Style: Box,{cap['font']},{cap['size']},{cap.get('box_text', '&H00000000')},&H000000FF,{cap.get('box', '&H00FFFFFF')},&H00000000,0,0,0,0,100,100,1,0,3,{cap.get('box_pad', 14)},0,5,40,40,0,1
Style: Title,{cap['font']},{cap.get('title_size', 92)},&H00FFFFFF,&H000000FF,&H90000000,&H80000000,0,0,0,0,100,100,14,0,1,1,3,5,40,40,0,1
Style: Sub,Segoe UI,{cap.get('subtitle_size', 40)},&H00FFFFFF,&H000000FF,&H70000000,&H70000000,-1,0,0,0,100,100,4,0,1,1.5,2,5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    # in the "pip" layout, captions over a B-roll card switch to a boxed style (dark text on a white bar)
    pip = preset.get("broll", {}).get("layout") == "pip" and "box" in cap
    windows = [(b["start"], b["end"]) for b in edit.get("broll", [])] if pip else []
    fit = Fitter(cap)
    groups = [g for chunk in chunks(words, cap["max_words"]) for g in fit.split(chunk)]
    for gi, group in enumerate(groups):
        size = fit.scale(group)
        fs = f"\\fscx{size}\\fscy{size}" if size < 100 else ""
        group_end = groups[gi + 1][0]["s"] if gi + 1 < len(groups) else group[-1]["e"] + 0.4
        group_end = min(group_end, group[-1]["e"] + 0.6)  # don't hang on screen through pauses
        for wi, w in enumerate(group):
            start = w["s"]
            end = group[wi + 1]["s"] if wi + 1 < len(group) else group_end
            # decided per word, so a caption that runs into or out of a card switches style at the cut
            boxed = any(a <= start < b for a, b in windows)
            style, y = ("Box", cap["box_y"]) if boxed else ("Cap", cap["y"])
            base_col = cap.get("box_text", "&H00000000") if boxed else cap["color"]
            active = cap.get("box_active", cap["active_color"]) if boxed else cap["active_color"]
            if boxed and windows:  # never let a boxed event hang past its card's end, or a plain one into a card
                end = min(end, next(b for a, b in windows if a <= start < b))
            else:
                end = min([end] + [a for a, _ in windows if start < a])
            text = " ".join(
                (f"{{\\c{active}}}{x['w'].upper()}{{\\c{base_col}}}" if xi == wi else x["w"].upper())
                for xi, x in enumerate(group))
            pop = f"{{\\fscx{size * 88 // 100}\\fscy{size * 88 // 100}\\t(0,90,\\fscx{size}\\fscy{size})}}" if wi == 0 else ""
            events.append(f"Dialogue: 0,{ass_time(start)},{ass_time(end)},{style},,0,0,0,,"
                          f"{{\\pos({canvas['width'] // 2},{y}){fs}}}{pop}{text}")
    # optional title cards from edit.json "titles": [{"text", "sub", "start", "end", "y"}], faded in and out;
    # y is the title's height as a fraction of the frame (default 0.5), to keep it off the subject
    cx = canvas["width"] // 2
    for t in edit.get("titles", []):
        cy = int(canvas["height"] * t.get("y", 0.5))
        span = f"{ass_time(t['start'])},{ass_time(t['end'])}"
        events.append(f"Dialogue: 1,{span},Title,,0,0,0,,{{\\pos({cx},{cy - 30})\\fad(600,600)}}{t['text']}")
        if t.get("sub"):
            events.append(f"Dialogue: 1,{span},Sub,,0,0,0,,{{\\pos({cx},{cy + 50})\\fad(900,600)}}{t['sub']}")
    (args.video_dir / "captions.ass").write_text(header + "\n".join(events) + "\n")
    print(f"{len(words)} words in {len(groups)} caption chunks, {len(edit.get('titles', []))} titles")


if __name__ == "__main__":
    main()
