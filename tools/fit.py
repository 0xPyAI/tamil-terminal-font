"""Fit Noto Sans Tamil syllables to Cascadia Mono cell multiples.

Run through build.py. Use the source variable font's width and weight axes to
keep the consonant consistent across vowel signs. When a cluster is too wide,
narrow the sign first, then the whole shape. The terminal can then place a
cluster as one glyph even if its vowel sign would normally be reordered.
"""

import itertools
import sys
import unicodedata
from io import BytesIO
from pathlib import Path

import uharfbuzz as hb
from fontTools import subset
from fontTools.otlLib import builder as otl
from fontTools.pens.basePen import BasePen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen, RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.ttLib.tables import otTables as ot
from fontTools.varLib.instancer import instantiateVariableFont

SRC, CASCADIA, OUT = (Path(a) for a in sys.argv[1:4])

# Measurements for the regular face. SV and SH are vertical and horizontal
# scale factors, W0 and WDTH specify the starting design, and MARGIN is in
# final font units. EXP controls weight compensation when narrowing a stroke.
SV, SH, W0, WDTH, EXP, MARGIN = 0.92, 0.68, 560, 62.5, 0.6, 30
WEIGHT_MIN, WEIGHT_MAX = 300, 800
DESCENDER_LIMIT, RAMP, MIN_SIGN_SCALE = 470, 12, 0.5
primary = TTFont(CASCADIA)
UPEM = primary["head"].unitsPerEm  # 2048
CELL = primary["hmtx"][primary.getBestCmap()[ord("0")]][0]  # 1200
var = TTFont(SRC)
K = UPEM / var["head"].unitsPerEm  # source units -> output units
var_order = var.getGlyphOrder()
var_face = hb.Face(hb.Blob.from_file_path(str(SRC)))


# ---- stroke thickness of the variable font against weight (vertical stem of ப) ----
class Flatten(BasePen):
    def __init__(self, gs):
        super().__init__(gs)
        self.contours, self.cur = [], []

    def _moveTo(self, p):
        self.cur = [p]

    def _lineTo(self, p):
        self.cur.append(p)

    def _qCurveToOne(self, p1, p2):
        p0 = self.cur[-1]
        for i in range(1, 17):
            t = i / 16
            self.cur.append(
                (
                    (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                    (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1],
                )
            )

    def _curveToOne(self, p1, p2, p3):
        p0 = self.cur[-1]
        for i in range(1, 17):
            t = i / 16
            a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t**3
            self.cur.append(
                (
                    a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0],
                    a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1],
                )
            )

    def _closePath(self):
        if self.cur:
            self.contours.append(self.cur)
        self.cur = []

    _endPath = _closePath


def stem(weight, wdth=None):
    gs = var.getGlyphSet(location={"wght": weight, "wdth": WDTH if wdth is None else wdth})
    name = var.getBestCmap()[ord("ப")]
    fp, bp = Flatten(gs), BoundsPen(gs)
    gs[name].draw(fp)
    gs[name].draw(bp)
    y = bp.bounds[1] + (bp.bounds[3] - bp.bounds[1]) * 0.55
    hits = []
    for c in fp.contours:
        for (x0, y0), (x1, y1) in zip(c, c[1:] + c[:1]):
            if (y0 <= y < y1) or (y1 <= y < y0):
                hits.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
    hits.sort()
    return hits[1] - hits[0]


WDTHS = sorted({WDTH, 75.0, 87.5, 100.0})
STEMS = {wd: [(w, stem(w, wd)) for w in range(200, 901, 25)] for wd in WDTHS}


def _stem_1d(table, w):
    for (wa, sa), (wb, sb) in itertools.pairwise(table):
        if wa <= w <= wb:
            return sa + (sb - sa) * (w - wa) / (wb - wa)
    return table[-1][1] if w > table[-1][0] else table[0][1]


def stem_at(w, wd=None):
    wd = WDTH if wd is None else wd
    for a, b in itertools.pairwise(WDTHS):
        if a <= wd <= b:
            t = (wd - a) / (b - a)
            return _stem_1d(STEMS[a], w) * (1 - t) + _stem_1d(STEMS[b], w) * t
    return _stem_1d(STEMS[WDTHS[0]], w)


def weight_for(target, wd=None):
    """Weight in [wmin, wmax] whose stem at width wd is closest to target."""
    return min(range(WEIGHT_MIN, WEIGHT_MAX + 1, 5), key=lambda w: abs(stem_at(w, wd) - target))


