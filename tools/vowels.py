"""Open the loops in the long i sign, independent vowels and aytham."""

from typing import NamedTuple

from fontTools.pens.ttGlyphPen import TTGlyphPen
from outlines import continue_contour, oval, replace_contours


class Loop(NamedTuple):
    width: int
    height: int
    top: int
    inner_width: int
    inner_height: int
    dx: int
    dy: int


# Each pair is Regular, Bold in the 2,048-unit em. Lift the smaller loop
# clear of the neighbouring arch on crowded bases such as ணீ and வீ.
COMPACT = (Loop(412, 463, 1808, 236, 253, -20, 17), Loop(432, 423, 1824, 174, 205, -5, 7))
NORMAL = (Loop(444, 495, 1768, 238, 271, -20, -18), Loop(488, 503, 1768, 234, 243, -15, -23))
LOW = (Loop(405, 482, 1037, 215, 270, 0, 0), Loop(450, 515, 1055, 201, 225, 0, 0))


def draw_counter(pen, loop, cx, cy):
    """Wind the inner curve opposite to the outer stroke."""
    a, b = loop.inner_width / 2, loop.inner_height / 2
    cx += 0.02 * loop.width + loop.dx
    cy += loop.dy
    pen.moveTo((cx + a, cy))
    pen.qCurveTo((cx + a, cy + b * 0.55), (cx + a * 0.635, cy + b), (cx, cy + b))
    pen.qCurveTo((cx - a * 0.585, cy + b), (cx - a, cy + b * 0.5), (cx - a, cy))
    pen.qCurveTo((cx - a, cy - b * 0.58), (cx - a * 0.553, cy - b), (cx, cy - b))
    pen.qCurveTo((cx + a * 0.63, cy - b), (cx + a, cy - b * 0.55), (cx + a, cy))
    pen.closePath()


def draw_hook(points, low, bold):
    """Keep the join to Noto's stem. The loop on டீ sits inside the base."""
    # The source's side and top joins share the first 30 points. Points
    # 3 and 9 are the right and left extrema of the original upper loop.
    old_width = points[3][0] - points[9][0] if not low else 395
    loop = (LOW if low else COMPACT if old_width < 335 else NORMAL)[bold]
    w, h, top = loop.width, loop.height, loop.top
    right = max(x for x, _ in points) + (28 if low else 0)
    left, bottom = right - w, top - h
    cx, cy = right - w / 2, top - h / 2

    # Interpolate the stem and the space between it and the loop using
    # the fitted width. Above the base leave room on the left for U+0B82.
    ratio = min(1, max(0, (old_width - 180) / 260))
    stem = 90 + 75 * ratio if bold else 72 + 49 * ratio
    gap = 42 + 48 * ratio if bold else 58 + 43 * ratio
    outer = max(325, left - gap - stem)
    if low:
        outer = max(outer, 389 if bold else 360)
    inner = outer + stem
    bend = cy - h / 4 if low else 1480 - 126 * ratio

    pen = TTGlyphPen(None)
    pen.moveTo((cx - w * 0.125, top))
    pen.qCurveTo((cx + w * 0.19, top), (right, top - h * 0.277), (right, cy))
    pen.qCurveTo((right, cy - h * 0.28), (cx + w * 0.293, bottom), (cx + w * 0.025, bottom))
    pen.qCurveTo((left + w * 0.304, bottom), (left, cy - h * 0.25), (left, cy))
    pen.qCurveTo((left, cy + h * 0.096), (left + 0.046 * w, top - h * 0.31))
    pen.qCurveTo((inner, cy + 0.068 * h), (inner, bend))
    if low:
        # Meet the bottom bar of ட.
        pen.qCurveTo((inner, bend * 0.54 + points[38][1] * 0.46), points[38])
        pen.lineTo(points[39])
        pen.qCurveTo((outer, points[39][1] * 0.6 + bend * 0.4), (outer, bend))
    elif len(points) == 48:
        # Meet a vertical stem from the side, preserving its curved joint.
        pen.qCurveTo((inner, bend - 48), (points[34][0], points[34][1] + 142), *points[35:38])
        pen.lineTo(points[38])
        pen.qCurveTo(*points[39:42], (points[42][0] - 19, 1263), (outer, bend - 68), (outer, bend))
    else:
        # Meet the top bar or arch at the original pair of endpoints.
        y, z = points[35][1], points[36][1]
        pen.qCurveTo(
            (inner, bend - 0.24 * (bend - y)),
            (points[34][0], bend - 0.44 * (bend - y)),
            points[35],
        )
        pen.lineTo(points[36])
        pen.qCurveTo(
            (points[37][0], z + 0.28 * (bend - z)), (outer, z + 0.68 * (bend - z)), (outer, bend)
        )
    pen.qCurveTo((outer, top - h * 0.357), (cx - w * 0.581, top), (cx - w * 0.125, top))
    pen.closePath()
    draw_counter(pen, loop, cx, cy)
    return pen.glyph()


