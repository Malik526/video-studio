"""Choose a background track for a video and remember the choice, so rotation and re-renders stay consistent.

Rules, in order:
1. edit.json music.track names a file (stem or path under library/music) -> use it.
2. This video already has a logged track -> reuse it (re-renders don't change the song).
3. Pick from library/music/<mood>/ (or all of library/music/ when no mood is set):
   rotate "cycle" (default) -> the least recently used track, so a folder of 4 plays 1-2-3-4-1...
   rotate "same"            -> the track this mood used last.
"""
import json
from datetime import date
from pathlib import Path

from audio_io import AUDIO_EXTS
from common import ROOT

LIB = ROOT / "library" / "music"
LOG = ROOT / "library" / "music_log.json"


def _log() -> list[dict]:
    return json.loads(LOG.read_text()) if LOG.exists() else []


def _tracks(mood: str | None) -> list[Path]:
    base = LIB / mood if mood else LIB
    return sorted(p for p in base.rglob("*") if p.suffix.lower() in AUDIO_EXTS) if base.exists() else []


def _rel(p: Path) -> str:
    return str(p.relative_to(LIB))


def pick(video: str, music: dict) -> Path | None:
    if music.get("track"):
        name = music["track"]
        hits = [p for p in _tracks(None) if p.stem == name or _rel(p) == name]
        if not hits:
            raise FileNotFoundError(f"music track '{name}' not in {LIB} (run pull_library.py?)")
        return hits[0]

    log = _log()
    mine = [e for e in log if e["video"] == video]
    if mine and (LIB / mine[-1]["track"]).exists():
        return LIB / mine[-1]["track"]

    mood = music.get("mood")
    tracks = _tracks(mood)
    if not tracks:
        return None
    used = [e["track"] for e in log if (not mood or e["track"].startswith(f"{mood}/"))]
    if music.get("rotate", "cycle") == "same" and used and (LIB / used[-1]).exists():
        return LIB / used[-1]
    last_use = {t: i for i, t in enumerate(used)}
    return min(tracks, key=lambda p: (last_use.get(_rel(p), -1), _rel(p)))


def remember(video: str, track: Path) -> None:
    log = [e for e in _log() if e["video"] != video]
    log.append({"video": video, "track": _rel(track), "date": date.today().isoformat()})
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text(json.dumps(log, indent=1))
