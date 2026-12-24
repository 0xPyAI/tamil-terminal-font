"""Generate Tamil contextual positioning without changing terminal advances."""

from functools import cache

import fontTools.subset  # noqa: F401 - registers subset_lookups on OpenType tables
from compact import REGION, TAG, UNIT
from fontTools.otlLib import builder as otl
from fontTools.ttLib.tables import otTables as ot
from fontTools.varLib.builder import buildVarDevTable
from fontTools.varLib.varStore import OnlineVarStoreBuilder
from marks import vary_anusvara

# Windows Terminal rounds 7.42 px down to 7 at 9.5 pt / 96 dpi. This
# costs just over 68 design units per cell, even on multi-cell forms.
EDGE = 72
MAX_SPARE = 96
STEP = 16
TRAILING = 3
NEIGHBOURS = (10, 5, 2)
COMPACT_NEIGHBOURS = (UNIT // 3, UNIT // 6, UNIT // 12)
OPENING = "([{‘“‹"
CLOSING = ".,!:;'’।?…”\")]}॥›"
MARK_GAP = 120
MAX_MARKS = 4


def add_spacing(font, names, compact):
    """Position Tamil and short punctuation groups using only XPlacement.

    Measure the ink after fitting and restoring marks. At a word boundary
    leave only the rounding allowance on the right. Inside the word share
    the spare width with neighbours, using separate deltas for the axis.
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
        offsets[name] = right
    forms = otl.buildCoverage(list(levels), gmap)
    endings = otl.buildCoverage([cmap[ord(ch)] for ch in CLOSING], gmap)
    openings = otl.buildCoverage([cmap[ord(ch)] for ch in OPENING], gmap)
    targets = forms.glyphs + endings.glyphs + openings.glyphs
    store = OnlineVarStoreBuilder([TAG])
    store.setSupports([REGION])

    def device(delta):
        return buildVarDevTable(store.storeDeltas([delta]))

    def add(lookup):
        lookups.append(lookup)
        return len(lookups) - 1

    @cache
    def shift(amount, variable):
        adjustment = (
            {"XPlacement": 0, "XPlaDevice": device(amount)} if variable else {"XPlacement": amount}
        )
        value = otl.buildValue(adjustment)
        return add(otl.buildLookup(otl.buildSinglePos(dict.fromkeys(targets, value), gmap)))

    def context(backtrack, current, amount, lookahead=(), *, variable=False):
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
        record.LookupListIndex = shift(amount, variable)
        sub.PosCount = 1
        sub.PosLookupRecord = [record]
        return sub

    def slices(amounts):
        # A glyph can contribute to several binary places. This needs
        # only three sets of rules for the seven compactness levels.
        for bit in range(max(amounts.values()).bit_length()):
            step = 1 << bit
            matches = [g for g, value in amounts.items() if value & step]
            if matches:
                yield step, otl.buildCoverage(matches, gmap)

    bearings = {name: otl.buildValue({"XPlacement": x}) for name, x in offsets.items() if x}
    chain = []
    if bearings:
        chain.append(add(otl.buildLookup(otl.buildSinglePos(bearings, gmap))))

    def apply(*rules):
        chain.append(add(otl.buildLookup(list(rules))))

    for step, source in slices(levels):
        for distance, weight in enumerate(NEIGHBOURS):
            adjacent = [forms] * distance + [source]
            apply(context([], forms, weight * step, adjacent))
        # Leave some space after an interior source. Its two immediate
        # neighbours share the change, except at the end of a word.
        dx = -TRAILING * step
        apply(context([], forms, dx, [source, forms]))
        apply(context([], source, dx, [forms]))
        apply(context([source], forms, dx, [forms]))

    def punctuation(group, closing):
        # The period has a larger bearing than the question mark. Measure
        # the side facing the word, then move the entire group in unison.
        shifts = {}
        for name in group.glyphs:
            glyph = font["glyf"][name]
            gap = glyph.xMin if closing else cell - glyph.xMax
            inset = min(cell // 4, (gap - MARK_GAP) // STEP * STEP)
            if inset > 0:
                shifts.setdefault(inset, []).append(name)
        rules = []
        for inset, members in shifts.items():
            nearest = otl.buildCoverage(members, gmap)
            adjacent = [forms]
            for count in range(MAX_MARKS):
                current = group if count else nearest
                if closing:
                    rules.append(context(adjacent, current, -inset))
                else:
                    rules.append(context([], current, inset, adjacent))
                adjacent = [current, *adjacent]
        apply(*rules)

    punctuation(endings, True)
    punctuation(openings, False)

    # A narrower glyph frees equal space on both sides. Move its nearest
    # neighbours towards it, less than half of the reduction on each side.
    for step, source in slices(compact):
        for distance, weight in enumerate(COMPACT_NEIGHBOURS):
            adjacent = [forms] * distance + [source]
            apply(context([], forms, weight * step, adjacent, variable=True))
            apply(context(adjacent, forms, -weight * step, variable=True))
        # Account for the extra room next to the first or last two forms.
        # Keep each group within half a cell of its original position.
        for distance, weight in enumerate((UNIT // 4, UNIT // 8)):
            adjacent = [forms] * distance + [source]
            dx = weight * step
            apply(
                *(
                    context([endings] * n + adjacent, endings, -dx, variable=True)
                    for n in range(MAX_MARKS)
                )
            )
            apply(
                *(
                    context([], openings, dx, [openings] * n + adjacent, variable=True)
                    for n in range(MAX_MARKS)
                )
            )

    approach = {name: level * COMPACT_NEIGHBOURS[0] for name, level in compact.items()}
    vary_anusvara(font, approach, device)
    gdef = font["GDEF"].table
    gdef.Version = 0x00010003
    gdef.VarStore = store.finish()
    gpos.LookupList.LookupCount = len(lookups)
    # Indic shaping applies dist even when kerning is disabled for code.
    features = [f.Feature for f in gpos.FeatureList.FeatureRecord if f.FeatureTag == "dist"]
    if not features:
        raise ValueError("Missing Indic distance feature")
    for feature in features:
        feature.LookupListIndex.extend(chain)
        feature.LookupCount = len(feature.LookupListIndex)

    # DirectWrite resolves a mark against the base position at the time of
    # attachment. Run abvm after dist, including the variable adjustments.
    # Use FontTools to remap both feature and contextual lookup indices.
    above = {
        index
        for record in gpos.FeatureList.FeatureRecord
        if record.FeatureTag == "abvm"
        for index in record.Feature.LookupListIndex
    }
    font["GPOS"].subset_lookups(sorted(range(len(lookups)), key=above.__contains__))
