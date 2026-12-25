"""Fit the Tamil pulli and anusvara without widening a terminal cluster."""

from compact import ORIGIN
from fontTools.otlLib import builder as otl
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen

# In the 2048-unit em, the letter body typically reaches 1212 and the
# pulli begins above 1400. Keep the small anusvara ring in that upper band.
RING_WIDTH = 304
RING_HEIGHT = 340
RING_BOTTOM = 1410


def fit_pulli(glyph, mark):
    """Keep Noto's placement but restore the uncompressed dot for this weight."""
    start = 0
    dots = 0
    for end in glyph.endPtsOfContours:
        xs, ys = zip(*glyph.coordinates[start : end + 1])
        if min(ys) > 1300:
            if glyph.flags[start : end + 1] != mark.flags:
                raise ValueError("Unexpected Tamil pulli contour")
            shift = round((min(xs) + max(xs) - mark.xMin - mark.xMax) / 2)
            for i, (x, y) in enumerate(mark.coordinates, start):
                glyph.coordinates[i] = (x + shift, y)
            dots += 1
        start = end + 1
    if dots != 1:
        raise ValueError("Expected one pulli above the consonant")


def fit_anusvara(font, ligatures, cell):
    """Give the ring zero advance and draw a dedicated form for இஂ."""
    cmap = font.getBestCmap()
    glyf, hmtx = font["glyf"], font["hmtx"]
    mark_name = cmap[0x0B82]
    mark = glyf[mark_name]
    sx = RING_WIDTH / (mark.xMax - mark.xMin)
    sy = RING_HEIGHT / (mark.yMax - mark.yMin)
    # With no anchor, fall back to the centre of the preceding cell.
    left = -(cell + RING_WIDTH) // 2
    for i, (x, y) in enumerate(mark.coordinates):
        mark.coordinates[i] = (
            left + round((x - mark.xMin) * sx),
            RING_BOTTOM + round((y - mark.yMin) * sy),
        )
    mark.recalcBounds(glyf)
    hmtx[mark_name] = (0, mark.xMin)

    # Only இ has a full-width arch across the space needed by the ring.
    # Lower the arch in this combination, preserving the original descender.
    base_name = cmap[ord("இ")]
    base = glyf[base_name]
    scale = (1300 - base.yMin) / (base.yMax - base.yMin)
    pen = TTGlyphPen(None)
    base.draw(TransformPen(pen, (1, 0, 0, scale, 0, base.yMin * (1 - scale))), glyf)
    mark.draw(TransformPen(pen, (1, 0, 0, 1, cell, 0)), glyf)
    glyph = pen.glyph()
    glyph.recalcBounds(glyf)
    name = "ttm_0B87_0B82"
    glyf[name] = glyph
    hmtx[name] = (cell, glyph.xMin)
    ligatures[(base_name, mark_name)] = name
    return name


def ring_position(glyph, width, preferred, shifts=None, origin=0):
    """Select the open side of a vowel loop, or use the original anchor."""
    upper = [
        x + (shifts[i] if shifts else 0)
        for i, (x, y) in enumerate(glyph.coordinates)
        if y > RING_BOTTOM - 90
    ]
    if not upper:
        return preferred
    left, right = min(upper) - origin, width - max(upper)
    # Require a little space on both sides even at the narrow loop in ரீ.
    if max(left, right) < RING_WIDTH + 16:
        raise ValueError("No room for the Tamil anusvara")
    if left > right:
        return min(preferred, origin + round(left / 2))
    return max(preferred, width - round(right / 2))


def position_anusvara(font, texts, cell):
    """Extend Noto's above-base anchors to the new fitted vowel forms."""
    gpos = font["GPOS"].table
    name = font.getBestCmap()[0x0B82]
    above = {
        index
        for record in gpos.FeatureList.FeatureRecord
        if record.FeatureTag == "abvm"
        for index in record.Feature.LookupListIndex
    }
    updated = False
    for index, lookup in enumerate(gpos.LookupList.Lookup):
        if lookup.LookupType != 4:
            continue
        for pos, sub in enumerate(lookup.SubTable):
            if sub.MarkCoverage.glyphs != [name]:
                continue
            sub.MarkArray.MarkRecord[0].MarkAnchor.XCoordinate = -cell // 2
            if index not in above:
                continue
            anchors = {
                base: rec.BaseAnchor[0].XCoordinate
                for base, rec in zip(sub.BaseCoverage.glyphs, sub.BaseArray.BaseRecord, strict=True)
            }
            for base, text in texts.items():
                if not "அ" <= text[0] <= "ஹ" or text == "இ":
                    continue
                width = font["hmtx"][base][0]
                preferred = anchors.get(base, width // 2)
                anchors[base] = ring_position(font["glyf"][base], width, preferred)
            lookup.SubTable[pos] = otl.buildMarkBasePosSubtable(
                {name: (0, otl.buildAnchor(-cell // 2, 0))},
                {base: {0: otl.buildAnchor(x, 0)} for base, x in anchors.items()},
                font.getReverseGlyphMap(),
            )
            updated = True
    if not updated:
        raise ValueError("Missing Tamil above-base mark lookup")


def ring_masters(glyph, width, preferred, level, wide, narrow):
    # Where the sign has an arch, centre the ring in the available space
    # in each drawing. The smallest space occurs in the wide டு and டூ.
    if any(y > RING_BOTTOM - 90 for _, y in glyph.coordinates):
        # A preceding letter may move into the leading inset. Centre the
        # ring from the drawing's origin, particularly on டு and டூ.
        return [
            ring_position(glyph, width, width // 2, shifts, origin)
            for shifts, origin in ((None, level * ORIGIN), (wide, 0), (narrow, 0))
        ]

    # With no arch, the source anchor refers to the original wide ink.
    # Preserve its relative position on the consonant as that ink narrows.
    def span(shifts):
        xs = [p[0] + dx for p, dx in zip(glyph.coordinates, shifts, strict=True)]
        return min(xs), max(xs)

    left, right = span(wide)
    t = (preferred - left) / (right - left)
    default = round(glyph.xMin + t * (glyph.xMax - glyph.xMin))
    left, right = span(narrow)
    return default, preferred, round(left + t * (right - left))


def vary_anusvara(font, compact, device):
    """Keep the ring in the space above the base as the vowel arch moves."""
    ring = font.getBestCmap()[0x0B82]
    for lookup in font["GPOS"].table.LookupList.Lookup:
        if lookup.LookupType != 4:
            continue
        for sub in lookup.SubTable:
            if sub.MarkCoverage.glyphs != [ring]:
                continue
            bases = zip(sub.BaseCoverage.glyphs, sub.BaseArray.BaseRecord, strict=True)
            for name, record in bases:
                if name not in compact:
                    continue
                glyph = font["glyf"][name]
                width = font["hmtx"][name][0]
                anchor = record.BaseAnchor[0]
                x, x0, x100 = ring_masters(glyph, width, anchor.XCoordinate, *compact[name])
                adjustment = device(x0 - x, x100 - x) if x0 != x or x100 != x else None
                record.BaseAnchor[0] = otl.buildAnchor(x, anchor.YCoordinate, deviceX=adjustment)