def fit_long_i(glyph, text, bold):
    """Replace just the sign, wherever it occurs in the contour order."""
    low = text == "டீ"
    matches = []
    start = 0
    for i, end in enumerate(glyph.endPtsOfContours):
        points = glyph.coordinates[start : end + 1]
        if len(points) in (44, 48) and (low or max(y for _, y in points) > 1500):
            matches.append((i, points))
        start = end + 1
    if len(matches) != 1:
        raise ValueError(f"Unexpected long i contour for {text}")
    i, points = matches[0]
    replace_contours(glyph, i, i + 1, draw_hook(points, low, bold))


def widen_under_hook(glyph, text, bold):
    """Recover room under the long-i overhang, keeping its loop round."""
    # டீ sits inside its base. The diagonal of ஷ and the tall return
    # of Bold ஸ need their existing clearance from the hook.
    if text in ("டீ", "ஷீ", "க்ஷீ") or (bold and text == "ஸீ"):
        return
    points = glyph.coordinates
    xs = [x for x, y in points if y < 1350]
    left, right = min(xs), max(xs)
    overhang = max(x for x, _ in points) - right
    if not 0 < overhang < 110:
        raise ValueError(f"Unexpected long-i overhang in {text}")
    fraction = 0.8
    if text == "ணீ" or (text == "ஹீ" and not bold):
        fraction = 1
    elif bold and text in ("னீ", "ஹீ"):
        fraction = 0.5
    # Spread the entire bottom of ணீ to the width of ண. Displace the
    # joining stroke progressively less as it curves up into the loop.
    for i, (x, y) in enumerate(points):
        taper = max(0, min(1, (1350 - y) / 150))
        if text == "ணீ" and i <= glyph.endPtsOfContours[3]:
            taper = 1
        points[i] = x + round((x - left) * overhang / (right - left) * taper * fraction), y


def draw_o(points, flags, au, bold):
    """Open the left bowl while preserving the outer arch and the join below."""
    # The first contour is shared. In ஔ it occupies only half of a cell.
    # Points 84 and 97 are the outer arch's extrema, 80 and 72 the bowl's.
    points = list(points)
    left, bottom, top = points[84][0], points[80][1], points[72][1]
    width = 274 if au else 425 if bold else 418
    right, cx = left + width, left + width / 2
    gap = (17 if bold else 40) if au else 50
    # Make room by moving the adjacent hook, tapering the adjustment to
    # zero where it meets the tail. Keep the arch's right edge fixed.
    hook, edge = points[28][0], points[97][0]
    shift = right + gap - hook
    for i in range(46):
        x, y = points[i]
        taper = max(0, min(1, (y + 20) / 250))
        points[i] = x + shift * taper * (edge - x) / (edge - hook), y

    pen = TTGlyphPen(None)
    pen.moveTo(points[0])
    continue_contour(pen, points, flags, 1, 47)
    join = left + (0.282 if bold else 0.26) * width
    pen.qCurveTo(points[48], points[49], (join + 19, 931), (join, top - 51))
    pen.qCurveTo((left + 0.374 * width, top), (cx + 0.037 * width, top))
    pen.qCurveTo((right - 0.19 * width, top), (right, 718), (right, 546))
    pen.qCurveTo((right, 349), (cx + 0.287 * width, bottom), (cx, bottom))
    pen.qCurveTo((left + 0.18 * width, bottom), (left, 337), points[84])
    continue_contour(pen, points, flags, 85, 97)
    pen.qCurveTo(*points[98:102], points[0])
    pen.closePath()
    cy = (bottom + top) / 2
    if au:
        oval(pen, cx + (21 if bold else 25), cy - 13, 143, 312, 0.48)
    else:
        oval(pen, cx, cy, 192 if bold else 209, 369 if bold else 412, 0.48)
    return pen.glyph()


