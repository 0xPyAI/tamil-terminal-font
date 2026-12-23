"""Close excess gaps using bounded OpenType contextual positioning.

A lookup for distance d subtracts the unused space left by the glyph d
positions earlier. A space or a glyph outside the Tamil run breaks the
chain. Quantize offsets in font units to bound lookup count and file size.
"""

import sys
import unicodedata

import uharfbuzz as hb
from fontTools.otlLib import builder as otl
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot

SRC, VAR, OUT = sys.argv[1], sys.argv[2], sys.argv[3]

STEP, D = 20, 16
WEIGHT, WIDTH, SCALE = 560, 62.5, 0.68
font = TTFont(SRC)
glyf, hmtx, order = font["glyf"], font["hmtx"], list(font.getGlyphOrder())
K = font["head"].unitsPerEm / 1000
gmap = font.getReverseGlyphMap()


def shape(f, text):
    b = hb.Buffer()
    b.add_str(text)
    b.guess_segment_properties()
    hb.shape(f, b, {})
    return b


# glyph -> the cluster text it draws
hbf = hb.Font(hb.Face(hb.Blob.from_file_path(SRC)))
cmap = font.getBestCmap()
SIGNS = [
    chr(c)
    for c in (
        0x0BBE,
        0x0BBF,
        0x0BC0,
        0x0BC1,
        0x0BC2,
        0x0BC6,
        0x0BC7,
        0x0BC8,
        0x0BCA,
        0x0BCB,
        0x0BCC,
        0x0BCD,
    )
]
CONS = [
    chr(c) for c in range(0x0B95, 0x0BBA) if c in cmap and unicodedata.category(chr(c)) == "Lo"
] + ["க்ஷ"]
SINGLES = [
    chr(c)
    for c in range(0x0B80, 0x0C00)
    if c in cmap and unicodedata.category(chr(c)) not in ("Mn", "Mc")
]
texts = {}
for t in SINGLES + ["க்ஷ", "ஸ்ரீ"] + [c + v for c in CONS for v in SIGNS]:
    b = shape(hbf, t)
    if len(b.glyph_infos) == 1:
        texts.setdefault(order[b.glyph_infos[0].codepoint], t)

# natural side bearings from the source font
vf = hb.Font(hb.Face(hb.Blob.from_file_path(VAR)))
vf.set_variations({"wght": WEIGHT, "wdth": WIDTH})
vtt = TTFont(VAR)
vorder = vtt.getGlyphOrder()
vgs = vtt.getGlyphSet(location={"wght": WEIGHT, "wdth": WIDTH})


def bearings(t):
    b = shape(vf, t)
    x, lo, hi = 0, None, None
    for info, pos in zip(b.glyph_infos, b.glyph_positions):
        bp = BoundsPen(vgs)
        vgs[vorder[info.codepoint]].draw(bp)
        if bp.bounds:
            a, c = bp.bounds[0] + x + pos.x_offset, bp.bounds[2] + x + pos.x_offset
            lo = a if lo is None else min(lo, a)
            hi = c if hi is None else max(hi, c)
        x += pos.x_advance
    if lo is None:
        return None
    s = K * SCALE
    return lo * s, (x - hi) * s


