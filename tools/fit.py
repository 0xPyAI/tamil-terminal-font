"""Fit complete Tamil forms to the terminal grid. Called by build.py."""

import json
import sys
import unicodedata
from functools import cache
from io import BytesIO
from pathlib import Path

import uharfbuzz as hb
from bowls import fit_bowls
from compact import COMPACT, LEVELS, ORIGIN, reduction
from details import fit_sign
from fontTools import subset
from fontTools.otlLib import builder as otl
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen, RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.ttLib.tables import otTables as ot
from fontTools.varLib.instancer import instantiateVariableFont
from grantha import fit_grantha
from marks import fit_anusvara, fit_pulli, position_anusvara
from nasals import fit_nasal
from proportions import fit_proportions, fit_short_i
from signs import fit_signs, fit_split_vowel, widen_base
from spacing import EDGE, MAX_SPARE
from vowels import fit_independent_vowel, fit_long_i, widen_under_hook

SRC, CASCADIA, OUT, SPACING = (Path(a) for a in sys.argv[1:5])
WEIGHT = int(sys.argv[5])
WIDTH = 62.5
NORMAL_WIDTH = 100
COMPACT_WIDTH = 74
DANDAS = (0x0964, 0x0965)
# Keep U+200D with the system shaper. DirectWrite can add an unwanted
# dotted circle when a Tamil run ends with an explicit zero-width joiner.
INVISIBLE = (0x200B, 0x200C)
primary = TTFont(CASCADIA)
UPEM = primary["head"].unitsPerEm
CELL = primary["hmtx"][primary.getBestCmap()[ord("0")]][0]
var = TTFont(SRC)
var_order = var.getGlyphOrder()
var_face = hb.Face(SRC.read_bytes())
SOURCE_SCALE = UPEM / var["head"].unitsPerEm

# Use 600 Tamil source units per terminal cell.
# Lift the baseline slightly and compress only the part below it to keep
# the deepest strokes inside Cascadia's line box at fractional display scales.
SCALE = CELL / 600
LIFT = 88
BOTTOM = 432
DESCENT_SCALE = (BOTTOM + LIFT) / 323
RESERVE = 24
MAX_WEIGHT = 760

# Positions in the normal-width Noto drawing where we can lengthen a
# horizontal stroke without widening a stem or the loop of a vowel sign.
# The two guides in டி keep the loop centred on the lengthened base.
GUIDES = {
    "பு": (360,),
    "டி": (250, 750),
    "சு": (600,),
    "ரி": (265,),
    "யு": (575,),
    "பூ": (445,),
}


def extend(x, y, text, extra):
    if not extra:
        return x
    # The diagonal tail of ரி moves with its right stem.
    if text == "ரி" and y < 0:
        return x + extra
    guides = GUIDES[text]
    return x + extra * sum(x > guide for guide in guides) / len(guides)


def map_y(y):
    return LIFT + y * (SCALE if y >= 0 else DESCENT_SCALE)


def cell_count(text):
    """In the fitted set only long i and pulli share the preceding cell."""
    return sum(ch not in "\u0bc0\u0bcd" for ch in text)


def shape(face, text):
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(face, buffer)
    return zip(buffer.glyph_infos, buffer.glyph_positions, strict=True)


@cache
def design(weight, width):
    axes = {"wght": weight, "wdth": width}
    face = hb.Font(var_face)
    face.set_variations(axes)
    return face, var.getGlyphSet(location=axes)


