"""Generate Tamil contextual positioning without changing terminal advances."""

from functools import cache

from fontTools.otlLib import builder as otl
from fontTools.ttLib.tables import otTables as ot

# Windows Terminal rounds 7.42 px down to 7 at 9.5 pt / 96 dpi. This
# costs just over 68 design units per cell, even on multi-cell forms.
EDGE = 72
MAX_SPARE = 96
STEP = 16
TRAILING = 2
NEIGHBOURS = (7, 3, 1)
NARROW = ".,!:;'’।"
CLOSING = NARROW + '?…”")]}॥'
INSET = 240
MAX_MARKS = 4


def add_spacing(font, names):
    """Position Tamil and short punctuation groups using only XPlacement.

    Use the actual ink bounds after fitting and restoring marks. Of each
    16 units of spare width, leave two on the right. The preceding three
    letters move right by 7, 3 and 1 units and the next moves left by two.
    Spaces, digits and glyphs outside the fitted set break the chain.
    """
    gpos = font["GPOS"].table
    lookups = gpos.LookupList.Lookup
    gmap = font.getReverseGlyphMap()
    cmap = font.getBestCmap()
    cell = font["hmtx"][cmap[ord("0")]][0]
    levels = {}
    offsets = {}
    for name in names:
        glyph = font["glyf"][name]
        width = font["hmtx"][name][0]
        left = glyph.xMin - EDGE
        right = width - glyph.xMax - (width // cell) * EDGE
        if min(left, right) < 0 or left + right > MAX_SPARE:
            raise ValueError(f"Unexpected side bearings for {name}: {left}, {right}")
        levels[name] = (left + right) // STEP
        offsets[name] = right - levels[name] * TRAILING
    forms = otl.buildCoverage(list(levels), gmap)
    endings = otl.buildCoverage([cmap[ord(ch)] for ch in CLOSING], gmap)
    targets = forms.glyphs + endings.glyphs

    def add(lookup):
        lookups.append(lookup)
        return len(lookups) - 1

    @cache
    def shift(amount):
        value = otl.buildValue({"XPlacement": amount})
        return add(otl.buildLookup(otl.buildSinglePos(dict.fromkeys(targets, value), gmap)))

    def context(backtrack, current, amount, lookahead=()):
        # OpenType backtrack coverages start with the nearest preceding glyph.
        sub = ot.ChainContextPos()
        sub.Format = 3
        sub.BacktrackGlyphCount = len(backtrack)
        sub.BacktrackCoverage = backtrack
        sub.InputGlyphCount = 1
        sub.InputCoverage = [current]
        sub.LookAheadGlyphCount = len(lookahead)
        sub.LookAheadCoverage = list(lookahead)
        record = ot.PosLookupRecord()
        record.SequenceIndex = 0
        record.LookupListIndex = shift(amount)
        sub.PosCount = 1
        sub.PosLookupRecord = [record]
        return sub

    bearings = {name: otl.buildValue({"XPlacement": x}) for name, x in offsets.items() if x}
    chain = []
    if bearings:
        chain.append(add(otl.buildLookup(otl.buildSinglePos(bearings, gmap))))
    for bit in range(max(levels.values()).bit_length()):
        step = 1 << bit
        matches = [g for g, value in levels.items() if value & step]
        if not matches:
            continue
        source = otl.buildCoverage(matches, gmap)
        for distance, weight in enumerate(NEIGHBOURS):
            adjacent = [forms] * distance + [source]
            before = context([], forms, weight * step, adjacent)
            chain.append(add(otl.buildLookup([before])))
        after = context([source], forms, -TRAILING * step)
        chain.append(add(otl.buildLookup([after])))

        # A closing mark follows the last letter's right edge, including
        # its own shift. Match up to four marks (e.g. ...") as one group.
        for distance in (0, 1):
            back = [forms] * distance + [source]
            rules = [
                context([endings] * count + back, endings, -TRAILING * step)
                for count in range(MAX_MARKS)
            ]
            chain.append(add(otl.buildLookup(rules)))

    # A monospaced period has a much larger left bearing than a question
    # mark. Use the first mark to decide the inset for the entire group.
    narrow = otl.buildCoverage([cmap[ord(ch)] for ch in NARROW], gmap)
    rules = [context([forms], narrow, -INSET)]
    rules.extend(
        context([endings] * count + [narrow, forms], endings, -INSET)
        for count in range(MAX_MARKS - 1)
    )
    chain.append(add(otl.buildLookup(rules)))
    gpos.LookupList.LookupCount = len(lookups)
    # Indic shaping applies dist even when kerning is disabled for code.
    features = [f.Feature for f in gpos.FeatureList.FeatureRecord if f.FeatureTag == "dist"]
    if not features:
        raise ValueError("Missing Indic distance feature")
    for feature in features:
        feature.LookupListIndex.extend(chain)
        feature.LookupCount = len(feature.LookupListIndex)
