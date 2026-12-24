"""Vowel signs that sit to the left and right of a consonant.

Use the fitted Noto sign as a bounding box. Its width depends on the base
and the rest of the syllable. Simply scaling the whole sign makes the
smallest counters narrower than a pixel at normal terminal sizes. Instead,
let the bowls, strokes and counters respond to that width independently.
"""

from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from outlines import oval, replace_contours


def clamp(value, low, high):
    return max(low, min(value, high))


def sign_pen(points):
    """Draw from x=0, preserving the fitted position and vertical extrema."""
    xs, ys = zip(*points)
    start = min(xs)
    pen = TTGlyphPen(None)
    local = TransformPen(pen, (1, 0, 0, 1, start, 0))
    return pen, local, max(xs) - start, min(ys), max(ys)


def draw_e(points, long, bold):
    """One lower loop for ெ, ொ and ௌ. Add the upper loop for ே and ோ."""
    pen, p, w, bottom, top = sign_pen(points)
    spread = clamp((w - 480) / 490, 0, 1)
    narrow = w <= 530
    bar = 238 if bold else 142
    target = 211 + 11 * spread if bold else 202 + 40 * spread
    # The short sign needs a separate upright on the right. In the long
    # sign both bowls can use almost the full width of the arch.
    if long:
        stem = clamp(0.215 * w, 92, 232) if bold else clamp(0.146 * w, 64, 160)
        wall = max(clamp(0.86 * stem, 80, 185), (129 if bold else 113) + 12 * spread)
        right = w - (0.016 if bold else 0.022) * w
        left = clamp(right - target - 2 * wall, 0.246 * w, (0.377 if bold else 0.416) * w)
        height = 790 if bold else 710
    else:
        bold_stem = 0.199 if w >= 630 else 0.179
        stem = clamp(w * (bold_stem if bold else 0.143), 72, 210)
        wall = clamp(0.86 * stem, 80, 185)
        right = w - stem - max(34, (0.068 if bold else 0.079) * w)
        left = clamp(right - target - 2 * wall, 0.165 * w, 0.24 * w)
        height = 744 if bold else 711
        # In e.g. ணௌ the upstroke and the lower loop must share just 480 units.
        if narrow:
            left += 6
            right += 12

    radius = (right - left) / 2
    cx = (left + right) / 2
    cy = bottom + 0.508 * height
    inner = min(2 * radius - (110 if bold else 112), max(2 * radius - 2 * wall, target))
    opening = height - ((382 if long else 310) if bold else 253)
    low = bottom + 0.21 * height
    neck = left + 0.104 * (right - left)

    p.moveTo((cx - w * 0.024, bottom))
    if long:
        # Draw the upper bowl on the same continuous outer contour.
        upper = height - 17
        edge = left + (w - right) * 0.34 - (12 if narrow else 0)
        a = (w - edge) / 2
        x = (w + edge) / 2
        y = top - 0.515 * upper
        high = top - 0.197 * upper
        p.qCurveTo((w * 0.358, bottom), (0, 518), (0, 916))
        p.qCurveTo((0, 1314), (0.35 * w, top), (x - 0.03 * w, top))
        p.qCurveTo((x + a * 0.425, top), (w, top - upper * 0.268), (w, y))
        p.qCurveTo((w, y - upper * 0.238), (x + a * 0.477, top - upper), (x, top - upper))
        p.qCurveTo((x - a * 0.485, top - upper), (edge, y - upper * 0.234), (edge, y))
        p.qCurveTo((edge, y + upper * 0.19), (edge + 0.112 * (w - edge), high))
        p.qCurveTo((stem + 0.056 * w, high - 155), (stem, 1183), (stem, 916))
        p.qCurveTo((stem, 691), (stem + 0.056 * w, low + 148), (neck, low))
    else:
        stroke = min(stem, left - 11)
        p.qCurveTo((0.213 * w, bottom), (0, 504), (0, 850))
        p.qCurveTo((0, 1215), (0.297 * w, top), (0.581 * w, top))
        p.qCurveTo((w * 0.899, top), (w, 1426), (w, 1084))
        p.lineTo((w, 88))
        p.lineTo((w - stem, 88))
        p.lineTo((w - stem, 1060))
        p.qCurveTo((w - stem, 1304), (0.795 * w, top - bar), (0.556 * w, top - bar))
        p.qCurveTo((0.34 * w, top - bar), (stroke, 1191), (stroke, 838))
        p.qCurveTo((stroke, 593), (stroke + 18, low + 122), (neck, low))

    # Lower bowl, common to both forms.
    p.qCurveTo((left, cy - 0.195 * height), (left, cy))
    p.qCurveTo(
        (left, cy + 0.236 * height), (cx - 0.416 * radius, bottom + height), (cx, bottom + height)
    )
    p.qCurveTo((cx + 0.465 * radius, bottom + height), (right, cy + 0.227 * height), (right, cy))
    p.qCurveTo(
        (right, cy - 0.224 * height), (cx + 0.451 * radius, bottom), (cx - w * 0.024, bottom)
    )
    p.closePath()
    if narrow and long and bold:
        # Give the outside wall of the lower bowl of ஹோ a little more ink.
        oval(p, cx - 6, cy, inner, opening)
    elif narrow and not long:
        oval(p, cx + 9, cy - 7, 187, opening)
    else:
        oval(p, cx, cy, inner, opening)
    if long:
        if narrow:
            oval(p, x - 12, y - 22, 171, opening - 8)
        else:
            oval(p, x, y, inner - (w - right) * 0.2, opening - 8)
    return pen.glyph()


