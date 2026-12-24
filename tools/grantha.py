"""Small loops in Tamil Grantha letters and the க்ஷ conjunct."""

from bowls import lower_outline
from fontTools.pens.ttGlyphPen import TTGlyphPen
from outlines import continue_contour, oval, replace_contours


def draw_lower(points, flags, text, bold):
    """Set the inner proportions for ஷ, ஸ and ஹ."""
    letter = text[0]
    p, w, cx, cy = lower_outline(points, flags)
    width = max(min(w - 116, 173 if bold else 186), w * (0.411 if bold else 0.49))
    if letter == "ஹ":
        width -= 3
        dx, dy, height = 31, 5 if bold else 18, 312
    elif bold:
        width += 15
        dx, dy, height = 29, 0 if letter == "ஷ" else 20, 341
    else:
        width -= 25
        dx, dy, height = (17, 0, 309) if letter == "ஷ" else (6, 21, 341)
    width = max(width, 133)
    dx = min(dx, (w - width) / 2 - 35)
    if letter == "ஹ":
        # The curl moves with the width of the neighbouring sign.
        # Lift it away from the horizontal stroke below the two posts.
        if text in ("ஹ", "ஹ்", "ஹீ", "ஹௌ"):
            dy += 15
        elif text == "ஹா" and not bold:
            dx -= 22
            width -= 12
        elif text == "ஹெ" and bold:
            dx -= 12
            width += 12
        elif not bold and text in ("ஹெ", "ஹே", "ஹை", "ஹோ", "ஹூ"):
            dy += 12
            if text in ("ஹே", "ஹூ"):
                dx -= 16
            else:
                dx -= 12 if text == "ஹோ" else 6
                width -= 6 if text == "ஹெ" else 12
    elif text == "ஸௌ":
        width += -20 if bold else 6
        dx += 12 if bold else 24
    oval(p, cx + dx, cy + dy, width, height)
    return p.glyph()


def draw_ja(points, flags, bold, text):
    """Keep both arms of ஜ intact and open the upper and lower turns independently."""
    p = TTGlyphPen(None)
    p.moveTo(points[0])
    continue_contour(p, points, flags, 1, 54)
    p.qCurveTo(points[55], (points[76][0] - 33, points[76][1] + 13))
    continue_contour(p, points, flags, 77, 124)
    x, y = points[124]
    right, cy = points[144]
    left = points[151][0]
    w = right - left
    p.qCurveTo((x + 0.126 * w, y - 57), (right, cy + 94), points[144])
    continue_contour(p, points, flags, 145, 151)
    p.qCurveTo(*points[152:155], points[0])
    p.closePath()

    upper = max(min(w - 133, 193), w * (0.393 if bold else 0.439))
    cx = (left + right) / 2 + (24 if bold else 6)
    cy = (points[0][1] + points[147][1]) / 2 - 48
    if not bold and text == "ஜொ":
        # Move away from the narrow neck where the two arms meet.
        cx -= 8
        cy += 18
        upper -= 30
    elif not bold and text == "ஜௌ":
        cx += 12
        upper += 12
    elif bold and text == "ஜொ":
        cx -= 8
        upper -= 12
    elif bold and text == "ஜௌ":
        cy -= 22
        upper -= 6
    oval(p, cx, cy, upper + (15 if bold else 0), 309 if bold else 341, 0.464)
    left, right = points[54][0], points[45][0]
    w = right - left
    lower = max(min(w - 133, 194), w * (0.323 if bold else 0.422))
    cx = (left + right) / 2 - 16
    cy = (points[40][1] + points[49][1]) / 2 - (30 if bold else 0)
    oval(p, cx, cy, lower if bold else lower - 10, 308 if bold else 277, 0.5)
    return p.glyph()


def draw_sha(points, flags, bold, narrow=False, conjunct=False):
    """Open the space between the diagonal and the post in ஷ."""
    left, right = points[49][0], points[5][0]
    w = right - left
    shift = 28 if bold else 21
    post = shift if conjunct or not narrow else 22 if bold else 3
    for i in range(36, 41):
        x, y = points[i]
        points[i] = x + post, y - (18 if i == 36 else 0)
    for i in range(41, 47):
        x, y = points[i]
        points[i] = x, y + 24
    for i in (9, 12, 13):
        x, y = points[i]
        points[i] = x - shift, y

    if narrow and not conjunct:
        # Set the diagonal farther left as a whole. Moving just its
        # inside edge would make it disappear at small sizes.
        for i in range(8, 15):
            x, y = points[i]
            points[i] = x - (20 if i in (8, 14) else 40), y

    # Open the outer turn of the small upper loop on both sides.
    # Taper back into the diagonal and leave the right post in place.
    if narrow:
        for i, dx in enumerate((11, 23, 34, 34, 34, 23, 11), 1):
            x, y = points[i]
            points[i] = x + dx, y
        for i, dx in enumerate((10, 23, 30, 30, 30, 23, 10), 46):
            x, y = points[i]
            points[i] = x - dx, y

    p = TTGlyphPen(None)
    p.moveTo(points[0])
    continue_contour(p, points, flags, 1, 14)
    p.lineTo(points[27])
    continue_contour(p, points, flags, 28, 35)
    # Change the bar height inside the diagonal, preserving the join on the left.
    middle = (points[12][0] + points[9][0]) / 2
    p.lineTo((middle, points[35][1]))
    p.lineTo((middle, points[36][1]))
    continue_contour(p, points, flags, 36, 49)
    p.qCurveTo(*points[50:], points[0])
    p.closePath()
    width = max(min(w - 125, 187), w * (0.368 if bold else 0.414))
    cx = (left + right) / 2 - (16 if bold else 5)
    cy = (points[0][1] + points[27][1]) / 2 - 30
    if narrow:
        if conjunct:
            width = 205 if bold else 184
            cx += 17 if bold else 9
        else:
            width = 172
            cx -= 8
    elif not bold:
        width -= 10
    oval(p, cx, cy, width, 309 if bold else 341, 0.49)
    return p.glyph()