def outline(name, text, weight, width):
    """Draw one syllable including the original mark placement and reordering."""
    face, glyphs = design(weight, width)
    if text is None:
        parts = [(name, 0, 0)]
        advance = glyphs[name].width
    else:
        parts = []
        advance = 0
        for info, pos in shape(face, text):
            parts.append((var_order[info.codepoint], advance + pos.x_offset, pos.y_offset))
            advance += pos.x_advance
    recording = RecordingPen()
    for part, x, y in parts:
        pen = DecomposingRecordingPen(glyphs)
        glyphs[part].draw(pen)
        pen.replay(TransformPen(recording, (1, 0, 0, 1, x, y)))
    extra = 0
    if text in GUIDES and width == NORMAL_WIDTH:
        extra = round(max(0, (2 * CELL - RESERVE) / SCALE - advance))
        recording.value = [
            (op, tuple(None if p is None else (extend(*p, text, extra), p[1]) for p in points))
            for op, points in recording.value
        ]
        advance += extra
    bounds = BoundsPen(None)
    recording.replay(bounds)
    return recording, advance, bounds.bounds, len(parts), extra


def design_width(text, cells):
    """Use Noto's wider drawings when a condensed syllable underfills its cells."""
    if not text or not cells or text.isdecimal():
        return WIDTH

    def measure(width):
        face, _ = design(WEIGHT, width)
        return sum(pos.x_advance for _, pos in shape(face, text))

    target = cells * CELL / SCALE
    narrow = measure(WIDTH)
    if (target - narrow) * SCALE <= RESERVE:
        return WIDTH
    normal = measure(NORMAL_WIDTH)
    if normal <= narrow:
        return WIDTH
    # Allow for rounding when reshaping the entire syllable at the new width.
    fraction = min(1, (target - 5 - narrow) / (normal - narrow))
    return round(WIDTH + (NORMAL_WIDTH - WIDTH) * fraction, 1)


def fitted_width(natural, bounds, components, advance, room):
    """Preserve the unscaled design until the ink would exceed its cells."""
    left, _, right, _ = bounds
    scale = min(SCALE, room / (right - left))
    return min(scale, advance / natural) if components > 1 else scale


def balance_strokes(rec, name, text, width, bounds, sx):
    """Take x and y from compatible Noto drawings at different weights.

    Compression needs stronger vertical stems but the same or slightly lighter
    crossbars. Wider forms need lighter stems. Keep the fitted ink bounds so
    the change of weight cannot move a letter into its neighbour.
    """
    # Keep these joined curves from the same drawing. Combining weights can
    # close the top of ஸீ or join the two parts of Bold ஞு.
    if text == "ஸீ" or (text == "ஞு" and WEIGHT == 700):
        return rec
    ratio = sx / SCALE
    wide = (width - WIDTH) / (NORMAL_WIDTH - WIDTH)
    stretch = max(0, ratio - 1)
    compression = max(0, 1 - ratio)
    # Calibrated against the vertical stems of க and த in the two weights.
    width_cost, stretch_cost, bar_cost = (40, 280, 36) if WEIGHT == 400 else (160, 550, 160)
    xweight = WEIGHT - round((wide * width_cost + stretch * stretch_cost) / 5) * 5
    yweight = WEIGHT - round(compression * bar_cost / 5) * 5
    if ratio >= 0.96 and xweight != WEIGHT:
        horizontal, _, other, _, _ = outline(name, text, xweight, width)
    else:
        horizontal, other = rec, bounds
    vertical, *_ = outline(name, text, yweight, width)
    factor = (bounds[2] - bounds[0]) / (other[2] - other[0])

    def combine(p, q):
        if p is None and q is None:
            return None
        return bounds[0] + (p[0] - other[0]) * factor, q[1]

    result = RecordingPen()
    for (op, xs), (other_op, ys) in zip(horizontal.value, vertical.value, strict=True):
        if op != other_op:
            raise ValueError(f"Incompatible weight drawings for {text}")
        result.value.append((op, tuple(combine(p, q) for p, q in zip(xs, ys, strict=True))))
    return result