class MapYPen:
    """Pass outlines through, mapping every y with f (used to shorten descenders evenly)."""

    def __init__(self, out, f):
        self.out, self.f = out, f

    def moveTo(self, pt):
        self.out.moveTo((pt[0], self.f(pt[1])))

    def lineTo(self, pt):
        self.out.lineTo((pt[0], self.f(pt[1])))

    def curveTo(self, *pts):
        self.out.curveTo(*[(x, self.f(y)) for x, y in pts])

    def qCurveTo(self, *pts):
        self.out.qCurveTo(*[None if q is None else (q[0], self.f(q[1])) for q in pts])

    def closePath(self):
        self.out.closePath()

    def endPath(self):
        self.out.endPath()

    def addComponent(self, name, transformation):
        raise ValueError("components must be decomposed first")


def deepest():
    lo = 0
    for loc in (
        {"wght": WEIGHT_MIN, "wdth": 100.0},
        {"wght": WEIGHT_MAX, "wdth": WDTH},
        {"wght": WEIGHT_MAX, "wdth": 100.0},
        {"wght": W0, "wdth": WDTH},
    ):
        gs = var.getGlyphSet(location=loc)
        for name in var.getGlyphOrder():
            bp = BoundsPen(gs)
            gs[name].draw(bp)
            if bp.bounds:
                lo = min(lo, bp.bounds[1])
    return lo


DSC = min(1.0, DESCENDER_LIMIT / (-deepest() * K * SV))


def fy(y):
    return y if y >= 0 else y * DSC


# ---- static base font: instance, Tamil subset, 2048 units ----
font = instantiateVariableFont(TTFont(SRC), {"wght": W0, "wdth": WDTH})
opts = subset.Options()
opts.name_IDs, opts.name_languages, opts.layout_features = ["*"], ["*"], ["*"]
opts.glyph_names = True
opts.notdef_outline = True
sub = subset.Subsetter(opts)
sub.populate(unicodes=list(range(0x0B80, 0x0C00)) + [0x25CC])
sub.subset(font)
scale_upem(font, UPEM)
stage = BytesIO()
font.save(stage)
font = TTFont(stage)
order = list(font.getGlyphOrder())
cmap = font.getBestCmap()
DOTTED = cmap.get(0x25CC)
stage_hb = hb.Font(hb.Face(stage.getvalue()))
stage_hb.scale = (UPEM, UPEM)


def shape_stage(text):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(stage_hb, buf, {})
    return [order[i.codepoint] for i in buf.glyph_infos]


_hb_cache, _gs_cache = {}, {}


def var_tools(w, wd=None):
    key = (w, WDTH if wd is None else round(wd, 2))
    if key not in _hb_cache:
        f = hb.Font(var_face)
        f.set_variations({"wght": key[0], "wdth": key[1]})
        _hb_cache[key] = f
        _gs_cache[key] = var.getGlyphSet(location={"wght": key[0], "wdth": key[1]})
    return _hb_cache[key], _gs_cache[key]


def run_at(text, w, wd=None):
    """Shape text in the variable font at weight w, width wd: [(glyph name, x, y)] in source units."""
    f, _ = var_tools(w, wd)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(f, buf, {})
    x, out = 0, []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        out.append((var_order[info.codepoint], x + pos.x_offset, pos.y_offset))
        x += pos.x_advance
    return out


def draw_run(parts, w, sx, sy, wd=None):
    """Record the run at weight w and width wd, scaled by (sx, sy) on top of K."""
    _, gs = var_tools(w, wd)
    rec = RecordingPen()
    for name, dx, dy in parts:
        dec = DecomposingRecordingPen(gs)
        gs[name].draw(dec)
        dec.replay(TransformPen(MapYPen(rec, fy), (K * sx, 0, 0, K * sy, dx * K * sx, dy * K * sy)))
    return rec


def ink(rec):
    bp = BoundsPen(None)
    rec.replay(bp)
    return bp.bounds


def wt_cells(text):
    # The supported precomposed syllables use the measured Windows Terminal
    # widths. Long i and the pulli share their base cell. This is a design
    # table for these Tamil forms.
    return sum(ch not in "\u0bc0\u0bcd" for ch in text)


