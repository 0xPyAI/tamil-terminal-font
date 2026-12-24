"""Fit the fractions, signs and punctuation of the Tamil Supplement block."""

import pathops
from details import open_details, silhouette
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from spacing import EDGE

# The gap before U+11FFF is unassigned. Do not map it to placeholder glyphs.
SYMBOLS = (*range(0x11FC0, 0x11FF2), 0x11FFF)

# Optical corrections for narrow curls in the fitted symbols. Values are
# horizontal displacements on the left, at the centre and on the right.
# Apply the same correction in each weight. Keep the cell edges fixed.
OFFSETS = {
    cp: offsets
    for offsets, group in {
        (0, 8, -16): (0x11FE2, 0x11FE5, 0x11FE7),
        (16, 8, 0): (0x11FC4, 0x11FC5, 0x11FC7, 0x11FCF, 0x11FD0, 0x11FD5, 0x11FE0, 0x11FEA),
        (36, -8, -26): (0x11FC3, 0x11FFF),
        (0, 0, 16): (0x11FE4, 0x11FEB, 0x11FEC, 0x11FED, 0x11FEF, 0x11FF0),
        (42, 0, 16): (0x11FD3, 0x11FE3),
        (54, 0, 12): (0x11FD6, 0x11FDB),
        (54, 18, 32): (0x11FC0, 0x11FCC, 0x11FD4, 0x11FEE),
        (54, 18, -34): (0x11FE8, 0x11FF1),
    }.items()
    for cp in group
}


def balance_symbol(glyph, cp):
    """Move the outer curls with their walls, tapering into the fixed edges."""
    if cp not in OFFSETS:
        return
    left, middle, right = OFFSETS[cp]
    centre = (glyph.xMin + glyph.xMax) / 2
    for i, (x, y) in enumerate(glyph.coordinates):
        side = left if x < centre else right
        ratio = min(1, abs(centre - x) / 210)
        taper = min(1, (x - glyph.xMin) / 140, (glyph.xMax - x) / 140)
        glyph.coordinates[i] = round(x + (ratio * side + (1 - ratio) * middle) * taper), y


def fit_regular_curl(glyph, cp):
    """Centre three small openings within their surrounding strokes."""
    if cp == 0x11FC0:
        # Give the left curl a slightly heavier outer wall.
        contour, count, dx, dy, growth = 2, 29, 10, 0, -8
    elif cp in (0x11FD6, 0x11FF1):
        # The same narrow lower curl occurs in both signs.
        contour, count, dx, dy, growth = 3, 23, 5, 14, 12
    else:
        return
    ends, points = glyph.endPtsOfContours, glyph.coordinates
    start, stop = ends[contour - 1] + 1, ends[contour] + 1
    if stop - start != count:
        raise ValueError(f"Unexpected curl in U+{cp:05X}")
    xs = [x for x, _ in points[start:stop]]
    left, right = min(xs), max(xs)
    centre = (left + right) / 2
    for i in range(start, stop):
        x, y = points[i]
        points[i] = round(x + dx + (x - centre) * growth / (right - left)), y + dy


def thicken(path, dx, dy):
    """Offset a stroke more across the compressed width than vertically."""
    if not dx:
        return path
    scale = dx / dy
    body = path.transform(scaleY=scale)
    rim = pathops.Path(body)
    rim.stroke(dx, pathops.LineCap.BUTT_CAP, pathops.LineJoin.MITER_JOIN, 2)
    rim.convertConicsToQuads(0.2)
    joined = pathops.op(body, rim, pathops.PathOp.UNION)
    return joined.transform(scaleY=1 / scale)


def fit_symbol(path, cell):
    """Centre one symbol and keep tall signs and deep loops inside the line."""
    left, bottom, right, top = path.bounds
    scale = min(2, (cell - 2 * EDGE) / (right - left))
    centre = (left + right) / 2
    above = min(2, 1704 / max(1, top))
    below = min(1.61, 520 / max(1, -bottom))

    def point(p):
        if p is None:
            return None
        x, y = p
        return round(cell / 2 + (x - centre) * scale), round(88 + y * (above if y >= 0 else below))

    recording = RecordingPen()
    path.draw(Cu2QuPen(recording, max_err=0.25))
    pen = TTGlyphPen(None)
    for op, points in recording.value:
        getattr(pen, op)(*(point(p) for p in points))
    glyph = pen.glyph()
    glyph.recalcBounds(None)
    return glyph


def details(glyph):
    """Measure separate shapes and counters after TrueType coordinate rounding."""
    contours = list(silhouette(glyph).contours)
    shapes = sum(not c.clockwise for c in contours)
    holes = sorted(c.area for c in contours if c.clockwise)
    return shapes, holes


def draw_symbol(source, cell, bold):
    path = pathops.Path()
    source.draw(path.getPen())
    path = pathops.simplify(path)
    original = fit_symbol(path, cell)
    shapes, holes = details(original)
    # The source only supplies Regular. First compensate for width compression,
    # then give Bold more stroke weight. Reduce the offset for delicate signs.
    left, _, right, _ = path.bounds
    extra = 22 * min(1, max(0, (right - left) / (cell - 2 * EDGE) - 0.54))
    dx = extra + (32 if bold else 0)
    dy = extra * 0.15 + (23 if bold else 0)
    if not dx:
        return original
    for step in range(8, 0, -1):
        glyph = fit_symbol(thicken(path, dx * step / 8, dy * step / 8), cell)
        parts, openings = details(glyph)
        if parts != shapes or len(openings) != len(holes):
            continue
        if all(new >= old * 0.4 for new, old in zip(openings, holes, strict=True)):
            return glyph
    raise ValueError("Cannot increase stroke weight without losing detail")


def add_supplement(font, source, bold):
    cell = font["hmtx"][font.getBestCmap()[ord("0")]][0]
    order = list(font.getGlyphOrder())
    tables = [t for t in font["cmap"].tables if t.format == 12 and t.isUnicode()]
    if not tables:
        raise ValueError("Missing full Unicode cmap")
    with TTFont(source) as supplement:
        glyphs = supplement.getGlyphSet()
        cmap = supplement.getBestCmap()
        for cp in SYMBOLS:
            name = f"ttm_{cp:05X}"
            if any(cp in table.cmap for table in tables):
                raise ValueError(f"Duplicate character U+{cp:05X}")
            glyph = draw_symbol(glyphs[cmap[cp]], cell, bold)
            glyph = open_details(glyph, 136, 260, 45)
            balance_symbol(glyph, cp)
            if not bold:
                fit_regular_curl(glyph, cp)
            font["glyf"][name] = glyph
            font["hmtx"][name] = (cell, glyph.xMin)
            order.append(name)
            for table in tables:
                table.cmap[cp] = name
    font.setGlyphOrder(order)
