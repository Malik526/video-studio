"""Fetch the brand typefaces from Google Fonts' official repository and build the static weights the pipeline uses.

Usage: python3 branding/fetch_fonts.py
Downloads the variable/static sources and OFL licences into branding/fonts/source/, then writes one static TTF per
approved weight into branding/fonts/, each with its own family name (e.g. "Manrope SemiBold") so libass, PIL and
any other renderer select exactly that weight instead of silently falling back.
Needs fontTools (pip install --user fonttools).
"""
import urllib.request
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

FONTS = Path(__file__).resolve().parent / "fonts"
SRC = FONTS / "source"
REPO = "https://raw.githubusercontent.com/google/fonts/main/ofl"
DOWNLOADS = {
    "PlayfairDisplay[wght].ttf": "playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf",
    "PlayfairDisplay-Italic[wght].ttf": "playfairdisplay/PlayfairDisplay-Italic%5Bwght%5D.ttf",
    "PlayfairDisplay-OFL.txt": "playfairdisplay/OFL.txt",
    "Manrope[wght].ttf": "manrope/Manrope%5Bwght%5D.ttf",
    "Manrope-OFL.txt": "manrope/OFL.txt",
    "IBMPlexMono-Regular.ttf": "ibmplexmono/IBMPlexMono-Regular.ttf",
    "IBMPlexMono-Medium.ttf": "ibmplexmono/IBMPlexMono-Medium.ttf",
    "IBMPlexMono-OFL.txt": "ibmplexmono/OFL.txt",
}
# output file stem -> (source file, weight or None for an already-static font, family name, style name)
STATICS = {
    "PlayfairDisplay-Medium": ("PlayfairDisplay[wght].ttf", 500, "Playfair Display Medium", "Regular"),
    "PlayfairDisplay-SemiBold": ("PlayfairDisplay[wght].ttf", 600, "Playfair Display SemiBold", "Regular"),
    "PlayfairDisplay-MediumItalic": ("PlayfairDisplay-Italic[wght].ttf", 500, "Playfair Display Medium", "Italic"),
    "PlayfairDisplay-SemiBoldItalic": ("PlayfairDisplay-Italic[wght].ttf", 600, "Playfair Display SemiBold", "Italic"),
    "Manrope-Medium": ("Manrope[wght].ttf", 500, "Manrope Medium", "Regular"),
    "Manrope-SemiBold": ("Manrope[wght].ttf", 600, "Manrope SemiBold", "Regular"),
    "Manrope-Bold": ("Manrope[wght].ttf", 700, "Manrope Bold", "Regular"),
    "IBMPlexMono-Regular": ("IBMPlexMono-Regular.ttf", None, "IBM Plex Mono", "Regular"),
    "IBMPlexMono-Medium": ("IBMPlexMono-Medium.ttf", None, "IBM Plex Mono Medium", "Regular"),
}


def rename(font: TTFont, family: str, style: str) -> None:
    """Give the static instance a unique family so renderers can't pick a different weight."""
    names = font["name"]
    full = f"{family} {style}" if style != "Regular" else family
    ps = full.replace(" ", "")
    for nid in (16, 17, 21, 22, 25):  # typographic/WWS/variation names would let apps regroup the weights
        names.removeNames(nameID=nid)
    for nid, value in ((1, family), (2, style), (3, f"{ps};brand"), (4, full), (6, ps)):
        names.setName(value, nid, 3, 1, 0x409)
        names.setName(value, nid, 1, 0, 0)
    sel = font["OS/2"].fsSelection & ~0b1100001
    font["OS/2"].fsSelection = sel | (0b1 if style == "Italic" else 0b1000000)
    font["head"].macStyle = 0b10 if style == "Italic" else 0


def main() -> None:
    SRC.mkdir(parents=True, exist_ok=True)
    for name, path in DOWNLOADS.items():
        dst = SRC / name
        if not dst.exists():
            urllib.request.urlretrieve(f"{REPO}/{path}", dst)
            print("downloaded", name, dst.stat().st_size, "bytes")
    for stem, (src, weight, family, style) in STATICS.items():
        font = TTFont(SRC / src)
        if weight is not None:
            font = instantiateVariableFont(font, {"wght": weight}, updateFontNames=False)
            font["OS/2"].usWeightClass = weight
        if "STAT" in font:
            del font["STAT"]
        rename(font, family, style)
        font.save(FONTS / f"{stem}.ttf")
        print("built", stem)
    for lic in SRC.glob("*-OFL.txt"):
        (FONTS / lic.name).write_bytes(lic.read_bytes())


if __name__ == "__main__":
    main()