def draw_ai(points, bold):
    """Two adjacent openings in ை. The inner one rises to the crossing of the arches."""
    pen, p, w, bottom, top = sign_pen(points)
    squeeze = 1 - clamp((w - 844) / 492, 0, 1)
    bar = 224 if bold else 135
    stroke = (0.151 if bold else 0.105) * w
    stem = 0.96 * stroke
    width = (0.355 + 0.023 * squeeze) * w
    x = width / 2
    height = 764 if bold else 676
    crown = bottom + height
    mid = w * 0.58
    radius = (((0.361 if bold else 0.351) + 0.012 * squeeze) * w + 20) / 2
    left, right = mid - radius, mid + radius

    # Outer arch and the free downstroke.
    p.moveTo((x, bottom))
    p.qCurveTo((x * 0.32, bottom), (0, 265), (0, 565))
    p.qCurveTo((0, 88 + 0.745 * (top - 88)), (0.166 * w, top), (0.344 * w, top))
    p.qCurveTo((0.46 * w, top), (0.557 * w, top - 142))
    p.qCurveTo((0.643 * w, top), (0.75 * w, top))
    p.qCurveTo((0.911 * w, top), (w, 934), (w, 654))
    p.qCurveTo((w, 480), (0.966 * w, 243), (0.929 * w, bottom))
    p.lineTo((0.929 * w - stroke, bottom + 58))
    p.qCurveTo((w - stroke, 417), (w - stroke, 630))
    p.qCurveTo((w - stroke, 850), (0.84 * w, top - bar), (0.755 * w, top - bar))
    p.qCurveTo((0.691 * w, top - bar), (0.632 * w, top - bar - 100))

    # Return along the two lower bowls.
    p.qCurveTo((right, 778), (right, 439))
    p.qCurveTo((right, 196), (mid + 0.11 * w, bottom), (mid, bottom))
    p.qCurveTo((mid - 0.122 * w, bottom), (left, 169), (left, 453))
    p.qCurveTo((left, 680), (left + 0.052 * w, 949), (0.501 * w, top - bar - 82))
    p.qCurveTo((0.434 * w, top - bar), (0.339 * w, top - bar))
    p.qCurveTo((0.183 * w, top - bar), (stem, 884), (stem, crown - 77))
    p.qCurveTo((x * 0.83, crown), (x, crown))
    p.qCurveTo((width * 0.809, crown), (width, 594), (width, 409))
    p.qCurveTo((width, 188), (0.743 * width, bottom), (x, bottom))
    p.closePath()

    # The narrowest signs share a cell edge with a wide consonant such as ண.
    narrow = w < 900
    wide = w > 1260
    inner = 162 if narrow else 205 if bold or wide else 190
    dx = -11 if wide else 11
    dy = 7 if narrow or (bold and not wide) else -15
    oval(p, x + dx, bottom + height / 2 + dy, inner, 381 if bold and not narrow else 371, 0.47)
    low = bottom + (177 if bold else 127)
    high = top - bar - (145 if bold else 112)
    a = (168 if narrow else 195) / 2
    mid -= 13
    p.moveTo((mid + a, 455))
    p.qCurveTo((mid + a, 678), (mid + a * 0.52, high - 75), (mid - 0.014 * w, high))
    p.qCurveTo((mid - 0.75 * a, high - 136), (mid - a, 628), (mid - a, 452))
    p.qCurveTo((mid - a, 298), (mid - a * 0.52, low), (mid, low))
    p.qCurveTo((mid + 0.704 * a, low), (mid + a, 305), (mid + a, 455))
    p.closePath()
    return pen.glyph()


