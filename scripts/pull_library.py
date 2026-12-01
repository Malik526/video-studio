"""Sync the music and sound-effect library from Drive into library/ (only new or changed files move).

Usage: python3 scripts/pull_library.py
Drive layout: video-studio-clips/music/<mood>/<track>  and  video-studio-clips/sfx/<name>
"""
import subprocess

from common import ROOT

REMOTE = "gdrive:video-studio-clips"
FOLDERS = ("music", "sfx")


def main() -> None:
    for folder in FOLDERS:
        dst = ROOT / "library" / folder
        dst.mkdir(parents=True, exist_ok=True)
        res = subprocess.run(["rclone", "copy", f"{REMOTE}/{folder}", str(dst)], capture_output=True, text=True)
        if res.returncode != 0:
            missing = "directory not found" in res.stderr
            print(f"{folder}: {'no such folder in Drive yet' if missing else res.stderr.strip()[-300:]}")
            continue
        files = sorted(p.relative_to(dst) for p in dst.rglob("*") if p.is_file())
        print(f"{folder}: {len(files)} files")
        for f in files:
            print(f"  {f}")


if __name__ == "__main__":
    main()