def draw_long_o_tail(points, flags, bold):
    """The extra counter below the baseline distinguishes ஓ from ஒ."""
    left, right = points[47][0] - 16, points[4][0] + 17
    cx, top = points[0]
    cx -= 4
    pen = TTGlyphPen(None)
    pen.moveTo((cx, top))
    pen.qCurveTo((cx + 0.34 * (right - cx), top), (right, 20), (right, -132))
    pen.qCurveTo((right, -208), (right - 31, points[25][1] + 9))
    # The return to the body and the bottom edge stay on the original path.
    continue_contour(pen, points, flags, 27, 41)
    pen.qCurveTo((left + 0.316 * (right - left), -429), (left, -321), (left, -145))
    pen.qCurveTo((left, 12), (left + 0.297 * (right - left), top), (cx, top))
    pen.closePath()
    oval(pen, cx + 4, -150 if bold else -170, 184 if bold else 205, 273 if bold else 302, 0.51)
    return pen.glyph()


def fit_o(glyph, text, bold):
    if glyph.endPtsOfContours[:2] != [101, 152 if text == "ஓ" else 131]:
        raise ValueError(f"Unexpected independent vowel contours for {text}")
    if text == "ஓ":
        tail = draw_long_o_tail(glyph.coordinates[102:], glyph.flags[102:], bold)
        replace_contours(glyph, 1, 2, tail)
    body = draw_o(glyph.coordinates[:102], glyph.flags[:102], text == "ஔ", bold)
    replace_contours(glyph, 0, 1, body)


class Curl(NamedTuple):
    """Landmarks on the first contour of the pinned Noto Tamil outlines."""

    size: int
    join: int
    right: int
    bottom: int
    left: int
    last_on_curve: int


CURLS = {
    "அ": Curl(84, 36, 57, 62, 66, 83),
    "ஆ": Curl(84, 36, 57, 62, 66, 83),
    "இ": Curl(148, 100, 122, 126, 130, 145),
    "உ": Curl(68, 36, 57, 60, 64, 64),
    "ஊ": Curl(70, 38, 59, 62, 66, 66),
    "ஐ": Curl(142, 40, 60, 63, 67, 138),
}


def open_crossing(points, bold):
    """Give both lower loops of இ room while keeping the centre of the arch fixed."""
    width, height, shift = (39, 35, 34) if bold else (16.5, 3.75, 24)
    for i in range(65, 90):
        x, y = points[i]
        factor = min(1, abs(i - 77) / 3)
        dx = width * factor * (1 if i < 77 else -1) * max(0, 1 - abs(y + 99) / 340)
        dy = height * factor * min(1, max(-1, (y + 86) / 180))
        points[i] = x + dx, y + dy
    for start, sign in ((23, 1), (141, -1)):
        for i in range(start, start + 5):
            x, y = points[i]
            points[i] = x + sign * shift * max(0, 1 - abs(y + 130) / 255), y


