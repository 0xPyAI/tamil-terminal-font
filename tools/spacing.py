"""Generate Tamil contextual positioning without changing terminal advances."""

from fontTools.otlLib import builder as otl
from fontTools.ttLib.tables import otTables as ot

STEP = 40
DEPTH = 40


def add_spacing(font, levels):
    """Close excess space inside runs of Tamil forms.

    For each distance, test the bits of the unused width at that distance.
    Multiple placement lookups can contribute to the same glyph. A glyph
    outside the fitted set interrupts the chain. Digits, including Tamil
    numerals, stay aligned with their terminal columns.
    """
    gpos = font["GPOS"].table
    lookups = gpos.LookupList.Lookup
    gmap = font.getReverseGlyphMap()
    any_form = otl.buildCoverage(list(levels), gmap)

    def add(lookup):
        lookups.append(lookup)
        return len(lookups) - 1

    adjustments = []
    for bit in range(max(levels.values()).bit_length()):
        step = 1 << bit
        matches = [g for g, value in levels.items() if value & step]
        if not matches:
            continue
        placement = otl.buildValue({"XPlacement": -step * STEP})
        single = otl.buildSinglePos(dict.fromkeys(levels, placement), gmap)
        index = add(otl.buildLookup(single))
        adjustments.append((otl.buildCoverage(matches, gmap), index))

    chain = []
    for distance in range(1, DEPTH + 1):
        for coverage, index in adjustments:
            context = ot.ChainContextPos()
            context.Format = 3
            context.BacktrackGlyphCount = distance
            context.BacktrackCoverage = [any_form] * (distance - 1) + [coverage]
            context.InputGlyphCount = 1
            context.InputCoverage = [any_form]
            context.LookAheadGlyphCount = 0
            context.LookAheadCoverage = []
            record = ot.PosLookupRecord()
            record.SequenceIndex = 0
            record.LookupListIndex = index
            context.PosCount = 1
            context.PosLookupRecord = [record]
            chain.append(add(otl.buildLookup([context])))
    gpos.LookupList.LookupCount = len(lookups)
    # Indic shaping applies dist even when kerning is disabled for code.
    features = [f.Feature for f in gpos.FeatureList.FeatureRecord if f.FeatureTag == "dist"]
    if not features:
        raise ValueError("Missing Indic distance feature")
    for feature in features:
        feature.LookupListIndex.extend(chain)
        feature.LookupCount = len(feature.LookupListIndex)