def draw_au(points, bold, independent):
    """Right side of ௌ and ஔ. Budget the gap between the two uprights first."""
    pen, p, w, bottom, top = sign_pen(points)
    squeeze = clamp((860 - w) / 285, 0, 1)
    bar = 200 if bold else 128
    stem = w * (0.142 if bold else 0.119)
    x = w * (0.489 + 0.025 * squeeze) + 30
    end = w * (0.056 if bold else 0.077)
    gap = max(81, w * (0.137 if bold else 0.156))
    arm = (w - x - end - gap) / 2
    width = x - w * (0.067 - 0.01 * squeeze) + (-2 if independent else 13 if bold else 16)
    cx = width / 2
    height = 744 if bold else 676
    crown = bottom + height
    foot = top - 24 - bar

    p.moveTo((cx, bottom))
    p.qCurveTo((cx * 0.36, bottom), (0, 195), (0, 555))
    p.qCurveTo((0, 900), (0.186 * w, top), (0.309 * w, top))
    p.qCurveTo((0.425 * w, top), (x + 0.013 * w, top - 150))
    p.lineTo((x + 0.013 * w, top - 24))
    p.lineTo((w, top - 24))
    p.lineTo((w, foot))
    p.lineTo((w - end, foot))
    p.lineTo((w - end, 88))
    p.lineTo((w - end - arm, 88))
    p.lineTo((w - end - arm, foot))
    p.lineTo((x + arm, foot))
    p.lineTo((x + arm, 88))
    p.lineTo((x, 88))
    p.lineTo((x, top - 108 - bar))
    p.qCurveTo((0.406 * w, top - bar), (0.31 * w, top - bar))
    p.qCurveTo((0.181 * w, top - bar), (stem * 0.916, 899), (stem * 0.916, crown - 77))
    p.qCurveTo((cx * 0.828, crown), (cx, crown))
    p.qCurveTo((width * 0.796, crown), (width, 593), (width, 407))
    p.qCurveTo((width, 176), (0.732 * width, bottom), (cx, bottom))
    p.closePath()
    cy = bottom + height / 2
    if independent:
        oval(p, cx + 2, cy - 16, 147, 395 if bold else 368, 0.47)
    elif bold:
        oval(p, cx + 21, cy - 17, 199, 393, 0.47)
    else:
        oval(p, cx + 34, cy + 15, 199, 393, 0.47)
    return pen.glyph()


def fit_signs(glyph, text, bold):
    """Replace only the outer signs of the shaped syllable in the pinned source."""
    if len(text) > 1 and text[-1] in "ெேைொோௌ":
        ai = text.endswith("ை")
        long = text[-1] in "ேோ"
        points = glyph.coordinates[: glyph.endPtsOfContours[0] + 1]
        if len(points) != (100 if ai else 84 if long else 69):
            raise ValueError(f"Unexpected leading sign for {text}")
        drawing = draw_ai(points, bold) if ai else draw_e(points, long, bold)
        replace_contours(glyph, 0, 1, drawing)
    if text.endswith("ௌ") or text == "ஔ":
        # Both spellings include the same two contours for U+0BD7.
        ends = glyph.endPtsOfContours
        if len(ends) < 3 or ends[-1] - ends[-2] != 12 or ends[-2] - ends[-3] != 46:
            raise ValueError(f"Unexpected au length mark for {text}")
        drawing = draw_au(glyph.coordinates[-58:], bold, text == "ஔ")
        replace_contours(glyph, len(ends) - 2, len(ends), drawing)