def narrow_drawing(text, glyph, shrink):
    """Refit the strokes to the new width before interpolating the masters."""
    width = glyph.xMax - glyph.xMin
    if text == "ஜி" and WEIGHT == 700:
        # The replacement bowls in grantha.py have a different point order.
        center = (glyph.xMin + glyph.xMax) / 2
        return [
            round(center + (x - center) * (width - shrink) / width) for x, _ in glyph.coordinates
        ]
    rec, _, bounds, _, _ = outline(None, text, WEIGHT, COMPACT_WIDTH)
    scale = (width - shrink) / (bounds[2] - bounds[0])
    rec = balance_strokes(rec, None, text, COMPACT_WIDTH, bounds, scale)
    offset = glyph.xMin + shrink / 2 - bounds[0] * scale
    pen = TTGlyphPen(None)
    rec.replay(TransformPen(pen, (scale, 0, 0, SCALE, offset, LIFT)))
    alternate = pen.glyph()
    if alternate.flags != glyph.flags or alternate.endPtsOfContours != glyph.endPtsOfContours:
        raise ValueError(f"Incompatible compact contours for {text}")
    xs = [x for x, _ in alternate.coordinates]
    if text == "டூ" and WEIGHT == 400:
        # As the long-u loop narrows, strengthen the inside of its right
        # wall. Keep the join and the outer edge of the arch stationary.
        if alternate.endPtsOfContours != [90, 94]:
            raise ValueError("Unexpected long-u loop in டூ")
        start = max(xs) - 352
        for i in range(36, 52):
            xs[i] -= round(min(20, max(0, (xs[i] - start) / 10)))
    return xs


def compact_drawing(text, glyph):
    """Install the middle drawing and return horizontal deltas to both ends."""
    level = LEVELS[text]
    wide = [x for x, _ in glyph.coordinates]
    balanced = narrow_drawing(text, glyph, reduction(level))
    compact = narrow_drawing(text, glyph, level * COMPACT)
    if text == "கூ" and WEIGHT == 700:
        # Refit the turn of the right-hand loop at all three widths.
        # Avoid a thin spot where it meets the crossbar on the left.
        if glyph.endPtsOfContours != [56, 95]:
            raise ValueError("Unexpected long-u loop in கூ")
        for drawing in (wide, balanced, compact):
            left, right = drawing[34], drawing[40]
            for i in range(32, 45):
                t = max(0, min(1, (drawing[i] - left) / (right - left)))
                drawing[i] += round(48 * t) - 32
    # Bake the usual in-word position into the default drawing. Only
    # the difference at a word boundary is needed in the GPOS table.
    for i, x in enumerate(balanced):
        glyph.coordinates[i] = x + level * ORIGIN, glyph.coordinates[i][1]
    fit_short_i(glyph, text)
    balanced = [x for x, _ in glyph.coordinates]

    def shifts(master):
        return [x - default for x, default in zip(master, balanced, strict=True)]

    return level, shifts(wide), shifts(compact)


def raise_body(glyph, text, widened):
    """Lift the shoulders of short, open shapes without moving their baseline."""
    if widened:
        indices = widened
    elif text in LEVELS or (text[0] in "டமயபர" and text[1:] in ("", "ா", "்")):
        indices = range(len(glyph.coordinates))
    else:
        return
    # Taper the lift above the body. Leave descenders and high marks alone.
    for i in indices:
        x, y = glyph.coordinates[i]
        if LIFT < y < 1450:
            strength = min((y - LIFT) / (1196 - LIFT), (1450 - y) / (1450 - 1196))
            glyph.coordinates[i] = x, round(y + 40 * strength)


def widen_stems(glyph, text):
    """Set bar length without scaling the stems, diagonal tail or pulli."""
    # The unbroken bars in ட and ர look longer than the enclosed one in ப.
    trim = {"ட": (27, 10), "ர": (70, 40), "ப": (0, 0)}[text[0]][WEIGHT == 700]
    left = EDGE + trim - glyph.xMin
    right = CELL - EDGE - glyph.xMax
    for i, (x, y) in enumerate(glyph.coordinates):
        if y > 1300:  # Pulli above the bar.
            dx = round((left + right) / 2)
        elif text.startswith("ர") and i in (0, 1, 2, 3, 10, 11):
            dx = right + round(trim * (0.70 if i < 2 else 0.35))
        elif x > CELL // 2:
            dx = right
        else:
            dx = left
        glyph.coordinates[i] = x + dx, y