def draw_curl(points, flags, text, bold):
    """Separate the small counter from the return stroke of the upper curl."""
    curl = CURLS[text]
    right, left, bottom = curl.right, curl.left, curl.bottom
    x0 = points[left][0]
    x1, y1 = points[right]
    width = x1 - x0
    top = points[0 if text in "உஊ" else left + 4][1]
    if text == "இ":
        open_crossing(points, bold)
    if text == "ஆ":
        # The top stroke otherwise disappears into the right side of the bowl.
        if bold:
            x1 += 10
            for i in range(right, bottom):
                x, y = points[i]
                points[i] = x + 10 * min(1, (bottom - i) / 2), y
        else:
            for i in range(bottom + 1, left + 4):
                x, y = points[i]
                points[i] = x - 32 * min(1, (i - bottom) / 3, (left + 4 - i) / 3), y

    pen = TTGlyphPen(None)
    pen.moveTo(points[0])
    continue_contour(pen, points, flags, 1, curl.join)
    x, y = points[curl.join]
    pen.qCurveTo((x + 0.126 * width, y - 57), (x1, y1 + 94), points[right])
    continue_contour(pen, points, flags, right + 1, curl.last_on_curve)
    if curl.last_on_curve < curl.size - 1:
        pen.qCurveTo(*points[curl.last_on_curve + 1 :], points[0])
    pen.closePath()

    cx, cy = (x0 + x1) / 2, (top + points[bottom][1]) / 2
    if text == "ஆ":
        if bold:
            oval(pen, cx + 27, cy - 52, 163, 336, 0.464)
        else:
            oval(pen, cx + 23, cy - 19, 155, 361, 0.464)
    elif text == "உ":
        oval(
            pen, cx if bold else cx + 10, cy if bold else cy - 23, 193, 309 if bold else 375, 0.464
        )
    elif text == "ஊ":
        # Leave ink between the upper curl and the descending arch.
        if bold:
            oval(pen, cx + 24, cy - 52, 143, 309, 0.464)
        else:
            oval(pen, cx + 24, cy - 19, 136, 334, 0.464)
    else:
        oval(pen, cx, cy - 23, 193, 343 if bold and text != "ஐ" else 375, 0.464)
    return pen.glyph()


def draw_long_u_bowl(points, flags, bold):
    """Keep the right-hand curl of ஊ clear of the two adjacent stems."""
    pen = TTGlyphPen(None)
    pen.moveTo(points[0])
    continue_contour(pen, points, flags, 1, 15)
    pen.qCurveTo(*points[16:19], (points[19][0], 827))
    pen.qCurveTo(points[37], points[38])
    for i in range(39, 43):
        x, y = points[i]
        points[i] = x + (-6 if bold else 10), y
    pen.qCurveTo(*points[39:42])
    pen.qCurveTo(*points[42:44], points[0])
    pen.closePath()
    if bold:
        oval(pen, 664, 650, 134, 263, 0.473)
    else:
        oval(pen, 672, 631, 144, 290, 0.473)
    return pen.glyph()


def fit_independent_vowel(glyph, text, bold):
    """Refit the base before drawing the right-hand mark of ஔ."""
    ends = glyph.endPtsOfContours
    if text in ("ஒ", "ஓ", "ஔ"):
        fit_o(glyph, text, bold)
    elif text == "ஃ" and bold:
        # Expand only the three counters, centred in their original rings.
        if ends != [15, 27, 43, 55, 71, 83]:
            raise ValueError("Unexpected aytham contours")
        for index in (1, 3, 5):
            start, stop = ends[index - 1] + 1, ends[index] + 1
            xs = [x for x, _ in glyph.coordinates[start:stop]]
            cx = (min(xs) + max(xs)) / 2
            for i in range(start, stop):
                x, y = glyph.coordinates[i]
                glyph.coordinates[i] = round(cx + 1.57 * (x - cx)), y
    elif text in CURLS and (bold or text != "ஐ"):
        size = CURLS[text].size
        if ends[0] + 1 != size or (text == "ஊ" and ends != [69, 113, 125]):
            raise ValueError(f"Unexpected upper curl for {text}")
        if text == "ஊ":
            right = draw_long_u_bowl(list(glyph.coordinates[70:114]), glyph.flags[70:114], bold)
            replace_contours(glyph, 1, 2, right)
        body = draw_curl(list(glyph.coordinates[:size]), glyph.flags[:size], text, bold)
        replace_contours(glyph, 0, 1, body)