def draw_ksha_middle(points, flags, bold):
    """Open the middle of க்ஷ while preserving its crossbar."""
    p = TTGlyphPen(None)
    p.moveTo(points[0])
    continue_contour(p, points, flags, 1, 31)
    p.lineTo(points[45])
    continue_contour(p, points, flags, 46, 55)
    p.qCurveTo(points[56], points[57], points[0])
    p.closePath()
    w = points[55][0] - points[4][0]
    width = max(min(w - 121, 191), 0.353 * w)
    cx = points[4][0] + 0.501 * w
    cy = (points[0][1] + points[45][1]) / 2
    if not bold:
        cx -= 4
        width -= 7
    oval(p, cx, cy, width, 280 if bold else 310, 0.473)
    return p.glyph()


def open_u(glyph, text, bold):
    """Give the tight turn of the separate ு and ூ signs room to breathe."""
    if text not in ("ஹு", "ஹூ") and not bold:
        return
    long = text.endswith("ூ")
    start = glyph.endPtsOfContours[-2] + 1
    points = glyph.coordinates
    if len(points) - start != (74 if long else 39):
        raise ValueError(f"Unexpected u sign in {text}")
    # The opening is part of a continuous curve, not a separate contour.
    if long:
        first, last, left, right = 23, 38, 26, 32
        target, offset = (201, 10) if bold else (160, -10)
    else:
        first, last, left, right = 9, 25, 12, 19
        target, offset = (190, -10) if bold else (170, 10)
    x0, x1 = points[start + left][0], points[start + right][0]
    extra = target - (x1 - x0)
    if extra <= 0:
        return
    for j in range(first, last + 1):
        x, y = points[start + j]
        scale = max(0, min(1, (x - x0) / (x1 - x0))) - 0.5
        if bold and not long:
            y -= max(0, 40 - 10 * abs(j - 15))
        points[start + j] = round(x + offset + scale * extra), y


def fit_grantha(glyph, text, bold):
    """Work on the original sequence of base contours before refitting side signs."""
    letter = "க்ஷ" if text.startswith("க்ஷ") else text[0]
    if len(text) == 2 and text[0] in "ஜஶஷஸஹ" and text[-1] in "ுூ":
        open_u(glyph, text, bold)
    if letter not in ("ஜ", "ஷ", "ஸ", "ஹ", "க்ஷ") or text == "ஸ்ரீ":
        return
    tight = letter == "க்ஷ" and text[-1] in "ீொோௌ"
    if letter == "க்ஷ" and not (bold or tight):
        return
    first = int(text[-1] in "ெேைொோௌ")

    def segment(index, sizes):
        start = 0 if index == 0 else glyph.endPtsOfContours[index - 1] + 1
        stop = glyph.endPtsOfContours[index] + 1
        if stop - start not in sizes:
            raise ValueError(f"Unexpected base contour in {text}")
        return list(glyph.coordinates[start:stop]), glyph.flags[start:stop]

    # Splice from the end so the indices of the earlier contours stay valid.
    # Keep the original Regular turns where they have room. ஜ needs a
    # little more width to accommodate its second loop below the baseline.
    if letter == "ஜ":
        points, flags = segment(first, (155,))
        if not bold and points[144][0] - points[151][0] >= 430:
            return
        drawing = draw_ja(points, flags, bold, text)
        replace_contours(glyph, first, first + 1, drawing)
    elif letter == "க்ஷ":
        drawing = draw_ksha_middle(*segment(first + 2, (58,)), bold)
        replace_contours(glyph, first + 2, first + 3, drawing)
        # Widen the rectangular counter symmetrically. The separate ு sign
        # also has 39 points, so identify the base by its position.
        points, _ = segment(first + 1, (39,))
        width = points[24][0] - points[26][0]
        shift = round(max(0, (186 if bold else 174) - width) / 2)
        start = glyph.endPtsOfContours[first] + 1
        for i in (24, 25, 26, 27):
            x, y = points[i]
            glyph.coordinates[start + i] = x + (shift if i < 26 else -shift), y
    else:
        index = first if letter == "ஸ" else first + 1
        sizes = (105, 106) if letter == "ஸ" else (56,)
        points, flags = segment(index, sizes)
        if bold and text == "ஸீ":
            # The long i closes the top of the right-hand turn. Move its
            # inner wall outward below the join to keep the channel clear.
            for i in range(31, 40):
                x, y = points[i]
                taper = max(0, min(1, (1076 - y) / 260))
                points[i] = round(x + 30 * taper * (x - 823) / 127), y
        if not bold:
            span = points[-4][0] - points[4][0]
            if letter == "ஷ":
                upper, _ = segment(first, (53,))
                span = upper[5][0] - upper[49][0]
            if span >= 400:
                return
        drawing = draw_lower(points, flags, text, bold)
        replace_contours(glyph, index, index + 1, drawing)
    if letter in ("ஷ", "க்ஷ"):
        drawing = draw_sha(
            *segment(first, (53,)), bold, narrow=letter == "ஷ" or tight, conjunct=tight
        )
        replace_contours(glyph, first, first + 1, drawing)