def fit(name, text, cells):
    """Return the outline and the horizontal transform for its anchors."""
    width = design_width(text, cells)
    rec, natural, bounds, parts, extension = outline(name, text, WEIGHT, width)
    advance = cells * CELL
    if bounds is None:
        return TTGlyphPen(None).glyph(), (SOURCE_SCALE, 0, None, 0)

    sx = SCALE
    offset = 0.0
    if cells:
        room = advance - EDGE - cells * EDGE
        sx = fitted_width(natural, bounds, parts, advance, room)
        # Compensate for horizontal compression without filling in the
        # counters of dense letters such as ண and ஹ in Bold.
        if sx < SCALE * 0.95:
            extra = round(180 * (SCALE / sx - 1) / 5) * 5
            rec, natural, bounds, parts, extension = outline(
                name, text, min(MAX_WEIGHT, WEIGHT + extra), width
            )
            sx = fitted_width(natural, bounds, parts, advance, room)
        left, _, right, _ = bounds
        ink = right - left
        spare = advance - RESERVE - natural * SCALE
        if cells >= 2 and sx == SCALE and spare > 0 and text not in GUIDES:
            gain = min(ink * SCALE * 0.18, spare, max(0, room - ink * SCALE))
            sx += gain / ink
        if text and "அ" <= text[0] <= "ஹ":
            rec = balance_strokes(rec, name, text, width, bounds, sx)
            if cells >= 2:
                sx = max(sx, (room - MAX_SPARE) / ink)
        # Centre the ink in the space left after allowing for rounded cells.
        offset = EDGE + (room - ink * sx) / 2 - left * sx
        if (text and text.isdecimal()) or name in dandas:
            offset = (advance - ink * sx) / 2 - left * sx
    pen = TTGlyphPen(None)
    mapped = RecordingPen()
    for op, points in rec.value:
        mapped.value.append(
            (op, tuple(None if p is None else (p[0] * sx + offset, map_y(p[1])) for p in points))
        )
    mapped.replay(pen)
    return pen.glyph(), (sx, offset, text, extension)


# Retain Noto's shaping tables and discover the sequences after Indic reordering.
font = instantiateVariableFont(TTFont(SRC), {"wght": WEIGHT, "wdth": WIDTH})
opts = subset.Options()
opts.name_IDs, opts.name_languages, opts.layout_features = ["*"], ["*"], ["*"]
opts.glyph_names = True
opts.notdef_outline = True
sub = subset.Subsetter(opts)
sub.populate(unicodes=[*range(0x0B80, 0x0C00), *DANDAS, *INVISIBLE, 0x25CC])
sub.subset(font)
scale_upem(font, UPEM)
stage = BytesIO()
font.save(stage)
font = TTFont(stage)
order = list(font.getGlyphOrder())
cmap = font.getBestCmap()
dandas = {cmap[c] for c in DANDAS}
invisible = {cmap[c] for c in INVISIBLE}
stage_hb = hb.Font(hb.Face(stage.getvalue()))
consonants = [
    chr(c) for c in range(0x0B95, 0x0BBA) if c in cmap and unicodedata.category(chr(c)) == "Lo"
]
consonants.append("க்ஷ")
singles = [
    chr(c)
    for c in range(0x0B80, 0x0C00)
    if c in cmap and unicodedata.category(chr(c)) not in ("Mn", "Mc")
]
clusters = singles + ["க்ஷ", "ஸ்ரீ"] + [c + v for c in consonants for v in "ாிீுூெேைொோௌ்"]

