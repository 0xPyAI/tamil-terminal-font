"""Preserve small openings in single-cell Tamil symbols."""

import pathops
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen


def silhouette(glyph):
    path = pathops.Path()
    glyph.draw(path.getPen(), None)
    return pathops.simplify(path)


def enlarge_opening(contour, neighbours, width, height, clearance):
    """Grow about the centre, stopping short of any neighbouring stroke."""
    left, bottom, right, top = contour.bounds
    w, h = right - left, top - bottom
    # A flat loop below the baseline has less vertical room than a curl.
    if w > 1.35 * h:
        height = 155
    if width - w < 3 and height - h < 3:
        return contour

    # Stroke the other boundaries on both sides to reserve a minimum wall.
    # Never enlarge an existing intrusion into that band.
    band = pathops.Path()
    for adjacent in neighbours:
        band.addPath(adjacent)
    band.stroke(2 * clearance, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 1)
    band.convertConicsToQuads(0.2)

    def overlap(candidate):
        return pathops.op(band, candidate, pathops.PathOp.INTERSECTION).area

    limit = overlap(contour)
    cx, cy = (left + right) / 2, (bottom + top) / 2
    for step in range(8, 0, -1):
        sx = 1 + step * max(0, width / w - 1) / 8
        sy = 1 + step * max(0, height / h - 1) / 8
        trial = contour.transform(
            scaleX=sx, scaleY=sy, translateX=cx * (1 - sx), translateY=cy * (1 - sy)
        )
        if overlap(trial) <= limit:
            return trial
    return contour


def open_details(glyph, width, height, clearance, *, clockwise=False):
    """Separate the outlines at crossings, then refit only enclosed spaces."""
    parts = list(silhouette(glyph).contours)
    outer = [p for p in parts if not p.clockwise]
    holes = [p for p in parts if p.clockwise]
    changed = False
    for i, original in enumerate(holes):
        adjacent = outer + holes[:i] + holes[i + 1 :]
        holes[i] = enlarge_opening(original, adjacent, width, height, clearance)
        changed |= holes[i] is not original
    if not changed:
        return glyph

    path = pathops.Path()
    for part in outer + holes:
        path.addPath(part)
    if clockwise:
        path.reverse()
    pen = TTGlyphPen(None)
    path.draw(Cu2QuPen(pen, max_err=0.25))
    fitted = pen.glyph()
    fitted.recalcBounds(None)
    glyph.recalcBounds(None)
    # Rounding an intersection to font units can close a narrow join.
    after = list(silhouette(fitted).contours)
    if sorted(p.clockwise for p in after) != sorted(p.clockwise for p in parts):
        return glyph
    if fitted.coordinates.calcIntBounds() != glyph.coordinates.calcIntBounds():
        return glyph
    return fitted


def fit_sign(glyph, text, bold):
    if text == "ௐ":
        # Extend the lower curl under the arch before opening its eye.
        if glyph.endPtsOfContours != [102, 129, 153, 165, 177]:
            raise ValueError("Unexpected Tamil Om contours")
        growth = 30 / 205 if bold else 42 / 221
        for i in range(130, 166):
            x, y = glyph.coordinates[i]
            glyph.coordinates[i] = x + round(max(0, x - 406) * growth), y
        return open_details(glyph, 164, 250, 40 if bold else 51, clockwise=True)
    if text == "௶" and bold:
        # Overlap the two halves of the middle post. At this weight the
        # ends otherwise form a tiny triangular gap at their seam.
        if glyph.endPtsOfContours != [41, 47, 51]:
            raise ValueError("Unexpected Tamil debit sign contours")
        glyph.coordinates[32] = glyph.coordinates[32][0], 252
    if text in "௴௵௶௷௸௹௺":
        width, height = (156, 335) if bold else (146, 260)
        return open_details(glyph, width, height, 36, clockwise=True)
    return glyph
