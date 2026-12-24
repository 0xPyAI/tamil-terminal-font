"""Open the small bowls shared by several Tamil letters and numerals."""

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import flagOnCurve
from outlines import continue_contour, oval, replace_contours


def widen_upper(points, text, bold):
    """Separate the posts above the crossing stroke in க, ச and த."""
    # In the pinned drawings the last 17 points describe the turn out of
    # the lower bowl, the top bar and the return down the right post.
    inner = points[-14][0] - points[-13][0]
    if inner <= 0 or points[-10][1] < 1100:
        raise ValueError(f"Unexpected upper bar for {text}")
    bias = 0
    if bold:
        target, extension = (184, 26) if inner <= 120 else (196, 12)
    elif text == "௯":
        target, extension = 207, 51
    elif inner < 120:
        target, extension = 172, 38
        bias = 14
    else:
        target, extension = 204, 38
    if inner >= target:
        return

    def shift(index, dx, dy=0):
        x, y = points[index]
        points[index] = x + dx, y + dy

    # Extend the outside first to keep both posts visible. Stop short
    # of the left edge and taper the right post into the original curve.
    wing = min(extension, points[-11][0] - points[4][0] - 32)
    for i in (-11, -10):
        shift(i, -wing)
    for i in (-7, -6, -5):
        shift(i, round(0.48 * extension))
    shift(-4, round(0.24 * extension))

    extra = target - inner
    left = min(extra // 2 + bias, points[-13][0] - points[-11][0] - (55 if bold else 43))
    right = min(extra - left, points[-7][0] - points[-14][0] - (57 if bold else 43))
    shift(-17, round(0.6 * right))
    shift(-16, right)
    shift(-15, right)
    shift(-14, right, 24 if bold else 0)
    shift(-13, -left, 24 if bold else 0)
    shift(-12, -left)


def draw_nine(points, flags, bold):
    """Redraw the right loop in ௯ independently of the two stacked bowls."""
    pen = TTGlyphPen(None)
    pen.moveTo(points[0])
    continue_contour(pen, points, flags, 1, 31)
    pen.qCurveTo(points[32], (points[45][0] + 9, points[45][1]))
    continue_contour(pen, points, flags, 46, 57)
    pen.qCurveTo(*points[58:], points[0])
    pen.closePath()
    cx = (points[4][0] + points[57][0]) / 2 + 16
    cy = points[57][1] + 22
    oval(pen, cx, cy, 171 if bold else 155, 338 if bold else 361, 0.485)
    return pen.glyph()


def lower_outline(points, flags):
    """Trace the arch into the common left curl, leaving its counter to the caller."""
    # The last 29 points have the same structure in both Tamil and Grantha
    # letters. In ஞ the join is partway along a quadratic curve.
    left, right = points[4][0], points[-4][0]
    bottom, top = points[0][1], points[-7][1]
    width = right - left
    join = len(points) - 29
    end = max(i for i in range(join + 1) if flags[i] & flagOnCurve)
    pen = TTGlyphPen(None)
    pen.moveTo(points[0])
    continue_contour(pen, points, flags, 1, end)
    pen.qCurveTo(*points[end + 1 : join + 3], (points[join + 3][0], top - 54))
    pen.qCurveTo((left + 0.42 * width, top), points[-7])
    pen.qCurveTo(*points[-6:-3])
    pen.qCurveTo(*points[-3:], points[0])
    pen.closePath()
    return pen, width, (left + right) / 2, (bottom + top) / 2


def draw_lower(points, flags, bold, text):
    pen, span, cx, cy = lower_outline(points, flags)
    if bold:
        width = min(span - 124, 205)
        dx, dy, height = (22, 3, 332) if span < 404 else (10, 3, 300)
    else:
        width = min(span - 118, 172 if span < 380 else 188)
        if span < 350:
            dx, dy, height = 22, 3, 300
        else:
            dx, dy, height = 10, 22 if span < 380 else -25, 363
    dx = min(dx, (span - width) / 2 - 44)
    if text == "லொ" and not bold:
        # Keep the outer wall of the loop visible as the base widens.
        dx -= 8
    if text == "ளௌ":
        # Separate the curl from the foot of the post on the right.
        dx -= 5
        dy += 12 if bold else 24
    oval(pen, cx + dx, cy + dy, width, height, 0.485)
    return pen.glyph()


def open_descender(glyph):
    """Open the long horizontal loop below the baseline in Bold து, றூ, etc."""
    # The compressed descender has only 102 units of white space in து.
    # Take a little ink from each bar, keeping the joins, the baseline
    # and the bottom of the stroke fixed. Use the same map for every
    # point so the separate right stem still meets the top bar.
    for i, (x, y) in enumerate(glyph.coordinates):
        if -429 < y < 0:
            if y >= -163:
                shift = -y / 163
            elif y <= -275:
                shift = -(429 + y) / 154
            else:
                shift = (y + 219) / 56
            glyph.coordinates[i] = x, round(y + 26 * shift)


def fit_bowls(glyph, text, bold):
    """Find the base after the side signs have been replaced."""
    if bold and text[0] in "ஞணதநனறல" and text[1:] in ("ு", "ூ"):
        open_descender(glyph)
    if text.startswith("க்ஷ") or text in ("கு", "து", "தூ"):
        return
    stacked = text[0] in "கசத௧௪௬௯௲"
    if not stacked and text[0] not in "ஞவலள":
        return
    if text == "௯":
        if glyph.endPtsOfContours != [38, 98]:
            raise ValueError("Unexpected Tamil nine contours")
        drawing = draw_nine(glyph.coordinates[39:], glyph.flags[39:], bold)
        replace_contours(glyph, 1, 2, drawing)

    sizes = (39, 63, 83) if stacked else (46, 58, 81, 82)
    start = 0
    for index, end in enumerate(glyph.endPtsOfContours):
        if end - start + 1 in sizes:
            points = list(glyph.coordinates[start : end + 1])
            if stacked:
                widen_upper(points, text, bold)
                for i, point in enumerate(points, start):
                    glyph.coordinates[i] = point
            elif points[-4][0] - points[4][0] < (520 if bold else 431):
                drawing = draw_lower(points, glyph.flags[start : end + 1], bold, text)
                replace_contours(glyph, index, index + 1, drawing)
            return
        start = end + 1
    raise ValueError(f"Unexpected bowl contours for {text}")