texts = {}
ligatures = {}
for text in clusters:
    names = tuple(order[i.codepoint] for i, _ in shape(stage_hb, text))
    if not names or cmap[0x25CC] in names:
        raise ValueError(f"Unshaped Tamil form {text}")
    if len(names) == 1:
        name = names[0]
    else:
        name = ligatures.setdefault(names, "ttm_" + "_".join(f"{ord(ch):04X}" for ch in text))
    other = texts.setdefault(name, text)
    if cell_count(other) != cell_count(text):
        raise ValueError(f"Inconsistent cell widths for {text} and {other}")

glyf, hmtx = font["glyf"], font["hmtx"]
xform = {}
spacing = []
compact = {}
new_names = list(ligatures.values())
for name in order + new_names:
    text = texts.get(name)
    if name in invisible:
        # The source has diagnostic outlines for otherwise invisible controls.
        glyf[name] = TTGlyphPen(None).glyph()
        hmtx[name] = (0, 0)
        xform[name] = (SOURCE_SCALE, 0, None, 0)
        continue
    cells = cell_count(text) if text else int(hmtx[name][0] != 0)
    glyph, xform[name] = fit(name, text, cells)
    if text:
        if text.endswith("ீ"):
            fit_long_i(glyph, text, WEIGHT == 700)
        fit_independent_vowel(glyph, text, WEIGHT == 700)
        fit_nasal(glyph, text, WEIGHT == 700)
        fit_grantha(glyph, text, WEIGHT == 700)
        fit_signs(glyph, text, WEIGHT == 700)
        fit_bowls(glyph, text, WEIGHT == 700)
        widened = widen_base(glyph, text, WEIGHT == 700)
        raise_body(glyph, text, widened)
        fit_split_vowel(glyph, text, WEIGHT == 700)
        if text.endswith("ீ"):
            widen_under_hook(glyph, text, WEIGHT == 700)
        glyph = fit_sign(glyph, text, WEIGHT == 700)
    glyf[name] = glyph
    glyph.recalcBounds(glyf)
    if text in ("ட", "ட்", "ப", "ப்", "ர", "ர்"):
        widen_stems(glyph, text)
        glyph.recalcBounds(glyf)
    if text in LEVELS:
        compact[name] = compact_drawing(text, glyph)
        glyph.recalcBounds(glyf)
    elif text and "ஃ" <= text[0] <= "ஹ":
        fit_proportions(glyph, text, cells, WEIGHT == 700)
        glyph.recalcBounds(glyf)
    advance = cells * CELL
    hmtx[name] = (advance, getattr(glyph, "xMin", 0))
    if text and not text.isdecimal():
        spacing.append(name)

mark = glyf[cmap[0x0BCD]]
for name, text in texts.items():
    if text.endswith("்"):
        fit_pulli(glyf[name], mark)
        glyf[name].recalcBounds(glyf)

combined = fit_anusvara(font, ligatures, CELL)
new_names.append(combined)
spacing.append(combined)
font.setGlyphOrder(order + new_names)
glyf.glyphOrder = order + new_names
gdef = font["GDEF"].table
for name in new_names:
    gdef.GlyphClassDef.classDefs[name] = 1

gsub = font["GSUB"].table
gsub.LookupList.Lookup.append(otl.buildLookup([otl.buildLigatureSubstSubtable(ligatures)], flags=0))
gsub.LookupList.LookupCount = len(gsub.LookupList.Lookup)
psts = [fr for fr in gsub.FeatureList.FeatureRecord if fr.FeatureTag == "psts"]
assert psts, "font has no psts feature"
for fr in psts:
    fr.Feature.LookupListIndex.append(gsub.LookupList.LookupCount - 1)
    fr.Feature.LookupCount = len(fr.Feature.LookupListIndex)


