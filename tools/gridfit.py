"""Subpixel adjustments for Tamil strokes on small Windows Terminal grids.

At 16 pixels per em a 1200-unit cell rounds down to 9 pixels. Two nearby
stems can both light the boundary pixel, even when the outlines are clear.
Nudge the edge of the ink in those sizes and let the rasterizer interpolate
the interior curves. Never move an advance, a vertical point or an anchor.
"""

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from fontTools.ttLib.tables.ttProgram import Program

DATA = Path(__file__).with_name("gridfit.txt")
COMMON = (16, 18, 19, 21)


@dataclass(frozen=True)
class Adjustment:
    inset: int
    contour: int = -1
    offset: int = 0


def adjustments(style):
    """Read displacements in 1/64 px. Positive trims the left, negative the right."""
    result = {}
    for line in DATA.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        text, *values = line.split()
        start = 0 if style == "Regular" else 4
        a, b, c, common = (Adjustment(int(x)) for x in values[start : start + 4])
        sizes = {12: a, 13: b, 14: c, **dict.fromkeys(COMMON, common)}
        for item in values[8:]:
            key, value = item.split("=")
            if key[0] not in "RB":
                raise ValueError(f"Unexpected style for {text}: {key}")
            if key[0] == style[0]:
                sizes[int(key[1:])] = Adjustment(*map(int, value.split(",")))
        if text in result or any(abs(a.inset) > 48 or abs(a.offset) > 18 for a in sizes.values()):
            raise ValueError(f"Unexpected grid adjustment for {text}")
        result[text] = {ppem: a for ppem, a in sizes.items() if a.inset or a.offset}
    return result


def references(glyph, adjustment):
    """Touch only the horizontal extrema of each contour, including counters."""
    points = glyph.coordinates
    width = glyph.xMax - glyph.xMin
    amount = adjustment.inset
    if not -1 <= adjustment.contour < len(glyph.endPtsOfContours):
        raise ValueError("Contour index outside the drawing")

    def x(i):
        return points[i][0]

    def shift(i):
        distance = glyph.xMax - x(i) if amount > 0 else x(i) - glyph.xMin
        return round(amount * distance / width)

    groups = defaultdict(list)
    start = 0
    for index, end in enumerate(glyph.endPtsOfContours):
        contour = range(start, end + 1)
        lo, hi = min(contour, key=x), max(contour, key=x)
        left, right = shift(lo), shift(hi)
        if index == adjustment.contour:
            # Align a small loop between strokes without changing its width.
            left += adjustment.offset
            right += adjustment.offset
        # A single touched point translates a whole contour. To resize
        # one, both sides must be touched even when one delta is zero.
        if left != right:
            groups[left].append(lo)
            groups[right].append(hi)
        elif left:
            groups[left].append(lo)
        start = end + 1
    return groups


def instructions(glyph, sizes):
    """Emit one conditional block per distinct shift, with no global state."""
    by_shift = defaultdict(list)
    for ppem, amount in sorted(sizes.items()):
        by_shift[amount].append(ppem)
    code = []
    for amount, pixels in by_shift.items():
        for i, ppem in enumerate(pixels):
            code.extend(["MPPEM[]", f"PUSH[] {ppem}", "EQ[]"])
            if i:
                code.append("OR[]")
        code.extend(["IF[]", "SVTCA[1]"])
        for delta, indices in references(glyph, amount).items():
            if len(indices) == 1:
                code.append(f"PUSH[] {indices[0]} {delta}")
            else:
                refs = " ".join(map(str, indices))
                code.extend([f"PUSH[] {refs} {len(indices)}", "SLOOP[]", f"PUSH[] {delta}"])
            code.append("SHPIX[]")
        code.extend(["IUP[1]", "EIF[]"])
    program = Program()
    program.fromAssembly(code)
    return program


def add_hints(font, style, names):
    """Run after merging. FontTools removes hints from the secondary fonts."""
    table = adjustments(style)
    if table.keys() != names.keys():
        raise ValueError(f"Grid fitting data out of sync: {table.keys() ^ names.keys()}")
    for text, sizes in table.items():
        if sizes:
            glyph = font["glyf"][names[text]]
            glyph.program = instructions(glyph, sizes)
            if len(glyph.program.getBytecode()) > font["maxp"].maxSizeOfInstructions:
                raise ValueError(f"Instruction budget exceeded for {text}")
