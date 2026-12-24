"""Draw the long i sign at terminal sizes without compressing its opening."""

from typing import NamedTuple

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates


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
            matches.append((i, start, end + 1, points))
        start = end + 1
    if len(matches) != 1:
        raise ValueError(f"Unexpected long i contour for {text}")
    i, start, stop, points = matches[0]
    sign = draw_hook(points, low, bold)
    shift = len(sign.coordinates) - len(points)
    glyph.coordinates = GlyphCoordinates(
        [*glyph.coordinates[:start], *sign.coordinates, *glyph.coordinates[stop:]]
    )
    glyph.flags = glyph.flags[:start] + sign.flags + glyph.flags[stop:]
    glyph.endPtsOfContours = [
        *glyph.endPtsOfContours[:i],
        *(end + start for end in sign.endPtsOfContours),
        *(end + shift for end in glyph.endPtsOfContours[i + 1 :]),
    ]
    glyph.numberOfContours = len(glyph.endPtsOfContours)