def trim_bar(points, start, trim):
    """Shorten the aa bar, keeping both uprights straight and parallel."""
    if trim <= 0 or len(points) - start != 10:
        raise ValueError("Unexpected aa bar")
    mid, inset = round(trim * 0.64), round(trim * 0.12)
    shifts = (trim, 0, mid - inset, mid, trim - inset)
    for i in range(start, start + 10):
        x, y = points[i]
        points[i] = x + shifts[(i - start) // 2], y


def widen_base(glyph, text, bold):
    """Recover room for the consonant and return its body for height fitting."""
    if len(text) != 2 or text[-1] not in "ெேைொோௌ":
        return
    sign = text[-1]
    # The leading sign has one or two counters. The trailing sign is
    # either the ten-point aa bar or the two contours of the au mark.
    before = 2 if sign in "ெொௌ" else 3
    after = 2 if sign == "ௌ" else 1 if sign in "ொோ" else 0
    ends, points = glyph.endPtsOfContours, glyph.coordinates
    start, stop = ends[before - 1] + 1, ends[-after - 1] + 1
    xs = [x for x, _ in points[start:stop]]
    lo, hi = min(xs), max(xs)
    width = hi - lo
    straight = text[0] in "டபர"
    target = 1000 if straight else 1056
    limit = min(int(width * 0.24), target - width)
    # Smaller shifts can disturb the counters of already dense bases.
    threshold = 1 if straight else 40
    if limit < threshold:
        return

    def spare(gap):
        room = max(0, gap - 96)
        return room if straight else round(0.8 * room)

    left = spare(lo - max(x for x, _ in points[:start]))
    right = spare(min(x for x, _ in points[stop:]) - hi) if after else 0
    trim = 0
    if sign in "ொோ":
        if len(points) - stop != 10:
            raise ValueError(f"Unexpected aa bar in {text}")
        bar = points[stop + 2][0] - points[stop][0]
        trim = max(0, min(limit - left - right, bar - (471 if bold else 430)))
        right += trim

    gain = min(limit, left + right)
    if gain < threshold:
        return
    if trim:
        trim_bar(points, stop, trim)
    left = round(gain * left / (left + right))
    for i in range(start, stop):
        x, y = points[i]
        points[i] = x - left + round((x - lo) * gain / width), y
    # The aa bar should rise with the base. Leave the au loop alone.
    return range(start, stop if sign == "ௌ" else len(points))


def balance_sides(glyph, text, bold):
    """Distribute the width of ௌ or a dense க்ஷ form between its three parts."""
    ends, points = glyph.endPtsOfContours, glyph.coordinates
    au = text.endswith("ௌ")
    start = ends[2 if text.endswith("ோ") else 1] + 1
    stop = ends[-3 if au else -2] + 1
    xs = [x for x, _ in points[start:stop]]
    left, right = min(xs), max(xs)
    xs, ys = zip(*points[stop:])
    after, edge = min(xs), max(xs)
    if text[0] in "ணனளர":
        # A projecting bar can nearly touch the length mark. Shorten only
        # that projection, keeping a lip beyond the last upright.
        for i in range(start, stop - 2):
            if points[i][0] == points[i + 1][0] == right:
                trim = min(right - points[i + 2][0] - 22, max(0, 72 - (after - right)))
                if trim > 0:
                    for j in (i, i + 1):
                        points[j] = right - trim, points[j][1]
                right -= max(0, trim)
                break
        else:
            raise ValueError(f"Unexpected projecting bar in {text}")

    # The fitted length mark can be wider than the entire consonant.
    # Redraw it, keeping its counter round and the outside edge fixed.
    if text.startswith("க்ஷ"):
        width = (645 if bold else 681) if au else (498 if bold else 506)
        gap = 86
    elif text[0] == "ன":
        width, gap = (654 if bold else 629), 72
    elif text[0] in "ளலர":
        width, gap = (654, 72) if bold else (639, 86)
    else:
        width, gap = (683 if bold else 657), 80
    if edge - after < width + (24 if au else 1):
        return
    leading = max(x for x, _ in points[:start])
    lo = left - round(max(0, left - leading - gap) * 0.68)
    hi = max(right, edge - width - gap)
    if text == "ரௌ":
        # Extend the horizontal bar by moving the post and the tail.
        # Uniform scaling would make the two uprights too heavy.
        if stop - start != 12:
            raise ValueError("Unexpected ர contour in ரௌ")
        for i in (0, 1, 2, 3, 8, 9, 10, 11):
            x, y = points[start + i]
            points[start + i] = x + round((hi - right) * (0.8 if i < 2 else 1)), y
    else:
        for i in range(start, stop):
            x, y = points[i]
            points[i] = round(lo + (x - left) * (hi - lo) / (right - left)), y
    if au:
        drawing = draw_au([(edge - width, min(ys)), (edge, max(ys))], bold, False)
        replace_contours(glyph, len(ends) - 2, len(ends), drawing)
    else:
        trim_bar(points, stop, edge - after - width)


def fit_split_vowel(glyph, text, bold):
    """Finish the consonant once its signs and neighbouring gaps are known."""
    if text[-1] not in "ொோௌ":
        return
    au = text.endswith("ௌ")
    if au or text.startswith("க்ஷ"):
        balance_sides(glyph, text, bold)
    if text[0] not in "மழஶ" or (not bold and (not au or text[0] == "ஶ")):
        return
    # The small arch on the right of ம, ழ and ஶ can fill in between
    # two signs. Adjust the opening without moving either outer stem.
    contour = 4 if text.endswith("ோ") else 3
    ends, points = glyph.endPtsOfContours, glyph.coordinates
    start, stop = ends[contour - 1] + 1, ends[contour] + 1
    if stop - start != (15 if text[0] == "ஶ" else 16):
        raise ValueError(f"Unexpected inner arch in {text}")
    xs = [x for x, _ in points[start:stop]]
    width = max(xs) - min(xs)
    if text[0] == "ஶ":
        target, dx = width + 42, 0
    else:
        target, dx = ((170 if bold else 153), -4) if au else (194, -15)
    if width < target:
        center = (max(xs) + min(xs)) / 2
        for i in range(start, stop):
            x, y = points[i]
            points[i] = round(center + dx + (x - center) * target / width), y