def fit(parts_fn, n):
    """(w, wd, h) for a run of n cells: weight, width-axis value, horizontal scale."""
    advance = n * CELL
    box = advance - 2 * MARGIN

    def width(w, wd):
        b = ink(draw_run(parts_fn(w, wd), w, 1.0, SV, wd))
        return None if b is None else b[2] - b[0]

    w, wd, h = W0, WDTH, SH
    base = width(W0, WDTH)
    if base is None or base <= 0:
        return None
    if base * SH > box:  # too wide: narrow, heavier master
        for _ in range(3):
            h = min(SH, box / width(w, wd))
            new_w = weight_for(stem_at(W0) * (SH / h) ** EXP, wd)
            if new_w == w:
                break
            w = new_w
    else:  # room left: wider design, same weight
        hi_wd = 100.0
        if width(W0, hi_wd) * SH <= box:
            wd = hi_wd
        else:
            lo = WDTH
            for _ in range(12):
                mid = (lo + hi_wd) / 2
                if width(W0, mid) * SH <= box:
                    lo = mid
                else:
                    hi_wd = mid
            wd = round(lo, 2)
        w = weight_for(stem_at(W0), wd)  # same stem as the base width
    return w, wd, h


def build(parts_fn, n):
    """Even-size glyph for a cluster of n cells. parts_fn(w, wd) gives the shaped run."""
    advance = n * CELL
    p = fit(parts_fn, n)
    if p is None:
        return TTGlyphPen(None).glyph(), advance, (SH, 0), (W0, WDTH)
    w, wd, h = p
    rec = draw_run(parts_fn(w, wd), w, h, SV, wd)
    x0, _, x1, _ = ink(rec)
    off = (advance - (x1 - x0)) / 2 - x0
    pen = TTGlyphPen(None)
    rec.replay(TransformPen(pen, (1, 0, 0, 1, off, 0)))
    return pen.glyph(), advance, (h, off), (w, wd)


def w_at(h, wd):
    """Weight that gives the standard stem after a horizontal scale h (same rule as fit())."""
    return weight_for(stem_at(W0) * (SH / h) ** EXP, wd)


def src_bounds(parts, gs):
    lo = hi = None
    for name, dx, _ in parts:
        bp = BoundsPen(gs)
        gs[name].draw(bp)
        if bp.bounds:
            a, b = bp.bounds[0] + dx, bp.bounds[2] + dx
            lo = a if lo is None else min(lo, a)
            hi = b if hi is None else max(hi, b)
    return lo, hi


