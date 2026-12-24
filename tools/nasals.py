"""Refit the repeated bowls in ண and ன without moving their stems or tails."""

from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from outlines import continue_contour, oval, replace_contours


def bold_bearings(width, dx, text):
    """Give the short and tall openings the same correction in a tight row."""
    if text in ("ண", "ண்", "ணீ"):
        return width + 8, dx
    if text in ("ன", "ன்", "ணே"):
        return width + 8, dx + 10
    return width, dx


def first_counter(pen, x, y, pitch, bold, text):
    """Round counter inside the short first bowl."""
    if pitch < 310:
        width, height, dx = 136, 355 if bold else 391, 26
    elif pitch < 390:
        width, height, dx = 178, 351 if bold else 342, 18
    else:
        width = max(194, pitch * (0.408 if bold else 0.486))
        height = 351 if bold else 342
        if pitch > 470:
            height = 344 if bold else 391
        dx = 9 if bold else -9
    dy = -19 if bold and pitch >= 310 else 16
    if bold:
        width, dx = bold_bearings(width, dx, text)
        if text in ("ண", "ண்"):
            dy += 17
    else:
        if text in ("ன", "ன்", "னொ"):
            width -= 10
            dx -= 7
            height += 32 if text != "னொ" else 0
        if text == "னெ":
            width -= 10
            dy += 12
    oval(pen, x + dx, y + dy, width, height, 0.485)


def tall_counters(pen, count, pitch, bottom, shoulder, bold, text):
    """Cut equally spaced teardrops, keeping the divider between them intact."""
    # Width and bearing must change together. At small pitches a shift of
    # one counter towards its neighbour can join both openings on screen.
    if pitch < 281:
        width, dx = (135 if bold else 146), 25
    elif pitch < 315:
        width, dx = (168, 17) if bold else (156, -9)
    elif pitch < 390:
        width, dx = (179, 0) if bold else (168, -17 if pitch < 346 else 0)
    else:
        width, dx = max(190, pitch * (0.345 if bold else 0.424)), 0
    if bold:
        width, dx = bold_bearings(width, dx, text)
    if text == "ணீ":
        # Keep the thin walls on either side of the two tall openings
        # equally visible when the base expands under the hook.
        width += 6 if bold else -6
        dx -= 9 if bold else 4
    if not bold:
        if text in ("ன", "ன்", "ணே"):
            width += 12
        elif text == "னீ":
            width -= 8
            dx += 12
        elif text == "னா":
            dx += 10
        elif text == "ணா":
            dx -= 6
            width -= 14
    height = 549 if pitch < 390 else 571 if pitch <= 465 else 646
    dy = 13 if pitch < 390 else 16 if bold else -19
    low = bottom + (172 if bold else 137)
    high = shoulder - (195 if bold else 188)
    middle = (low + high) / 2
    a = width / 2

    def y(value):
        return middle + dy + (value - middle) * height / (high - low)

    for i in range(1, count):
        x = (i + 0.499) * pitch + dx
        pen.moveTo((x + a, y(454)))
        pen.qCurveTo((x + a, y(653)), (x + a * 0.49, y(high - 80)), (x, y(high)))
        pen.qCurveTo((x - a * 0.62, y(high - 118)), (x - a, y(628)), (x - a, y(450)))
        pen.qCurveTo((x - a, y(320)), (x - a * 0.5, y(low)), (x, y(low)))
        pen.qCurveTo((x + a * 0.572, y(low)), (x + a, y(330)), (x + a, y(454)))
        pen.closePath()


def draw_nasal(points, flags, count, bold, text):
    # Keep the source section between the two sides of the final arch.
    # For ு and ூ that section includes the entire descending stroke.
    join = 54 if count == 3 else 29
    end = join + 16 if len(points) in (140, 94) else 115 if count == 3 else 87
    origin = points[4][0]
    points = [(x - origin, y) for x, y in points]
    pitch = points[join - 13][0] / count
    bottom, top = points[0][1], points[8][1]
    pen = TTGlyphPen(None)
    p = TransformPen(pen, (1, 0, 0, 1, origin, 0))

    first = 0.502 * pitch
    p.moveTo((first, bottom))
    p.qCurveTo((0.202 * pitch, bottom), (0, 297), (0, 568))
    p.qCurveTo((0, 841), (0.395 * pitch, top), points[8])
    if count == 3:
        p.qCurveTo((1.194 * pitch, top), (1.497 * pitch, points[join][1]))
        p.qCurveTo((1.766 * pitch, top), points[32])
    p.qCurveTo(((count - 0.748) * pitch, top), points[join])
    continue_contour(p, points, flags, join + 1, end)

    # Return from right to left along the tall bowls. Give more of the
    # available width to the strokes in the most compressed drawings.
    shoulder = top - (201 if bold else 135)
    narrow = max(0, min(1, (430 - pitch) / 162))
    gap = (0.128 if bold else 0.174) - narrow * (0.09 if bold else 0.113)
    inset = 8 if pitch < 281 else 0
    for i in range(count - 1, 0, -1):
        left = (i + gap / 2) * pitch + inset
        right = (i + 1 - gap / 2) * pitch + inset if i < count - 1 else count * pitch + inset / 2
        cx = (left + right) / 2
        p.qCurveTo((right, 692), (right, 457))
        p.qCurveTo((right, 251), (cx + 0.236 * pitch, bottom), (cx, bottom))
        p.qCurveTo((cx - 0.269 * pitch, bottom), (left, 242), (left, 450))
        p.qCurveTo((left, 650), (left + 0.139 * pitch, 886), ((i + 0.284) * pitch, shoulder - 92))
        p.qCurveTo(((i + 0.136) * pitch, shoulder), (i * pitch, shoulder))
        if i > 1:
            p.qCurveTo(((i - 0.157) * pitch, shoulder), ((i - 0.281) * pitch, shoulder - 82))

    stem = (0.31 if bold else 0.243) * pitch
    height = 718 if bold else 672
    right = pitch * (1 - gap / 2) + inset
    p.qCurveTo((0.546 * pitch, shoulder), (stem, 829), (stem, bottom + height - 67))
    p.qCurveTo((0.418 * pitch, bottom + height), (first + 0.013 * pitch, bottom + height))
    p.qCurveTo((0.791 * pitch + inset, bottom + height), (right, 557), (right, 410))
    p.qCurveTo((right, 224), (0.733 * pitch + inset, bottom), (first, bottom))
    p.closePath()
    first_counter(p, first, bottom + height / 2, pitch, bold, text)
    tall_counters(p, count, pitch, bottom, shoulder, bold, text)
    return pen.glyph()


def fit_nasal(glyph, text, bold):
    """Find the base contour independently of the order of the vowel signs."""
    if text[0] not in "ணன":
        return
    count = 3 if text[0] == "ண" else 2
    sizes = (140, 185) if count == 3 else (94, 137)
    start = 0
    for index, end in enumerate(glyph.endPtsOfContours):
        if end - start + 1 in sizes:
            points = glyph.coordinates[start : end + 1]
            # Wider Regular drawings already have room for Noto's open bowls.
            right = 41 if count == 3 else 16
            if not bold and points[right][0] - points[4][0] >= 500 * count:
                return
            flags = glyph.flags[start : end + 1]
            drawing = draw_nasal(points, flags, count, bold, text)
            replace_contours(glyph, index, index + 1, drawing)
            return
        start = end + 1
    raise ValueError(f"Unexpected nasal contour for {text}")
