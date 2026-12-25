"""Balance a consonant against its vowel signs inside a fixed terminal advance.

The cell count changes discontinuously between e.g. க, கி and கீ. Use the
space inside each drawing to keep the consonant recognisable across forms.
Keep the right edge for rounding, punctuation and attachment to the next cell.
"""

from fontTools.misc.arrayTools import calcBounds
from outlines import replace_contours
from signs import draw_ai, draw_e

# Amount to take from the initial bearing, desired base width, minimum sign
# width, maximum transfer from the sign and its clearance, minimum clearance.
# A sign that shares its cells with an aa bar or au loop needs a smaller bowl.
LEADING = {
    "ெ": (36, 1092, 905, 78, 92),
    "ே": (36, 1092, 842, 86, 92),
    "ை": (36, 1078, 945, 224, 92),
    "ொ": (36, 955, 548, 133, 90),
    "ோ": (42, 990, 511, 118, 90),
    "ௌ": (42, 849, 529, 80, 73),
}


def leading_fit(text, bold):
    """Leave more room for multiple bowls, less for a straight open bar."""
    sign = text[-1]
    margin, target, minimum, limit, gap = LEADING[sign]
    if text[0] in "படர":
        target -= 32
    elif text.startswith("க்ஷ"):
        target = 2224
    elif text[0] in "ணனளஷஸஹ" and sign in "ைொோௌ":
        target += 72

    # At small sizes the two counters of ai and the projecting bars next
    # to au are sensitive to which part of the drawing moves by a pixel.
    extra = 72 if sign in "ைொோ" else 32
    if text in ("ணே", "ஜோ", "ஞோ", "னோ"):
        margin, extra = 42, 0
    elif text in ("ளை", "னை", "வொ", "லொ"):
        margin = 46
    elif text in ("ஷை", "ஹை"):
        margin = 28
    elif text == "ஸௌ" or (text == "ணை" and bold):
        margin, extra = 16, 0
    elif text in ("ளௌ", "ஹௌ"):
        margin, extra = 46, -38 if text == "ளௌ" else 0
    elif text == "க்ஷௌ":
        margin, extra = 16, 72
    elif text == "ஷௌ":
        margin, extra = (42 if bold else 36), 0
    elif text in ("ணௌ", "னௌ"):
        margin, extra = 0, 0
    return margin, target + extra, minimum, limit + extra, gap


def fit_leading(glyph, text, bold):
    """Reclaim excess sign clearance first, then redraw the left sign to fit."""
    sign = text[-1]
    before = 2 if sign in "ெொௌ" else 3
    after = 2 if sign == "ௌ" else 1 if sign in "ொோ" else 0
    ends, points = glyph.endPtsOfContours, glyph.coordinates
    start, stop = ends[before - 1] + 1, ends[-after - 1] + 1
    left, bottom, right, top = calcBounds(points[:start])
    lo, _, hi, _ = calcBounds(points[start:stop])
    width = hi - lo
    margin, target, minimum, limit, gap = leading_fit(text, bold)
    spare = max(0, lo - right - gap)
    gain = min(limit, target - width - margin, right - left - minimum + spare)
    if gain < 22:  # Avoid small adjustments to a tightly fitted loop.
        gain = 0

    # Move straight stems intact. The upper bar of ர projects beyond its
    # right stem and its tail needs to follow only part of the movement.
    center = (lo + hi) / 2
    if text[0] == "ர" and text != "ரௌ":
        if stop - start != 12:
            raise ValueError(f"Unexpected ர contour in {text}")
        a, _, b, _ = calcBounds(points[start + 2 : start + 7])
        center = (a + b) / 2
    for i in range(start, stop):
        x, y = points[i]
        if text[0] == "ர" and i < start + 2:
            fraction = 0.70
        elif text[0] in "படர":
            fraction = int(x < center)
        else:
            fraction = (hi - x) / width
        points[i] = round(x - (margin + gain) * fraction), y

    if not gain:
        for i in range(start):
            x, y = points[i]
            points[i] = x - margin, y
        return
    box = [(left - margin, bottom), (right - margin - max(0, gain - spare), top)]
    drawing = draw_ai(box, bold) if sign == "ை" else draw_e(box, sign in "ேோ", bold)
    replace_contours(glyph, 0, before, drawing)