SB = {g: v for g, v in ((g, bearings(t)) for g, t in texts.items()) if v is not None}
lsbs = sorted(v[0] for v in SB.values())
rsbs = sorted(v[1] for v in SB.values())
MED = (lsbs[len(lsbs) // 2], rsbs[len(rsbs) // 2])

# Keep the source bearings where there is room. For dense letters, reserve
# space on the right as well so their outlines stay inside the terminal cell.
eligible, level, shift = [], {}, {}
for g in order:
    adv = hmtx[g][0]
    gl = glyf[g]
    if g == ".notdef" or adv == 0 or gl.numberOfContours == 0:
        continue
    gl.recalcBounds(glyf)
    lsb, rsb = SB.get(g, MED)
    lsb, rsb = max(0.0, lsb), max(0.0, rsb)
    ink = gl.xMax - gl.xMin
    lsb = min(lsb, max(0, adv - ink - 30))
    dx = round(lsb - gl.xMin)
    if gl.isComposite():
        for c in gl.components:
            c.x += dx
    else:
        gl.coordinates.translate((dx, 0))
    gl.recalcBounds(glyf)
    hmtx[g] = (adv, gl.xMin)
    shift[g] = dx
    level[g] = max(0, round((adv - (lsb + ink + rsb)) / STEP))
    eligible.append(g)

# anchors of marks that attach to a moved glyph move with it
gpos = font["GPOS"].table
for lookup in gpos.LookupList.Lookup:
    for st in lookup.SubTable:
        kind = lookup.LookupType
        if kind == 9:
            st, kind = st.ExtSubTable, st.ExtensionLookupType
        if kind == 4:
            for g, r in zip(st.BaseCoverage.glyphs, st.BaseArray.BaseRecord):
                for a in r.BaseAnchor:
                    if a is not None and g in shift:
                        a.XCoordinate += shift[g]
        elif kind == 5:
            for g, la in zip(st.LigatureCoverage.glyphs, st.LigatureArray.LigatureAttach):
                for cr in la.ComponentRecord:
                    for a in cr.LigatureAnchor:
                        if a is not None and g in shift:
                            a.XCoordinate += shift[g]


def add_lookup(lk):
    gpos.LookupList.Lookup.append(lk)
    gpos.LookupList.LookupCount = len(gpos.LookupList.Lookup)
    return gpos.LookupList.LookupCount - 1


levels = sorted({v for v in level.values() if v > 0})
single = {}
for k in levels:
    single[k] = add_lookup(
        otl.buildLookup(
            otl.buildSinglePos(
                {g: otl.buildValue({"XPlacement": -k * STEP}) for g in eligible}, gmap
            )
        )
    )
ANY = otl.buildCoverage(eligible, gmap)
LV = {k: otl.buildCoverage([g for g in eligible if level[g] == k], gmap) for k in levels}
chain = []
for d in range(1, D + 1):
    subs = []
    for k in levels:
        st = ot.ChainContextPos()
        st.Format = 3
        st.BacktrackGlyphCount = d
        st.BacktrackCoverage = [ANY] * (d - 1) + [LV[k]]
        st.InputGlyphCount = 1
        st.InputCoverage = [ANY]
        st.LookAheadGlyphCount = 0
        st.LookAheadCoverage = []
        rec = ot.PosLookupRecord()
        rec.SequenceIndex = 0
        rec.LookupListIndex = single[k]
        st.PosCount = 1
        st.PosLookupRecord = [rec]
        subs.append(st)
    lk = ot.Lookup()
    lk.LookupType = 8
    lk.LookupFlag = 0x0008
    lk.SubTable = subs
    lk.SubTableCount = len(subs)
    chain.append(add_lookup(lk))

fr = ot.FeatureRecord()
fr.FeatureTag = "kern"
fr.Feature = ot.Feature()
fr.Feature.FeatureParams = None
fr.Feature.LookupListIndex = chain
fr.Feature.LookupCount = len(chain)
old = list(gpos.FeatureList.FeatureRecord)
recs = sorted(old + [fr], key=lambda r: r.FeatureTag)
remap = {i: recs.index(r) for i, r in enumerate(old)}
gpos.FeatureList.FeatureRecord = recs
gpos.FeatureList.FeatureCount = len(recs)
for sr in gpos.ScriptList.ScriptRecord:
    for ls in ([sr.Script.DefaultLangSys] if sr.Script.DefaultLangSys else []) + [
        l.LangSys for l in sr.Script.LangSysRecord
    ]:
        ls.FeatureIndex = [remap[i] for i in ls.FeatureIndex]
        if sr.ScriptTag in ("taml", "tml2", "DFLT"):
            ls.FeatureIndex.append(recs.index(fr))
        ls.FeatureIndex.sort()
        ls.FeatureCount = len(ls.FeatureIndex)
        if ls.ReqFeatureIndex != 0xFFFF:
            ls.ReqFeatureIndex = remap[ls.ReqFeatureIndex]

font["post"].formatType = 3.0
font.save(OUT)
print(f"Added {D} contextual lookups across {len(eligible)} spacing glyphs.")
