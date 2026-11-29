#!/usr/bin/env python3
"""Recalculate the glyph bounding boxes in the bundled Fluent System Icons fonts.

The upstream fonts (microsoft/fluentui-system-icons) store a bounding box of (0, 0, xMax, yMax) for almost every glyph,
and a left side bearing of 0 to match, instead of the box of the outline. Text rendering doesn't notice, but anything
that reads the stored boxes does: CoreText returns them as glyph bounds, so .NET MAUI's iOS and Mac Catalyst
FontImageSource (which centers a glyph's ink since iOS 26) draws icons off center, up and to the right.

This script stores the real box of every outline and sets each left side bearing to the new xMin. The fonts keep
the "left side bearing point at x=0" head flag, so the outlines and the glyph origin don't move: only the metadata
changes.

Usage (in a virtual environment with fontTools: python3 -m venv .venv && .venv/bin/pip install fonttools):
    .venv/bin/python eng/fix_font_bounds.py           # fix the fonts in place
    .venv/bin/python eng/fix_font_bounds.py --check   # fail if any font needs fixing (CI)

Run it again after updating the fonts from upstream.
"""

import argparse
import pathlib
import sys

from fontTools.ttLib import TTFont

FONTS = pathlib.Path(__file__).resolve().parent.parent / "src" / "IconFont.Maui.FluentIcons" / "Resources" / "Fonts"


def wrong_glyphs(font: TTFont) -> list[str]:
    glyf = font["glyf"]
    hmtx = font["hmtx"].metrics
    names = [name for name in font.getGlyphOrder() if glyf[name].numberOfContours != 0]

    # Read every stored box first: recalculating a composite also recalculates its components in memory.
    stored = {name: (glyf[name].xMin, glyf[name].yMin, glyf[name].xMax, glyf[name].yMax) for name in names}
    wrong = []
    for name in names:
        glyph = glyf[name]
        glyph.recalcBounds(glyf)
        if stored[name] != (glyph.xMin, glyph.yMin, glyph.xMax, glyph.yMax) or hmtx[name][1] != glyph.xMin:
            wrong.append(name)
    return wrong


def fix(path: pathlib.Path) -> int:
    font = TTFont(path, recalcBBoxes=False)
    wrong = wrong_glyphs(font)
    if not wrong:
        return 0

    # The head flag says the left side bearing point is at x=0, so the bearing must equal xMin to keep the origin.
    assert font["head"].flags & 0b10, f"{path.name}: expected the 'lsb at x=0' head flag"
    glyf = font["glyf"]
    hmtx = font["hmtx"].metrics
    for name in wrong:
        advance, _ = hmtx[name]
        hmtx[name] = (advance, glyf[name].xMin)

    # recalcBBoxes also updates the font-wide box in head and the extents in hhea and maxp.
    font.recalcBBoxes = True
    font.save(path)
    return len(wrong)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="only report fonts that need fixing")
    args = parser.parse_args()

    failed = False
    for path in sorted(FONTS.glob("*.ttf")):
        if args.check:
            count = len(wrong_glyphs(TTFont(path, recalcBBoxes=False)))
            if count:
                print(f"{path.name}: {count} glyphs have a wrong bounding box or side bearing; run eng/fix_font_bounds.py")
                failed = True
            else:
                print(f"{path.name}: OK")
        else:
            print(f"{path.name}: fixed {fix(path)} glyphs")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