def fit_short_i(glyph, text):
    """Give the short-i arch room without stretching the base to its stem."""
    if not text.endswith("ி") or text in ("டி", "ரி", "பி"):
        return
    points, ends = glyph.coordinates, glyph.endPtsOfContours
    start, stop = (0, ends[0] + 1) if text == "லி" else (ends[-2] + 1, len(points))
    left, _, right, _ = calcBounds(points[:start] + points[stop:])
    _, _, end, top = calcBounds(points[start:stop])
    if not 30 <= stop - start <= 36 or top < 1700:
        raise ValueError(f"Unexpected short-i arch in {text}")
    width = right - left
    # Stop when the projection is long enough or the base approaches
    # one cell. Protect the two consonants of the ligature separately.
    shift = round(min(530 - (end - right), (width - 1100) * 0.62, width * 0.128))
    if text == "க்ஷி":
        shift = 128
    if shift <= 0:
        return
    for i, (x, y) in enumerate(points):
        fraction = (x - left) / width
        if start <= i < stop:
            # The first and last curves of the arch meet over the base.
            # Fade the change to zero at the two sides of the right post.
            k = i - start
            if 5 <= k <= 12:
                fraction = 0
            elif k < 5:
                fraction = 0.45 * (5 - k) / 5
            elif k <= 17:
                fraction = 0.45 * (k - 12) / 5
            elif i >= stop - 3:
                fraction = 0.45 + (stop - i) * 0.09
            elif y > 1400:
                fraction *= 0.93
        points[i] = round(x - shift * fraction), y


def fit_aa(glyph, text, bold):
    """Share excess length between the base and the ten-point aa bar."""
    points = glyph.coordinates
    stop = glyph.endPtsOfContours[-2] + 1
    if len(points) - stop != 10:
        raise ValueError(f"Unexpected aa bar in {text}")
    lo, _, hi, _ = calcBounds(points[:stop])
    left, _, right, _ = calcBounds(points[stop:])
    width = hi - lo
    if width > 1100:
        change = min(round((width - 1100) * 0.57), max(0, 775 - (right - left)))
        if (bold and text in ("ணா", "ளா")) or (not bold and text == "னா"):
            change = round(0.7 * change)
    elif text[0] in "பச":
        change = max(-65, width - 1090)
    else:
        return
    if not change:
        return
    margin = max(0, min(44, (width - 1100) // 4))
    gain = change + margin + min(0, left - hi - 175)
    for i, (x, y) in enumerate(points):
        if i < stop:
            fraction = int(x > 600) if text[0] == "ப" else (x - lo) / width
            shift = margin + change * fraction
        else:
            # Move both walls of each stem together.
            shift = gain * (1, 0, 0.48, 0.48, 1)[(i - stop) // 2]
        points[i] = round(x - shift), y


def single_fit(text, bold):
    """Growth and left/right emphasis for single-cell counters and hooks."""
    if text in ("ண", "ண்", "ணீ"):
        # Keep the three bowls at the same overall width under the hook.
        return (52, 0.5) if bold else (36, 0.2 if text == "ணீ" else 0.3)
    if bold:
        if text in ("ஆ", "எ", "ஏ", "ஓ", "ஷ", "ஷ்", "ஸ", "ஸ்", "ழீ"):
            return 52, 0.4
        if text == "மீ":
            return 52, 1.55
    else:
        if text == "ஊ":
            return 32, 0.7
        if text in ("ஞ", "ஞ்"):
            return 52, 1.55
        if text == "ஞீ":
            return 52, 0.4
    return 52, 1


def fit_proportions(glyph, text, cells, bold):
    if cells == 1 and text[0] not in "டபர":
        growth, emphasis = single_fit(text, bold)
        width = glyph.xMax - glyph.xMin
        for i, (x, y) in enumerate(glyph.coordinates):
            if text.endswith("்") and y >= 1300:
                fraction = 0.5
            else:
                t = (glyph.xMax - x) / width
                fraction = t * emphasis / (1 + t * (emphasis - 1))
            glyph.coordinates[i] = round(x - growth * fraction), y
    elif text[-1] in LEADING:
        fit_leading(glyph, text, bold)
    elif len(text) == 2 and text.endswith("ா"):
        fit_aa(glyph, text, bold)
    elif text.endswith("ி"):
        fit_short_i(glyph, text)
