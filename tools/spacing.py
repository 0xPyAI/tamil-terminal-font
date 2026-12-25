"""Generate Tamil contextual positioning without changing terminal advances."""

from functools import cache

import fontTools.subset  # noqa: F401 - registers subset_lookups on OpenType tables
from compact import BALANCED, COMPACT, EXTRA, ORIGIN, REGIONS, TAG, excess, reduction
from fontTools.otlLib import builder as otl
from fontTools.ttLib.tables import otTables as ot
from fontTools.varLib.builder import buildVarDevTable
from fontTools.varLib.varStore import OnlineVarStoreBuilder
from marks import vary_anusvara

# Windows Terminal rounds 7.42 px down to 7 at 9.5 pt / 96 dpi. This
# costs just over 68 design units per cell, even on multi-cell forms.
EDGE = 72
# Only the trailing edge has to absorb the loss from rounding each cell.
# Dense drawings can use up to 52 units of the initial bearing.
MIN_LEFT = 20
MAX_SPARE = 96
STEP = 16
TRAILING = 3
NEIGHBOURS = (10, 5, 2)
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
        # The static spacing uses the wide master. Distribute the extra
        # space freed by narrower drawings separately below.
        level = compact[name][0] if name in compact else 0
        inset, origin = reduction(level) // 2, level * ORIGIN
        left = glyph.xMin - inset - origin
        right = width - glyph.xMax - inset + origin - (width // cell) * EDGE
        spare = max(0, left - EDGE) + right
        if left < (EDGE if level else MIN_LEFT) or right < 0 or spare > MAX_SPARE:
            raise ValueError(f"Unexpected side bearings for {name}: {left}, {right}")
        levels[name] = spare // STEP
        offsets[name] = right
    forms = otl.buildCoverage(list(levels), gmap)
    endings = otl.buildCoverage([cmap[ord(ch)] for ch in CLOSING], gmap)
    openings = otl.buildCoverage([cmap[ord(ch)] for ch in OPENING], gmap)
    targets = forms.glyphs + endings.glyphs + openings.glyphs
    store = OnlineVarStoreBuilder([TAG])
    store.setSupports(REGIONS)

    def device(wide, narrow):
        return buildVarDevTable(store.storeDeltas([wide, narrow]))

    def add(lookup):
        lookups.append(lookup)
        return len(lookups) - 1

    @cache
    def shift(amount):
        if isinstance(amount, tuple):
            default, narrow = amount
            adjustment = {"XPlacement": default, "XPlaDevice": device(-default, narrow - default)}
        else:
            adjustment = {"XPlacement": amount}
        value = otl.buildValue(adjustment)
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

    def slices(amounts):
        # A glyph can contribute to several binary places. This needs
        # only four sets of rules for up to fifteen compactness levels.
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

    def previous(step, source, weights):
        # Let prior letters use more of the spare space at a word ending.
        # The corrections for an interior source add to the first rule.
        for distance, (ending, interior) in enumerate(weights):
            adjacent = [forms] * distance + [source]
            apply(context([], forms, (step * ending[0], step * ending[1]), adjacent))
            if interior != ending:
                correction = (step * (interior[0] - ending[0]), step * (interior[1] - ending[1]))
                apply(context([], forms, correction, [*adjacent, forms]))

    # Each pair gives the displacement at the default and compact masters.
    # All variable displacements vanish at the wide endpoint.
    strengths = {name: data[0] for name, data in compact.items()}
    for step, source in slices(strengths):

        def offset(default, narrow, scale=step):
            return (scale * default, scale * narrow)

        # Keep the last letter's right edge fixed even if the terminal
        # shapes a following period in a separate run.
        end = BALANCED // 2 - ORIGIN
        apply(context([], source, offset(end, COMPACT // 2)))
        apply(context([], source, offset(-end, 6 - COMPACT // 2), [forms]))
        apply(context([], source, offset(0, 4 - 6), [forms, forms]))
        previous(step, source, (((35, 34), (31, 21)), ((24, 15), (19, 10)), ((9, 5), (9, 5))))

        # A following letter may only move left if it isn't the last one.
        apply(context([source], forms, offset(-8, -17), [forms]))
        apply(context([forms, source], forms, offset(-4, -8), [forms]))
        for distance, weight in enumerate((18, 6)):
            adjacent = [forms] * distance + [source]
            dx = offset(weight, weight)
            apply(*(context([], openings, dx, [openings] * n + adjacent) for n in range(MAX_MARKS)))

    # At the default, taper the neighbours' movement above level eight.
    # Otherwise several short bars in a row would push an initial letter
    # too far from its cell. Restore the extra inset only at a word end.
    for step, source in slices({name: excess(level) for name, level in strengths.items()}):
        end = step * EXTRA // 2
        apply(context([], source, (end, 0)))
        apply(context([], source, (-end, 0), [forms]))
        previous(step, source, (((-1, 0), (-29, 0)), ((-16, 0), (-19, 0)), ((-9, 0), (-9, 0))))

    vary_anusvara(font, compact, device)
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
