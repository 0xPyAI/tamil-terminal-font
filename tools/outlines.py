"""Small drawing operations for the fitted, unhinted TrueType outlines."""

from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates, flagOnCurve


def continue_contour(pen, points, flags, first, last):
    """Follow the fitted source curve up to and including an on-curve point."""
    start = first
    for index in range(first, last + 1):
        if flags[index] & flagOnCurve:
            if start == index:
                pen.lineTo(points[index])
            else:
                pen.qCurveTo(*points[start : index + 1])
            start = index + 1
    if start != last + 1:
        raise ValueError("Unexpected off-curve end of source segment")


def replace_contours(glyph, start, stop, drawing):
    """Splice complete contours, preserving the other curves and their on-curve flags."""
    ends = glyph.endPtsOfContours
    if not 0 <= start < stop <= len(ends):
        raise ValueError(f"Invalid contour range [{start}, {stop})")
    first = ends[start - 1] + 1 if start else 0
    last = ends[stop - 1] + 1
    shift = len(drawing.coordinates) - (last - first)
    glyph.coordinates = GlyphCoordinates(
        [*glyph.coordinates[:first], *drawing.coordinates, *glyph.coordinates[last:]]
    )
    glyph.flags = glyph.flags[:first] + drawing.flags + glyph.flags[last:]
    glyph.endPtsOfContours = [
        *ends[:start],
        *(end + first for end in drawing.endPtsOfContours),
        *(end + shift for end in ends[stop:]),
    ]
    glyph.numberOfContours = len(glyph.endPtsOfContours)


def oval(pen, cx, cy, width, height, curve=0.475):
    """Cut a counter with explicit horizontal and vertical extrema."""
    a, b = width / 2, height / 2
    pen.moveTo((cx + a, cy))
    pen.qCurveTo((cx + a, cy + curve * b), (cx + curve * a, cy + b), (cx, cy + b))
    pen.qCurveTo((cx - curve * a, cy + b), (cx - a, cy + curve * b), (cx - a, cy))
    pen.qCurveTo((cx - a, cy - curve * b), (cx - curve * a, cy - b), (cx, cy - b))
    pen.qCurveTo((cx + curve * a, cy - b), (cx + a, cy - curve * b), (cx + a, cy))
    pen.closePath()
