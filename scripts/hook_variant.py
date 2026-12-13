"""Build a hook variant: a new hook in front of an existing video's body (simple style).

Usage: python3 scripts/hook_variant.py work/<base-video>/ <drive-hook-folder> work/<variant>/ --body-from IMG_3326
  e.g. python3 scripts/hook_variant.py ../work/12-12-26-calude-video-editor \
         "Talking Head/12-12-26-calude-video-editor/V3" ../work/12-12-26-calude-video-editor-v3 --body-from IMG_3326

It pulls the hook clips from Drive (video-studio-clips/<drive-hook-folder>), transcribes and auto-cuts them
(auto_cut.py), then appends the base video's body segments (every segment whose clip sorts at or after --body-from),
exactly as they were cut and hand-fixed in the base edit.json, with the base caption_fixes. Writes work/<variant>/
edit.json + transcript.json and links all clips into its raw/. Render with render_segments / captions / compose.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("base", type=Path)
    ap.add_argument("drive_hook_folder")
    ap.add_argument("variant", type=Path)
    ap.add_argument("--body-from", required=True, help="first clip of the base body, e.g. IMG_3326")
    ap.add_argument("--vocab", default="Claude Code, ChatGPT, PickleBatch")
    args = ap.parse_args()
    base, var = args.base.resolve(), args.variant.resolve()
    hook = var / "hook-only"
    (hook / "raw").mkdir(parents=True, exist_ok=True)
    (var / "raw").mkdir(exist_ok=True)

    src = f"gdrive:video-studio-clips/{args.drive_hook_folder}"
    subprocess.run(["rclone", "copy", src, str(hook / "raw"), "--exclude", "_exports/**"], check=True)
    hook_clips = sorted(p.name for p in (hook / "raw").iterdir() if p.suffix.lower() in {".mov", ".mp4"})
    if not hook_clips:
        sys.exit(f"no clips found in {src}")
    subprocess.run([sys.executable, str(HERE / "transcribe.py"), str(hook), "--vocab", args.vocab], check=True)
    subprocess.run([sys.executable, str(HERE / "auto_cut.py"), str(hook), "--force"], check=True)

    base_edit = json.loads((base / "edit.json").read_text())
    body = [s for s in base_edit["segments"] if s["clip"] >= args.body_from]
    if not body:
        sys.exit(f"no base segments at or after {args.body_from}")
    hook_edit = json.loads((hook / "edit.json").read_text())

    for name in hook_clips:  # link every clip the variant uses into its raw/
        dst = var / "raw" / name
        if not dst.exists():
            os.symlink(hook / "raw" / name, dst)
    for name in sorted({s["clip"] for s in body}):
        dst = var / "raw" / name
        if not dst.exists():
            os.symlink((base / "raw" / name).resolve(), dst)

    transcript = {k: v for k, v in json.loads((base / "transcript.json").read_text()).items()
                  if k in {s["clip"] for s in body}}
    transcript.update(json.loads((hook / "transcript.json").read_text()))
    (var / "transcript.json").write_text(json.dumps(transcript, indent=1))

    edit = {
        "preset": base_edit.get("preset", "talking-head-simple"),
        "title": f"{base_edit.get('title', base.name)} — hook variant from {args.drive_hook_folder}",
        "notes": f"Hook: {', '.join(hook_clips)} (auto-cut). Body: {base.name} segments from {args.body_from} on.",
        "segments": hook_edit["segments"] + body,
        "broll": [],
        "caption_fixes": base_edit.get("caption_fixes", {}),
        "sfx": {"in": None, "out": None},
    }
    (var / "edit.json").write_text(json.dumps(edit, indent=1))
    print(f"{var.name}: {len(hook_edit['segments'])} hook + {len(body)} body segments. Review the hook text with "
          f"show_timings.py {hook}, then render.")


if __name__ == "__main__":
    main()
