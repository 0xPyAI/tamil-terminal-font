"""Fit complete Tamil forms to the terminal grid. Called by build.py."""

import json
import sys
import unicodedata
from functools import cache
from io import BytesIO
from pathlib import Path

import uharfbuzz as hb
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
from marks import fit_anusvara, fit_pulli, position_anusvara
from spacing import STEP

SRC, CASCADIA, OUT, SPACING = (Path(a) for a in sys.argv[1:5])
WEIGHT = int(sys.argv[5])
WIDTH = 62.5
NORMAL_WIDTH = 100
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
# At 9.5 pt / 96 dpi Terminal rounds 7.42 px down to 7, losing just over
# 68 units per cell. Leave clearance for that loss on multi-cell forms too.
EDGE = 72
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


def fit(name, text, cells):
    """Return the outline, horizontal transform and desired in-word width."""
    width = design_width(text, cells)
    rec, natural, bounds, parts, extension = outline(name, text, WEIGHT, width)
    advance = cells * CELL
    if bounds is None:
        return TTGlyphPen(None).glyph(), (SOURCE_SCALE, 0, None, 0), advance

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
        # If the widest drawing still falls short, expand the ink only.
        # Preserve its original bearings and never stretch guided forms.
        spare = advance - RESERVE - natural * SCALE
        if cells >= 2 and sx == SCALE and spare > 0 and text not in GUIDES:
            ink = right - left
            gain = min(ink * SCALE * 0.18, spare, max(0, room - ink * SCALE))
            sx += gain / ink
            offset -= left * gain / ink
            natural += gain / SCALE
        # Split the remaining space in proportion to the original side bearings.
        if natural * SCALE > advance or sx < SCALE:
            fraction = max(0, left) / max(1, max(0, left) + max(0, natural - right))
            offset = (advance - (right - left) * sx) * fraction - left * sx
        # Keep ink inside both edges, including signs drawn at negative offsets.
        offset = min(advance - cells * EDGE - right * sx, max(EDGE - left * sx, offset))
        if (text and text.isdecimal()) or name in dandas:
            offset = (advance - (right - left) * sx) / 2 - left * sx
    pen = TTGlyphPen(None)
    mapped = RecordingPen()
    for op, points in rec.value:
        mapped.value.append(
            (op, tuple(None if p is None else (p[0] * sx + offset, map_y(p[1])) for p in points))
        )
    mapped.replay(pen)
    return pen.glyph(), (sx, offset, text, extension), min(advance, natural * SCALE)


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
spacing = {}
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
    glyph, xform[name], natural = fit(name, text, cells)
    glyf[name] = glyph
    glyph.recalcBounds(glyf)
    advance = cells * CELL
    hmtx[name] = (advance, getattr(glyph, "xMin", 0))
    if text and not text.isdecimal():
        # Rounding cannot move the next letter into a wide pulli or vowel sign.
        gap = max(0, advance - glyph.xMax - cells * EDGE)
        spacing[name] = min(round((advance - natural) / STEP), gap // STEP)

mark = glyf[cmap[0x0BCD]]
for name, text in texts.items():
    if text.endswith("்"):
        fit_pulli(glyf[name], mark)
        glyf[name].recalcBounds(glyf)

combined = fit_anusvara(font, ligatures, CELL)
new_names.append(combined)
spacing[combined] = 0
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
SPACING.write_text(json.dumps(spacing), encoding="utf-8")
print(f"Fitted {len(clusters)} Tamil forms and built {len(ligatures)} cluster ligatures.")
