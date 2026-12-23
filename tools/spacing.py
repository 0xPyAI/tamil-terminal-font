"""Generate Tamil contextual positioning without changing terminal advances."""

from functools import cache

from fontTools.otlLib import builder as otl
from fontTools.ttLib.tables import otTables as ot

STEP = 40
# Centre the form, then bring its neighbours closer on either side.
# Each 40-unit step moves the next three letters by 20, 8 and 3 units.
HALF = STEP // 2
NEIGHBOURS = (HALF, 8, 3)
CLOSING = ".,?!:;'”’…\")]}"


def add_spacing(font, levels):
    """Position Tamil and short punctuation groups using only XPlacement.

    Each level is one STEP of spare width. For each set bit, apply a shift
    weighted by distance. The weights decrease so the ink of adjacent forms
    cannot collide as the shift wears off. A space, digit or other glyph
    outside the fitted set breaks the chain.
    """
    gpos = font["GPOS"].table
    lookups = gpos.LookupList.Lookup
    gmap = font.getReverseGlyphMap()
    cmap = font.getBestCmap()
    # The worst case is a closing mark after a run of the narrowest
    # syllables. Keep every placement within half a cell of its origin.
    cell = font["hmtx"][cmap[ord("0")]][0]
    limit = (cell // 2) // (HALF + sum(NEIGHBOURS))
    levels = {name: min(value, limit) for name, value in levels.items()}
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

    bearings = {
        name: otl.buildValue({"XPlacement": level * HALF})
        for name, level in levels.items()
        if level
    }
    chain = [add(otl.buildLookup(otl.buildSinglePos(bearings, gmap)))]
    for bit in range(max(levels.values()).bit_length()):
        step = 1 << bit
        matches = [g for g, value in levels.items() if value & step]
        if not matches:
            continue
        source = otl.buildCoverage(matches, gmap)
        for distance, weight in enumerate(NEIGHBOURS):
            adjacent = [forms] * distance + [source]
            before = context([], forms, weight * step, adjacent)
            after = context(adjacent, forms, -weight * step)
            chain.extend([add(otl.buildLookup([before])), add(otl.buildLookup([after]))])

        # A closing mark follows the last letter's right edge, including
        # its own shift. Match up to four marks (e.g. ...") as one group.
        for distance, weight in enumerate((HALF, *NEIGHBOURS)):
            back = [forms] * distance + [source]
            rules = [
                context([endings] * count + back, endings, -weight * step) for count in range(4)
            ]
            chain.append(add(otl.buildLookup(rules)))

    gpos.LookupList.LookupCount = len(lookups)
    # Indic shaping applies dist even when kerning is disabled for code.
    features = [f.Feature for f in gpos.FeatureList.FeatureRecord if f.FeatureTag == "dist"]
    if not features:
        raise ValueError("Missing Indic distance feature")
    for feature in features:
        feature.LookupListIndex.extend(chain)
        feature.LookupCount = len(feature.LookupListIndex)