def move(anchor, name):
    if anchor is None:
        return None
    sx, offset, text, extension = xform[name]
    new = ot.Anchor()
    new.Format = 1
    x = extend(
        anchor.XCoordinate / SOURCE_SCALE, anchor.YCoordinate / SOURCE_SCALE, text, extension
    )
    new.XCoordinate = round(x * sx + offset)
    new.YCoordinate = round(map_y(anchor.YCoordinate / SOURCE_SCALE))
    return new


def flatten(value):
    if value is None:
        return
    for attr in ("XPlacement", "XAdvance"):
        if hasattr(value, attr):
            setattr(value, attr, 0)
    if hasattr(value, "YPlacement"):
        value.YPlacement = round(value.YPlacement * SCALE / SOURCE_SCALE)


for lookup in font["GPOS"].table.LookupList.Lookup:
    for st in lookup.SubTable:
        kind = lookup.LookupType
        if kind == 9:
            st, kind = st.ExtSubTable, st.ExtensionLookupType
        if kind == 1:
            for v in [st.Value] if st.Format == 1 else st.Value:
                flatten(v)
        elif kind == 2:
            if st.Format == 1:
                for ps in st.PairSet:
                    for pv in ps.PairValueRecord:
                        flatten(pv.Value1)
                        flatten(pv.Value2)
            else:
                for c1 in st.Class1Record:
                    for c2 in c1.Class2Record:
                        flatten(c2.Value1)
                        flatten(c2.Value2)
        elif kind == 4:
            for g, r in zip(st.MarkCoverage.glyphs, st.MarkArray.MarkRecord):
                r.MarkAnchor = move(r.MarkAnchor, g)
            for g, r in zip(st.BaseCoverage.glyphs, st.BaseArray.BaseRecord):
                r.BaseAnchor = [move(a, g) for a in r.BaseAnchor]
        elif kind == 5:
            for g, r in zip(st.MarkCoverage.glyphs, st.MarkArray.MarkRecord):
                r.MarkAnchor = move(r.MarkAnchor, g)
            for g, la in zip(st.LigatureCoverage.glyphs, st.LigatureArray.LigatureAttach):
                for cr in la.ComponentRecord:
                    cr.LigatureAnchor = [move(a, g) for a in cr.LigatureAnchor]
        elif kind == 6:
            for g, r in zip(st.Mark1Coverage.glyphs, st.Mark1Array.MarkRecord):
                r.MarkAnchor = move(r.MarkAnchor, g)
            for g, r in zip(st.Mark2Coverage.glyphs, st.Mark2Array.Mark2Record):
                r.Mark2Anchor = [move(a, g) for a in r.Mark2Anchor]
        elif kind not in (7, 8):
            raise ValueError(f"unexpected GPOS lookup type {kind}")

position_anusvara(font, texts, CELL)
for attr in ("ascent", "descent", "lineGap"):
    setattr(font["hhea"], attr, getattr(primary["hhea"], attr))
for attr in ("sTypoAscender", "sTypoDescender", "sTypoLineGap", "usWinAscent", "usWinDescent"):
    setattr(font["OS/2"], attr, getattr(primary["OS/2"], attr))
font["OS/2"].xAvgCharWidth = CELL
font["OS/2"].usWeightClass = WEIGHT
font["post"].isFixedPitch = 0

# The primary font supplies its own dotted circle.
for table in font["cmap"].tables:
    table.cmap.pop(0x25CC, None)
if "STAT" in font:
    del font["STAT"]
# Keep glyph names until the Tamil and Cascadia punctuation glyphs share a font.
font.save(OUT)
letters = {text: name for name, text in texts.items() if "ஃ" <= text[0] <= "ஹ"}
SPACING.write_text(
    json.dumps({"forms": spacing, "compact": compact, "letters": letters}), encoding="utf-8"
)
print(f"Fitted {len(clusters)} Tamil forms and built {len(ligatures)} cluster ligatures.")