def ramp_t(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def ramp_i(u):
    """Integral of ramp_t from 0 to u."""
    if u <= 0:
        return 0.0
    if u >= 1:
        return 0.5 + (u - 1)
    return u**3 - u**4 / 2


STD = {}


def cluster_layout(text, base, w, wd):
    """Shaped run at (w, wd) in source units, with the consonant's ink span [a0, a1] and the
    widths of the parts left (LW) and right (RW) of it."""
    _, gs = var_tools(w, wd)
    parts = run_at(text, w, wd)
    cp = run_at(base, w, wd)
    if len(cp) != 1:
        return None
    x_min, x_max = src_bounds(parts, gs)
    c0, c1 = src_bounds(cp, gs)
    if x_min is None or c0 is None:
        return None
    idx = [i for i, q in enumerate(parts) if q[0] == cp[0][0]]
    if len(idx) == 1:
        a0, a1 = src_bounds([parts[idx[0]]], gs)
    else:  # ligature: consonant on the left
        a0, a1 = x_min, min(x_max, x_min + (c1 - c0))
    return parts, gs, max(0.0, a0 - x_min), a1 - a0, max(0.0, x_max - a1), a0, a1


SIGN = {}


def anchored_exact(base, text, n):
    """Keep the base design and use a common width for repeated vowel signs."""
    std = STD.get(base)
    if std is None:
        return None
    wC, wdC, hC = std
    ref = cluster_layout(text, base, SIGN["w"], SIGN["wd"])
    if ref is None:
        return None
    LW0, RW0 = ref[2], ref[4]
    r = RAMP
    box = n * CELL - 2 * MARGIN

    def solve(lay, g):
        _, _, LW, AW, RW, _, _ = lay
        eL, eR = r * ramp_i(LW / r + 0.5), r * ramp_i(RW / r + 0.5)
        want_L = SH * LW0 if LW >= 1 and LW0 >= 1 else hC * LW
        want_R = SH * RW0 if RW >= 1 and RW0 >= 1 else hC * RW
        q = 1.0
        if (hC * AW + want_L + want_R) * K * g > box and want_L + want_R > 1e-6:
            q = max(MIN_SIGN_SCALE, (box / (K * g) - hC * AW) / (want_L + want_R))
        sL = hC + (q * want_L - hC * LW) / eL if LW >= 1 and LW0 >= 1 else hC
        sR = hC + (q * want_R - hC * RW) / eR if RW >= 1 and RW0 >= 1 else hC
        sL, sR = min(3.0, max(0.25, sL)), min(3.0, max(0.25, sR))
        width = hC * (LW + AW + RW) + (sL - hC) * eL + (sR - hC) * eR
        return sL, sR, width

    g, wA = 1.0, wC
    for _ in range(6):
        lay = cluster_layout(text, base, wA, wdC)
        if lay is None:
            return None
        _, _, width = solve(lay, 1.0)
        new_g = min(1.0, box / (K * width))
        new_wA = wC if abs(new_g - 1) < 1e-3 else w_at(new_g * hC, wdC)
        done = abs(new_g - g) < 1e-3 and new_wA == wA
        g, wA = new_g, new_wA
        if done:
            break
    lay = cluster_layout(text, base, wA, wdC)
    parts, gs, _LW, AW, _RW, a0, a1 = lay
    sL, sR, _ = solve(lay, g)
    wL = w_at(g * sL, wdC) if abs(sL - hC) > 1e-3 else wA
    wR = w_at(g * sR, wdC) if abs(sR - hC) > 1e-3 else wA
    gsL, gsR = var_tools(wL, wdC)[1], var_tools(wR, wdC)[1]

    def X(x):
        v = hC * (x - a0)
        v += (sR - hC) * r * (ramp_i((x - a1) / r + 0.5) - ramp_i(0.5 - AW / r))
        v -= (sL - hC) * r * (ramp_i((a0 - x) / r + 0.5) - ramp_i(0.5))
        return K * g * v

    rec = RecordingPen()
    for name, dx, dy in parts:
        ra, rl, rr = (
            DecomposingRecordingPen(gs),
            DecomposingRecordingPen(gsL),
            DecomposingRecordingPen(gsR),
        )
        gs[name].draw(ra)
        gsL[name].draw(rl)
        gsR[name].draw(rr)
        assert len(ra.value) == len(rl.value) == len(rr.value), name
        for (op, pa), (_, pl), (_, pr) in zip(ra.value, rl.value, rr.value):
            pts = []
            for qa, ql, qr in zip(pa, pl, pr):
                if qa is None:
                    pts.append(None)
                    continue
                xa = qa[0] + dx
                tl, tr = ramp_t((a0 - xa) / r + 0.5), ramp_t((xa - a1) / r + 0.5)
                ta = 1 - tl - tr
                x = ta * qa[0] + tl * ql[0] + tr * qr[0] + dx
                y = ta * qa[1] + tl * ql[1] + tr * qr[1] + dy
                pts.append((X(x), fy(K * SV * y)))
            rec.value.append((op, tuple(pts)))
    advance = n * CELL
    x0, _, x1, _ = ink(rec)
    if x1 - x0 > box:  # heavier master made it a little too wide
        k = box / (x1 - x0)
        tmp = RecordingPen()
        rec.replay(TransformPen(tmp, (k, 0, 0, 1, x0 * (1 - k), 0)))
        rec = tmp
        x0, _, x1, _ = ink(rec)
    off = (advance - (x1 - x0)) / 2 - x0
    pen = TTGlyphPen(None)
    rec.replay(TransformPen(pen, (1, 0, 0, 1, off, 0)))
    return pen.glyph(), advance, (g * hC, off - g * hC * K * a0), (wA, wdC)


def build_text(text, n):
    if len(text) >= 2 and text[:-1] in STD and text[-1] in SIGNS:
        result = anchored_exact(text[:-1], text, n)
        if result is not None:
            return result
    return build(lambda w, wd: run_at(text, w, wd), n)


# ---- clusters ----
CONS = [chr(c) for c in range(0x0B95, 0x0BBA) if c in cmap and unicodedata.category(chr(c)) == "Lo"]
CONS.append("க்ஷ")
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
SINGLES = [
    chr(c)
    for c in range(0x0B80, 0x0C00)
    if c in cmap and unicodedata.category(chr(c)) not in ("Mn", "Mc")
]
clusters = SINGLES + CONS[-1:] + ["ஸ்ரீ"] + [c + v for c in CONS for v in SIGNS]
for c in CONS:
    got = fit(lambda w, wd, t=c: run_at(t, w, wd), wt_cells(c))
    if got is not None:
        STD[c] = got
_wds = sorted(v[1] for v in STD.values())
SIGN["wd"] = _wds[len(_wds) // 2]
SIGN["w"] = weight_for(stem_at(W0), SIGN["wd"])

cells, ligs, conflicts, texts = {}, {}, [], {}
for text in clusters:
    names = shape_stage(text)
    if DOTTED in names:
        continue
    n = wt_cells(text)
    if len(names) == 1:
        if cells.setdefault(names[0], n) != n:
            conflicts.append([text, names[0], cells[names[0]], n])
        texts.setdefault(names[0], text)
    elif tuple(names) in ligs:
        if ligs[tuple(names)]["cells"] != n:
            conflicts.append([text, names, ligs[tuple(names)]["cells"], n])
    else:
        ligs[tuple(names)] = {
            "name": "tg_" + "_".join(f"{ord(c):04X}" for c in text),
            "cells": n,
            "text": text,
        }

if conflicts:
    raise ValueError(f"Inconsistent cell widths: {conflicts}")

glyf, hmtx = font["glyf"], font["hmtx"]
xform = {}
for name in order:
    if hmtx[name][0] == 0:  # marks keep zero advance, base size
        _, gs = var_tools(W0)
        rec = RecordingPen()
        if name in gs:
            dec = DecomposingRecordingPen(gs)
            gs[name].draw(dec)
            dec.replay(TransformPen(MapYPen(rec, fy), (K * SH, 0, 0, K * SV, 0, 0)))
        pen = TTGlyphPen(None)
        rec.replay(pen)
        glyph, advance, xform[name] = pen.glyph(), 0, (SH, 0)
    elif name in texts:  # glyph is a whole cluster: reshape its text
        glyph, advance, xform[name], _ = build_text(texts[name], cells[name])
    else:  # other spacing glyphs: one cell, drawn alone
        glyph, advance, xform[name], _ = build(lambda w, wd, nm=name: [(nm, 0, 0)], 1)
    glyf[name] = glyph
    glyph.recalcBounds(glyf)
    hmtx[name] = (advance, getattr(glyph, "xMin", 0))

new_names = []
for lig in ligs.values():
    glyph, advance, _, _ = build_text(lig["text"], lig["cells"])
    glyf[lig["name"]] = glyph
    glyph.recalcBounds(glyf)
    hmtx[lig["name"]] = (advance, getattr(glyph, "xMin", 0))
    new_names.append(lig["name"])
font.setGlyphOrder(order + new_names)
glyf.glyphOrder = order + new_names
gdef = font["GDEF"].table
for name in new_names:
    gdef.GlyphClassDef.classDefs[name] = 1

gsub = font["GSUB"].table
gsub.LookupList.Lookup.append(
    otl.buildLookup(
        [otl.buildLigatureSubstSubtable({k: v["name"] for k, v in ligs.items()})], flags=0
    )
)
gsub.LookupList.LookupCount = len(gsub.LookupList.Lookup)
psts = [fr for fr in gsub.FeatureList.FeatureRecord if fr.FeatureTag == "psts"]
assert psts, "font has no psts feature"
for fr in psts:
    fr.Feature.LookupListIndex.append(gsub.LookupList.LookupCount - 1)
    fr.Feature.LookupCount = len(fr.Feature.LookupListIndex)


def move(anchor, name):
    if anchor is None:
        return None
    a, b = xform.get(name, (SH, 0))
    new = ot.Anchor()
    new.Format = 1
    new.XCoordinate = round(anchor.XCoordinate * a + b)
    new.YCoordinate = round(fy(anchor.YCoordinate * SV))
    return new


def flatten(value):
    if value is None:
        return
    for attr in ("XPlacement", "XAdvance"):
        if hasattr(value, attr):
            setattr(value, attr, 0)
    if hasattr(value, "YPlacement"):
        value.YPlacement = round(value.YPlacement * SV)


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

for attr in ("ascent", "descent", "lineGap"):
    setattr(font["hhea"], attr, getattr(primary["hhea"], attr))
for attr in ("sTypoAscender", "sTypoDescender", "sTypoLineGap", "usWinAscent", "usWinDescent"):
    setattr(font["OS/2"], attr, getattr(primary["OS/2"], attr))
font["OS/2"].xAvgCharWidth = CELL
font["OS/2"].usWeightClass = 400
font["post"].isFixedPitch = 0

# The primary font supplies its own dotted circle.
for table in font["cmap"].tables:
    table.cmap.pop(0x25CC, None)
if "STAT" in font:
    del font["STAT"]
font.save(OUT)
print(f"Fitted {len(clusters)} Tamil forms and built {len(ligs)} cluster ligatures.")
