"""Check both distributed faces directly with FontTools and HarfBuzz."""

import unicodedata
import unittest
from copy import deepcopy
from itertools import pairwise, product
from pathlib import Path

import pathops
import uharfbuzz as hb
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.iup import iup_delta
from gridfit import adjustments, instructions, references

ROOT = Path(__file__).resolve().parents[1]
CELL = 1200
# Terminal rounds each cell to seven pixels at 9.5 pt, 96 dpi. The outlines
# and their placement offsets still scale at the original fractional size.
SMALL_CELL = 7 * 2048 / (9.5 * 96 / 72)
TAMIL = {cp for cp in range(0x0B80, 0x0C00) if unicodedata.category(chr(cp)) != "Cn"}
SUPPLEMENT = {cp for cp in range(0x11FC0, 0x12000) if unicodedata.category(chr(cp)) != "Cn"}
CONSONANTS = list("கஙசஜஞடணதநனபமயரறலளழவஶஷஸஹ") + ["க்ஷ"]
VOWEL_SIGNS_AND_PULLI = "ாிீுூெேைொோௌ்"


def forms():
    """Widths observed in Windows Terminal, including split vowels and pulli."""
    for cp in sorted(TAMIL):
        if unicodedata.category(chr(cp)) not in ("Mn", "Mc"):
            yield chr(cp), 1
    yield "க்ஷ", 2
    yield "ஸ்ரீ", 2
    for consonant in CONSONANTS:
        width = 2 if consonant == "க்ஷ" else 1
        for sign in VOWEL_SIGNS_AND_PULLI:
            yield consonant + sign, width + int(sign not in "ீ்")


def grid_entries():
    yield from forms()
    for cp in sorted(SUPPLEMENT):
        yield chr(cp), 1


def silhouette(font, name):
    path = pathops.Path()
    font["glyf"][name].draw(path.getPen(), font["glyf"])
    return pathops.simplify(path)


def outline(glyphs, name, x=0, y=0):
    path = pathops.Path()
    glyphs[name].draw(TransformPen(path.getPen(), (1, 0, 0, 1, x, y)))
    return path


class FaceChecks:
    @classmethod
    def setUpClass(cls):
        cls.path = ROOT / "fonts" / f"TamilTerminalMono-{cls.style}.ttf"
        cls.font = TTFont(cls.path, checkChecksums=2)
        cls.hb_font = hb.Font(hb.Face(cls.path.read_bytes()))
        cls.order = cls.font.getGlyphOrder()

    @classmethod
    def tearDownClass(cls):
        cls.font.close()

    def set_compactness(self, value):
        # Give this test its own instance. Other tests use the family default.
        self.hb_font = hb.Font(self.hb_font.face)
        self.hb_font.set_variations({"TAML": value})
        return self.font.getGlyphSet(location={"TAML": value})

    def shape(self, text, **features):
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(self.hb_font, buffer, features)
        return [
            (info.codepoint, pos.x_advance, pos.x_offset, pos.y_offset)
            for info, pos in zip(buffer.glyph_infos, buffer.glyph_positions, strict=True)
        ]

    def test_metadata_and_license(self):
        name = self.font["name"]
        self.assertEqual(name.getDebugName(1), "Tamil Terminal Mono")
        self.assertEqual(name.getDebugName(2), self.style)
        self.assertEqual(name.getDebugName(4), self.full_name)
        self.assertEqual(name.getDebugName(5), "Version 1.900")
        self.assertEqual(name.getDebugName(6), self.path.stem)
        for designer in ("Aaron Bell", "Jelle Bosma", "Ek Type"):
            self.assertIn(designer, name.getDebugName(9))
        self.assertAlmostEqual(self.font["head"].fontRevision, 1.9, places=4)
        self.assertEqual(
            name.getDebugName(13), (ROOT / "OFL.txt").read_text(encoding="utf-8").strip()
        )
        self.assertEqual(self.font["head"].unitsPerEm, 2048)
        self.assertEqual(self.font["post"].isFixedPitch, 1)
        self.assertEqual(self.font["OS/2"].panose.bProportion, 9)
        self.assertEqual(self.font["OS/2"].xAvgCharWidth, CELL)
        self.assertEqual(self.font["OS/2"].usWeightClass, self.weight)
        self.assertEqual(self.font["OS/2"].fsSelection & 0x60, 0x20 if self.weight == 700 else 0x40)
        self.assertEqual(self.font["head"].macStyle, int(self.weight == 700))
        (axis,) = self.font["fvar"].axes
        self.assertEqual(axis.axisTag, "TAML")
        self.assertEqual((axis.minValue, axis.defaultValue, axis.maxValue), (0, 50, 100))
        self.assertEqual(name.getDebugName(axis.axisNameID), "Tamil compactness")
        stat = self.font["STAT"].table
        self.assertEqual([a.AxisTag for a in stat.DesignAxisRecord.Axis], ["wght", "TAML"])
        self.assertEqual(
            [(name.getDebugName(a.ValueNameID), a.Value) for a in stat.AxisValueArray.AxisValue],
            [(self.style, self.weight), ("Wide", 0), ("Balanced", 50), ("Compact", 100)],
        )
        self.assertEqual(self.font["GDEF"].table.Version, 0x00010003)

    def test_coverage(self):
        cmap = self.font.getBestCmap()
        self.assertTrue(TAMIL.issubset(cmap))
        self.assertEqual(len(TAMIL), 72)
        for sample in (
            "sample",
            "spacing",
            "readability",
            "word-endings",
            "strokes",
            "supplement",
            "vowels",
            "compact",
            "widths",
        ):
            for line in (
                (ROOT / "examples" / f"{sample}.txt").read_text(encoding="utf-8").splitlines()
            ):
                self.assertTrue(all(ord(c) in cmap for c in line), line)

    def test_tamil_supplement(self):
        cmap = self.font.getBestCmap()
        self.assertEqual(len(SUPPLEMENT), 51)
        self.assertEqual({cp for cp in cmap if 0x11FC0 <= cp < 0x12000}, SUPPLEMENT)
        sample = (ROOT / "examples" / "supplement.txt").read_text(encoding="utf-8")
        symbols = "".join(chr(cp) for cp in sorted(SUPPLEMENT))
        self.assertEqual("".join(c for c in sample if ord(c) in SUPPLEMENT), symbols * 2)
        self.assertEqual(len({cmap[cp] for cp in SUPPLEMENT}), 51)
        for c in symbols:
            glyph_id = self.font.getGlyphID(cmap[ord(c)])
            self.assertEqual(self.shape(c), [(glyph_id, CELL, 0, 0)])
            self.assertEqual(
                self.shape("தமிழ்" + c + "கி"), self.shape("தமிழ்") + self.shape(c) + self.shape("கி")
            )

    def test_openings_and_joins(self):
        # Three small loops must stay open with or without a pulli.
        for text, parts in (("ண", 1), ("ண்", 2)):
            _, pieces, holes = self.contours(text)
            self.assertEqual((len(pieces), len(holes)), (parts, 3))
            self.assertGreater(min(c.area for c in holes), 32000 if self.weight == 400 else 22000)
        self.assertEqual(len(self.contours("ஞு")[1]), 1 if self.weight == 400 else 2)

    def test_long_i_openings(self):
        syllables = [s for s, _ in forms() if s.endswith("ீ")]
        self.assertEqual(len(syllables), 25)
        for text in syllables:
            with self.subTest(text=text):
                gid = self.shape(text)[0][0]
                pieces = silhouette(self.font, self.order[gid]).contours
                # டீ carries its loop inside the base. All others sit above it.
                loops = [c for c in pieces if c.clockwise and (text == "டீ" or c.bounds[1] > 1200)]
                self.assertEqual(len(loops), 1)
                left, bottom, right, top = loops[0].bounds
                self.assertGreaterEqual(right - left, 210 if self.weight == 400 else 170)
                self.assertGreaterEqual(top - bottom, 250 if self.weight == 400 else 200)
                self.assertGreater(loops[0].area, 50000 if self.weight == 400 else 30000)

    def contours(self, text):
        glyph_id = self.shape(text)[0][0]
        glyph = self.font["glyf"][self.order[glyph_id]]
        parts = list(silhouette(self.font, self.order[glyph_id]).contours)
        outside = sorted(c.bounds for c in parts if not c.clockwise)
        counters = [c for c in parts if c.clockwise]
        return glyph, outside, counters

    def check_counter(self, curve, width, height, area):
        left, bottom, right, top = curve.bounds
        self.assertGreaterEqual(right - left, width)
        self.assertGreaterEqual(top - bottom, height)
        self.assertGreater(curve.area, area)

    def test_side_vowels(self):
        # Identify the sign by its position in the final silhouette, independent
        # of the source contour order. A filled or disconnected loop must fail.
        checked = 0
        for text in [c + v for c, v in product(CONSONANTS, "ெேைொோௌ")] + ["ஔ"]:
            with self.subTest(text=text):
                glyph, outside, counters = self.contours(text)
                self.assertGreaterEqual(len(outside), 2)
                if text != "ஔ":
                    right = outside[0][2]
                    leading = [c for c in counters if c.bounds[2] <= right]
                    self.assertEqual(len(leading), 2 if text[-1] in "ேைோ" else 1)
                    for curve in leading:
                        self.check_counter(curve, 160, 360, 43000)
                    checked += len(leading)
                if text[-1] in "ௌஔ":
                    left = outside[-1][0]
                    trailing = [c for c in counters if c.bounds[0] >= left]
                    self.assertEqual(len(trailing), 1)
                    self.check_counter(trailing[0], 145, 360, 42000)
                    feet = sorted(x for x, y in glyph.coordinates if y == 88 and x >= left)
                    self.assertEqual(len(feet), 4)
                    self.assertGreaterEqual(feet[2] - feet[1], 80)
                    checked += 1
        self.assertEqual(checked, 241)

    def test_independent_vowels_and_aytham(self):
        # Include the crossing below இ and the distinguishing tail of ஓ.
        counts = {
            "ஃ": 3,
            "அ": 2,
            "ஆ": 2,
            "இ": 4,
            "உ": 1,
            "ஊ": 2,
            "எ": 1,
            "ஏ": 1,
            "ஐ": 1,
            "ஒ": 1,
            "ஓ": 2,
            "ஔ": 2,
        }
        for text, count in counts.items():
            with self.subTest(text=text):
                _, outside, counters = self.contours(text)
                self.assertEqual(len(counters), count)
                for curve in counters:
                    self.check_counter(curve, 128, 245, 28000)
                if text in "ஒஓஔ":
                    self.assertEqual(len(outside), 2 if text == "ஔ" else 1)
                    self.assertEqual(sum(c.bounds[3] < 0 for c in counters), int(text == "ஓ"))

    def test_curl_walls(self):
        # At the upper turn the hole in Bold ஊ used to come within
        # two units of the outside edge. Require a continuous ink band.
        for text in "ஆஊ":
            with self.subTest(text=text):
                gid = self.shape(text)[0][0]
                drawing = silhouette(self.font, self.order[gid])
                outside = pathops.Path()
                for part in drawing.contours:
                    if not part.clockwise:
                        outside.addPath(part)
                for hole in drawing.contours:
                    if hole.clockwise:
                        rim = pathops.Path(hole)
                        rim.stroke(60, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 1)
                        rim.convertConicsToQuads(0.2)
                        self.assertFalse(pathops.op(rim, outside, pathops.PathOp.DIFFERENCE).area)

    def test_small_signs(self):
        for text, count in zip("ௐ௳௴௵௶௷௸௹௺", (2, 1, 2, 1, 1, 2, 4, 1, 1), strict=True):
            with self.subTest(text=text):
                _, _, openings = self.contours(text)
                self.assertEqual(len(openings), count)
                for loop in openings:
                    self.check_counter(loop, 105, 150 if text == "௶" else 240, 26000)

    def test_repeated_bowls(self):
        for consonant in "ணன":
            count = 3 if consonant == "ண" else 2
            for sign in ["", *VOWEL_SIGNS_AND_PULLI]:
                text = consonant + sign
                with self.subTest(text=text):
                    _, outside, counters = self.contours(text)
                    # Skip the side vowel, the lower tail and the upper long i loop.
                    start = outside[0][2] if sign and sign in "ெேைொோௌ" else 0
                    end = outside[-1][0] if sign == "ௌ" else 2 * CELL
                    bowls = [
                        c
                        for c in counters
                        if c.bounds[0] > start
                        and c.bounds[2] < end
                        and 100 < c.bounds[1] < c.bounds[3] < 1100
                    ]
                    self.assertEqual(len(bowls), count)
                    for curve in bowls:
                        self.check_counter(curve, 135, 340, 38000)

    def test_body_under_long_i(self):
        # Both the hook and the body should reach the edge of the fitted
        # drawing. The long i must leave all three lower bowls usable.
        plain, _, _ = self.contours("ண")
        glyph, _, holes = self.contours("ணீ")
        self.assertEqual((glyph.xMin, glyph.xMax), (plain.xMin, plain.xMax))
        base = [x for x, y in glyph.coordinates if y < 1250]
        self.assertEqual((min(base), max(base)), (plain.xMin, plain.xMax))
        lower = [c for c in holes if c.bounds[3] < 1100]
        self.assertEqual(len(lower), 3)
        for c in lower:
            self.check_counter(c, 142, 350, 40000)
        for text in ("கீ", "நீ", "தீ", "ஹீ", "மீ", "வீ", "ழீ", "லீ"):
            glyph, _, _ = self.contours(text)
            body_edge = max(x for x, y in glyph.coordinates if y < 1250)
            self.assertLessEqual(glyph.xMax - body_edge, 36, text)

    def test_u_loops(self):
        for base, sign in product("ஞணதநனறலஜஶஷஸஹ", "ுூ"):
            text = base + sign
            with self.subTest(text=text):
                glyph, _, counters = self.contours(text)
                if base in "ஞணதநனறல":
                    # The descender includes the lower bar of the loop.
                    (loop,) = (c for c in counters if c.bounds[3] < 0)
                    self.check_counter(loop, 570, 146, 72000)
                    self.assertEqual(glyph.yMin, -429)
                else:
                    # The separate vowel sign has the rightmost opening.
                    loop = max(counters, key=lambda c: c.bounds[2])
                    self.check_counter(loop, 158, 325, 51000)

    def test_grantha_openings(self):
        extra = {"ீ": 1, "ு": 1, "ூ": 1, "ெ": 1, "ே": 2, "ை": 2, "ொ": 1, "ோ": 2, "ௌ": 2}
        for base, count in (("ஜ", 2), ("ஷ", 3), ("ஸ", 1), ("ஹ", 1), ("க்ஷ", 5)):
            for sign in ["", *VOWEL_SIGNS_AND_PULLI]:
                text = base + sign
                with self.subTest(text=text):
                    _, _, counters = self.contours(text)
                    expected = count + extra.get(sign, 0)
                    if text == "ஸீ" and self.weight == 700:
                        expected += 1  # The join encloses one more space in Bold.
                    self.assertEqual(len(counters), expected)
                    for curve in counters:
                        self.assertGreaterEqual(curve.bounds[2] - curve.bounds[0], 100)
        for text in ("ஶீ", "ஶொ", "ஶோ", "ஶௌ"):
            _, _, counters = self.contours(text)
            (post,) = (c for c in counters if c.bounds[3] - c.bounds[1] > 700)
            self.check_counter(post, 145, 720, 90000)

    def test_shared_bowls(self):
        # Inspect the base alone, between the surrounding vowel signs. For
        # long i, exclude the loop above the body of the consonant.
        for base, sign in product("கசதஞவலள", ["", *"ாீெேைொோௌ்"]):
            text = base + sign
            with self.subTest(text=text):
                _, outside, counters = self.contours(text)
                left = outside[0][2] if sign and sign in "ெேைொோௌ" else 0
                right = outside[-1][0] if sign == "ௌ" else 2 * CELL
                bowls = [
                    c
                    for c in counters
                    if left < c.bounds[0] and c.bounds[2] < right and c.bounds[1] < 1200
                ]
                stacked = base in "கசத"
                self.assertEqual(len(bowls), 2 if stacked else 1)
                for curve in bowls:
                    if stacked:
                        self.check_counter(curve, 170, 240, 45000)
                    else:
                        self.check_counter(curve, 135, 299, 37000)

    def test_numeral_openings(self):
        for number in "௧௪௬௯௲":
            with self.subTest(number=number):
                _, _, counters = self.contours(number)
                self.assertEqual(len(counters), 3 if number == "௯" else 2)
                for curve in counters:
                    self.check_counter(curve, 150, 250, 44000)

    def test_bar_and_stem_widths(self):
        # Extending ப lengthens its bottom bar, not the vertical strokes.
        def points(text):
            glyph_id = self.shape(text)[0][0]
            return self.font["glyf"][self.order[glyph_id]].coordinates

        pa, pu = points("ப"), points("பு")
        self.assertEqual(list(pa), points("ப்")[: len(pa)])
        self.assertGreater(pa[7][0] - pa[0][0], 0.86 * CELL)
        stem = pa[2][0] - pa[0][0]
        self.assertAlmostEqual(stem, pu[4][0] - pu[2][0], delta=30)
        self.assertAlmostEqual(stem, pa[6][0] - pa[4][0], delta=1)

    def test_tamil_form_widths_and_outlines(self):
        entries = list(grid_entries())
        self.assertEqual(len(entries), 399)
        glyf = self.font["glyf"]
        for text, cells in entries:
            with self.subTest(text=text):
                result = self.shape(text)
                self.assertEqual(len(result), 1)
                glyph_id, advance, dx, dy = result[0]
                self.assertNotEqual(glyph_id, 0)
                self.assertEqual((advance, dy), (cells * CELL, 0))
                self.assertGreaterEqual(dx, 0)
                glyph = glyf[self.order[glyph_id]]
                self.assertNotEqual(glyph.numberOfContours, 0)
                # Cell rounding consumes the trailing bearing. Dense forms
                # can start closer to the leading edge of their first cell.
                self.assertGreaterEqual(glyph.xMin, 20)
                self.assertLessEqual(glyph.xMax + dx, cells * SMALL_CELL)
                self.assertGreaterEqual(glyph.yMin, self.font["hhea"].descent)
                self.assertLessEqual(glyph.yMax, self.font["hhea"].ascent)

    def test_all_form_pairs(self):
        # Some pairs become one glyph (e.g. க் + ஷ). Check the total width
        # and the ink bounds of the actual shaped run in either case.
        for value in (0, 25, 50, 75, 100):
            with self.subTest(compactness=value):
                self.check_pairs(value)

    def check_pairs(self, value):
        self.set_compactness(value)
        limits = {}
        for (left, a), (right, b) in product(grid_entries(), repeat=2):
            text = left + right
            pen, end, small_end = 0, -1, -1
            for glyph_id, advance, dx, dy in self.shape(text):
                self.assertNotEqual(glyph_id, 0, text)
                self.assertEqual(dy, 0, text)
                self.assertLessEqual(abs(dx), CELL // 10 if value == 0 else CELL // 2, text)
                if glyph_id not in limits:
                    e = self.hb_font.get_glyph_extents(glyph_id)
                    limits[glyph_id] = e.x_bearing, e.x_bearing + e.width
                xmin, xmax = limits[glyph_id]
                self.assertGreater(pen + dx + xmin, end, text)
                end = pen + dx + xmax
                small_pen = pen // CELL * SMALL_CELL
                self.assertGreater(small_pen + dx + xmin, small_end, text)
                small_end = small_pen + dx + xmax
                pen += advance
            self.assertEqual(pen, (a + b) * CELL, text)
            self.assertLessEqual(end, pen, text)
            self.assertLessEqual(small_end, (a + b) * SMALL_CELL, text)

    def test_decomposed_vowels(self):
        self.assertEqual(self.shape("ஔ"), self.shape("ஔ"))
        for consonant in CONSONANTS:
            for vowel in "ொோௌ":
                word = consonant + vowel
                decomposed = unicodedata.normalize("NFD", word)
                with self.subTest(word=word):
                    self.assertNotEqual(word, decomposed)
                    self.assertEqual(self.shape(word), self.shape(decomposed))

    def test_pulli_shape(self):
        glyf = self.font["glyf"]
        dot = glyf[self.font.getBestCmap()[0x0BCD]]
        self.assertEqual(dot.numberOfContours, 1)
        self.assertGreaterEqual(dot.xMax - dot.xMin, 220)
        self.assertGreater(dot.xMax - dot.xMin, 0.85 * (dot.yMax - dot.yMin))
        expected = [(x - dot.xMin, y) for x, y in dot.coordinates]
        for consonant in CONSONANTS:
            with self.subTest(consonant=consonant):
                glyph_id, width, _, _ = self.shape(consonant + "்")[0]
                glyph = glyf[self.order[glyph_id]]
                upper = [(x, y) for x, y in glyph.coordinates if y >= dot.yMin]
                left = min(x for x, _ in upper)
                self.assertEqual([(x - left, y) for x, y in upper], expected)
                self.assertGreater(left, 0)
                self.assertLess(max(x for x, _ in upper), width)

    def test_zero_width_controls(self):
        cmap = self.font.getBestCmap()
        for cp in (0x200B, 0x200C):
            glyph = cmap[cp]
            self.assertEqual(self.font["hmtx"][glyph], (0, 0))
            self.assertEqual(self.font["glyf"][glyph].numberOfContours, 0)
            run = self.shape("க்" + chr(cp) + "ஷ")
            self.assertEqual([p[1] for p in run], [CELL, 0, CELL])
            self.assertEqual(run[0][0], self.shape("க்")[0][0])
            self.assertEqual(run[-1][0], self.shape("ஷ")[0][0])
        self.assertEqual(len(self.shape("க்ஷ")), 1)
        self.assertNotEqual(self.shape("◌")[0][0], 0)

    def test_anusvara_attachment(self):
        cmap = self.font.getBestCmap()
        glyf = self.font["glyf"]
        ring = glyf[cmap[0x0B82]]
        self.assertEqual(self.font["hmtx"][cmap[0x0B82]][0], 0)
        self.assertEqual(ring.numberOfContours, 2)
        letters = [(s, n) for s, n in forms() if "அ" <= s[0] <= "ஹ"]
        self.assertEqual(len(letters), 325)
        for text, cells in letters:
            with self.subTest(text=text):
                marked = self.shape(text + "ஂ")
                self.assertEqual(sum(g[1] for g in marked), cells * CELL)
                if text == "இ":
                    self.assertEqual(len(marked), 1)
                    self.assertNotEqual(marked[0][0], self.shape(text)[0][0])
                    combined = glyf[self.order[marked[0][0]]]
                    self.assertGreater(
                        combined.numberOfContours, glyf[cmap[ord(text)]].numberOfContours
                    )
                    self.assertGreaterEqual(combined.xMin, 0)
                    self.assertLessEqual(combined.xMax, CELL)
                    continue
                self.assertEqual(len(marked), 2)
                self.assertEqual(self.order[marked[1][0]], cmap[0x0B82])
                for prefix in ("கீ", "டூடூடூ", "சிசிசி"):
                    # Keep the ring anchored when the neighbours move the base.
                    # Check both boundaries on the tighter seven-pixel grid.
                    prev, base, mark, after = self.shape(prefix + text + "ஂஅ")[-4:]
                    self.assertEqual(mark[1], 0)
                    self.assertEqual(mark[2] - base[2], marked[1][2] - marked[0][2])
                    x = base[1] + mark[2]
                    self.assertGreaterEqual(x + ring.xMin, base[2])
                    self.assertLessEqual(x + ring.xMax, base[2] + base[1])
                    prev_width = prev[1] // CELL * SMALL_CELL
                    before_end = glyf[self.order[prev[0]]].xMax + prev[2] - prev_width
                    next_start = cells * SMALL_CELL + after[2] + glyf[self.order[after[0]]].xMin
                    self.assertGreater(x + ring.xMin, before_end)
                    self.assertLess(x + ring.xMax, next_start)

    def test_dandas(self):
        for symbol, strokes in (("।", 1), ("॥", 2)):
            glyph_id, advance, dx, dy = self.shape(symbol)[0]
            self.assertNotEqual(glyph_id, 0)
            self.assertEqual((advance, dx, dy), (CELL, 0, 0))
            glyph = self.font["glyf"][self.order[glyph_id]]
            self.assertEqual(glyph.numberOfContours, strokes)
            self.assertAlmostEqual(glyph.xMin, CELL - glyph.xMax, delta=1)
            self.assertEqual(self.shape("தமிழ்" + symbol)[-1][:2], (glyph_id, CELL))

    def test_wide_forms(self):
        # The first version narrowed these to nearly one cell. Each has two.
        for syllable in ("ணு", "ணி", "ஹி", "ஸி"):
            glyph_id, advance, _, _ = self.shape(syllable)[0]
            glyph = self.font["glyf"][self.order[glyph_id]]
            self.assertGreater(glyph.xMax - glyph.xMin, 0.85 * advance)

    def test_narrow_forms(self):
        # Keep the wide option and keep the new middle fit well clear of
        # both the old stretched bars and a one-cell drawing.
        for value in (0, 50):
            self.set_compactness(value)
            for syllable in ("பு", "டி", "சு", "ரி", "யு", "பூ", "கி", "மி"):
                glyph_id, advance, _, _ = self.shape(syllable)[0]
                width = self.hb_font.get_glyph_extents(glyph_id).width
                self.assertEqual(advance, 2 * CELL)
                if value == 0:
                    self.assertGreater(width, 2 * advance / 3, syllable)
                else:
                    self.assertGreater(width, 0.60 * advance, syllable)
                    self.assertLess(width, 0.78 * advance, syllable)

    def test_consonant_proportions(self):
        # Measure the body between the vowel marks in the final outline.
        for text, minimum in (("மொ", 1010), ("கோ", 1060), ("சோ", 1060), ("பொ", 960), ("தொ", 1010)):
            with self.subTest(text=text):
                _, (leading, body, trailing), _ = self.contours(text)
                self.assertGreaterEqual(body[2] - body[0], minimum)
                self.assertGreaterEqual(body[0] - leading[2], 60)
                self.assertGreaterEqual(trailing[0] - body[2], 96)
                self.assertGreaterEqual(trailing[2] - trailing[0], 430)
        for text in ("மெ", "டே", "பே", "ரே"):
            _, (sign, body), _ = self.contours(text)
            self.assertGreaterEqual(body[2] - body[0], 1090, text)
            self.assertGreaterEqual(body[0] - sign[2], 92, text)
        for text in ("ட", "ப", "ம", "ய", "ர", "டி", "பு", "மு"):
            glyph, _, _ = self.contours(text)
            self.assertGreaterEqual(glyph.yMax, 1236, text)

    def test_body_beside_vowels(self):
        # A full two-cell outline can still hide a squeezed consonant beside
        # an oversized sign. Measure the two parts independently.
        for text in ("கை", "மை", "வை", "ணை", "ளை"):
            with self.subTest(text=text):
                _, (sign, base), _ = self.contours(text)
                plain, _, _ = self.contours(text[0])
                self.assertGreaterEqual(sign[2] - sign[0], 840)
                self.assertGreaterEqual(base[0] - sign[2], 64)
                self.assertGreaterEqual(base[2] - base[0], plain.xMax - plain.xMin)
                self.assertLessEqual(base[2] - base[0], 1.2 * (plain.xMax - plain.xMin))
        for text in ("சா", "பா", "ணா", "ளா"):
            with self.subTest(text=text):
                _, (base, bar), _ = self.contours(text)
                self.assertGreaterEqual(bar[0] - base[2], 175)
                self.assertGreaterEqual(base[2] - base[0], 1060)
                self.assertLessEqual(base[2] - base[0], 1400)
                self.assertGreaterEqual(bar[2] - bar[0], 650)
                self.assertLessEqual(bar[2] - bar[0], 900)

    def test_short_i_projection(self):
        # The post of short i should have room to the right of the base.
        # Isolate the arch contour so it cannot mask a narrow projection.
        for text in ("ணி", "னி", "ஹி", "ஸி", "மி", "கி", "தி", "லி", "க்ஷி"):
            with self.subTest(text=text):
                glyph, _, _ = self.contours(text)
                ends = glyph.endPtsOfContours
                start, stop = (
                    (0, ends[0] + 1) if text == "லி" else (ends[-2] + 1, len(glyph.coordinates))
                )
                base = glyph.coordinates[:start] + glyph.coordinates[stop:]
                edge = max(x for x, _ in base)
                self.assertGreaterEqual(glyph.xMax - edge, 500)
                self.assertLessEqual(glyph.xMax - edge, 570)
                self.assertGreaterEqual(edge - min(x for x, _ in base), 1200)
                if text in ("ணி", "னி", "ஹி", "ஸி"):
                    self.assertLessEqual(edge - min(x for x, _ in base), 1680)

    def test_one_cell_proportions(self):
        # Dense forms should use more of their cell than the open bars.
        for text in ("த", "ம", "ழ", "ண", "ணீ", "ஞ", "ஷ", "ஹ", "கீ"):
            glyph, _, _ = self.contours(text)
            self.assertGreaterEqual(glyph.xMax - glyph.xMin, 1090, text)
            self.assertGreaterEqual(glyph.xMin, 20, text)
            self.assertLessEqual(glyph.xMax, CELL - 72, text)
        for text in ("ட", "ட்", "ர", "ர்"):
            glyph, _, _ = self.contours(text)
            self.assertGreaterEqual(glyph.xMax - glyph.xMin, 980, text)
            self.assertLessEqual(glyph.xMax - glyph.xMin, 1050, text)

    def test_pixel_adjustments(self):
        # Compare the compiled programs to their source and interpolate the
        # touched points. The last four TrueType points set the metrics and
        # must never be used to change an outline's width on the grid.
        table = adjustments(self.style)
        self.assertEqual(set(table), {s for s, _ in forms() if "ஃ" <= s[0] <= "ஹ"})
        limits = self.font["maxp"]
        for text, sizes in table.items():
            glyph, outside, counters = self.contours(text)
            compiled = glyph.program.getBytecode()
            self.assertEqual(compiled, instructions(glyph, sizes).getBytecode(), text)
            self.assertLessEqual(len(compiled), limits.maxSizeOfInstructions)
            self.assertNotIn(20, sizes)  # 12 pt at 125% already has good clearance.
            for ppem, adjustment in sizes.items():
                with self.subTest(text=text, ppem=ppem):
                    self.assertGreaterEqual(ppem, 12)
                    self.assertLessEqual(abs(adjustment.inset), 48)
                    self.assertLessEqual(abs(adjustment.offset), 18)
                    coords = glyph.coordinates
                    deltas = [None] * len(coords)
                    for delta, indices in references(glyph, adjustment).items():
                        self.assertLessEqual(len(indices) + 1, limits.maxStackElements)
                        for i in indices:
                            self.assertGreaterEqual(i, 0)
                            self.assertLess(i, len(coords))
                            self.assertIsNone(deltas[i])
                            deltas[i] = delta, 0
                    metrics = [(0, 0)] * 4
                    moves = iup_delta(
                        deltas + metrics, [*coords, *metrics], list(glyph.endPtsOfContours)
                    )
                    fitted = deepcopy(glyph)
                    for i, (x, y) in enumerate(coords):
                        fitted.coordinates[i] = x + moves[i][0] * 32 / ppem, y
                    fitted.recalcBounds(None)
                    self.assertGreaterEqual(fitted.xMin, glyph.xMin)
                    self.assertLessEqual(fitted.xMax, glyph.xMax)
                    path = pathops.Path()
                    fitted.draw(path.getPen(), None)
                    parts = list(pathops.simplify(path).contours)
                    self.assertEqual(len(parts), len(outside) + len(counters))
                    self.assertEqual(sum(c.clockwise for c in parts), len(counters))

    def test_split_vowel_clearance(self):
        for text, minimum in (
            ("ரௌ", 670),
            ("ளௌ", 780),
            ("ணௌ", 930),
            ("னௌ", 825),
            ("மௌ", 700),
            ("ழௌ", 700),
            ("ஷொ", 1060),
            ("க்ஷௌ", 1780),
            ("க்ஷொ", 1850),
            ("க்ஷோ", 1960),
        ):
            with self.subTest(text=text):
                _, (left, body, right), counters = self.contours(text)
                self.assertGreaterEqual(body[2] - body[0], minimum)
                self.assertGreaterEqual(body[0] - left[2], 60)
                self.assertGreaterEqual(right[0] - body[2], 60 if text == "ணௌ" else 72)
                inner = [c for c in counters if body[0] < c.bounds[0] < body[2]]
                if text.startswith("க்ஷ"):
                    self.assertEqual(len(inner), 5)
                    for loop in inner:
                        self.check_counter(loop, 183, 270, 45000)
                if text == "ஷொ":
                    (top,) = (c for c in inner if c.bounds[1] > 600)
                    self.check_counter(top, 170, 300, 43000)
                if text in ("மௌ", "ழௌ"):
                    (arch,) = inner
                    self.check_counter(arch, 158, 770, 110000)

    def test_compact_outlines(self):
        # Only these two-cell forms should change. Check the topology of
        # the interpolated curves, including counters and separate pieces.
        groups = {
            "ா": "டர",
            "ி": "கஙசஜடதநபமயரறலளழவ",
            "ு": "கஙசஞடதநபமயரறலழவ",
            "ூ": "கஙசடபமயரழவ",
        }
        ids = {
            base + sign: self.shape(base + sign)[0][0]
            for sign, bases in groups.items()
            for base in bases
        }
        varied = {name for name, data in self.font["gvar"].variations.items() if data}
        self.assertEqual(len(varied), 43)
        self.assertEqual(varied, {self.order[i] for i in ids.values()})
        original = {}
        previous = {}
        for value in (0, 25, 50, 75, 100):
            glyphs = self.set_compactness(value)
            for text, gid in ids.items():
                with self.subTest(text=text, compactness=value):
                    (row,) = self.shape(text)
                    self.assertEqual(row[:2], (gid, 2 * CELL))
                    name = self.order[gid]
                    contours = pathops.simplify(outline(glyphs, name)).contours
                    topology = sorted(c.clockwise for c in contours)
                    e = self.hb_font.get_glyph_extents(gid)
                    if value:
                        self.assertLess(e.width, previous[text])
                    previous[text] = e.width
                    signature = (topology, e.y_bearing, e.height)
                    self.assertEqual(signature, original.setdefault(text, signature))
                    if text == "பு":
                        widths = {0: 2088, 25: 1776, 50: 1464, 75: 1296, 100: 1128}
                        self.assertAlmostEqual(e.width, widths[value], delta=1)
            self.assertEqual(
                self.shape("code.py 123 ௧௨௩ 𑿐"),
                self.shape("code.py 123 ௧௨௩ 𑿐", dist=False),
            )

    def test_compact_spacing(self):
        samples = (ROOT / "examples/compact.txt").read_text(encoding="utf-8").split()
        samples += (ROOT / "examples/proportions.txt").read_text(encoding="utf-8").split()
        samples += (ROOT / "examples/clarity.txt").read_text(encoding="utf-8").split()
        samples += (ROOT / "examples/widths.txt").read_text(encoding="utf-8").split()
        expected = {
            0: (42, 30, -18, 0),
            25: (170, 30, -66, 0),
            50: (298, 30, -114, 0),
            75: (296, 54, -168, 0),
            100: (294, 78, -222, 0),
        }
        for value, offsets in expected.items():
            self.set_compactness(value)
            # Both neighbours approach the shrinking letter. Leave the
            # final consonant aligned with the right edge of the word.
            self.assertEqual(tuple(p[2] for p in self.shape("கபுகக")), offsets)
            for word in samples + ["([புபு])", "பு" * 30 + '..."', "டூடி.டி", "கிண்டி.txt"]:
                run = self.shape(word)
                self.assertEqual(run, self.shape(word, kern=False))
                self.assertEqual(
                    [x[:2] for x in run], [x[:2] for x in self.shape(word, dist=False)]
                )
                pen, right = 0, -1
                for gid, advance, dx, _ in run:
                    self.assertLess(abs(dx), CELL / 2, word)
                    e = self.hb_font.get_glyph_extents(gid)
                    if e.width:
                        left = pen + dx + e.x_bearing
                        self.assertGreater(left, right, word)
                        right = left + e.width
                    pen += advance / CELL * SMALL_CELL
            self.assertEqual(self.shape("கிண்டி.txt")[-3:], self.shape("txt"))

    def test_ring_clearance(self):
        records = self.font["GPOS"].table.FeatureList.FeatureRecord
        above = [i for r in records if r.FeatureTag == "abvm" for i in r.Feature.LookupListIndex]
        spacing = [i for r in records if r.FeatureTag == "dist" for i in r.Feature.LookupListIndex]
        self.assertGreater(min(above), max(spacing))
        for value in (0, 25, 50, 75, 100):
            glyphs = self.set_compactness(value)
            for text, cells in forms():
                if not "அ" <= text[0] <= "ஹ" or text == "இ":
                    continue
                with self.subTest(text=text, compactness=value):
                    base, mark = self.shape(text + "ஂ")
                    x = base[1] + mark[2] - base[2]
                    ring = outline(glyphs, self.order[mark[0]], x, mark[3])
                    ink = outline(glyphs, self.order[base[0]])
                    self.assertGreaterEqual(ring.bounds[0], 0)
                    self.assertLessEqual(ring.bounds[2], cells * CELL)
                    overlap = pathops.op(ink, ring, pathops.PathOp.INTERSECTION)
                    self.assertEqual(overlap.area, 0)
                    for prefix in ("கீ", "புபுபு", "டிடிடி", "கிகிகி"):
                        prev, current, attached, after = self.shape(prefix + text + "ஂஅ")[-4:]
                        self.assertEqual(current[1] + attached[2] - current[2], x)
                        e = self.hb_font.get_glyph_extents(prev[0])
                        end = prev[2] + e.x_bearing + e.width - prev[1] / CELL * SMALL_CELL
                        start = (
                            cells * SMALL_CELL
                            + after[2]
                            + self.hb_font.get_glyph_extents(after[0]).x_bearing
                        )
                        self.assertGreater(current[2] + ring.bounds[0], end)
                        self.assertLess(current[2] + ring.bounds[2], start)

    def test_word_spacing(self):
        actual = tuple(p[2] for p in self.shape("புதுப்பிப்பு"))
        self.assertEqual(actual, self.balanced_offsets)
        for word in ("தமிழில்", "எழுதுகிறேன்", "தமிழ்நாடு", "கிகி", "புதுப்பிப்பு", "குறிப்பு"):
            with self.subTest(word=word):
                positioned = self.shape(word)
                self.assertEqual(positioned, self.shape(word, kern=False))
                plain = self.shape(word, dist=False)
                self.assertEqual([p[:2] for p in positioned], [p[:2] for p in plain])
                self.assertTrue(all(p[2] == 0 for p in plain))
                self.assertEqual(
                    self.shape(word + " " + word), positioned + self.shape(" ") + positioned
                )
        self.assertTrue(all(p[2] == 0 for p in self.shape("வணக்கம்")))
        self.set_compactness(0)
        self.assertEqual(tuple(p[2] for p in self.shape("புதுப்பிப்பு")), self.offsets)

    def test_bounded_spacing(self):
        # Exercise the middle of a long word as well as both boundaries.
        for text, cells in forms():
            with self.subTest(text=text):
                run = self.shape(text * 12 + "...")
                self.assertEqual(len(run), 15)
                self.assertEqual(sum(p[1] for p in run), (12 * cells + 3) * CELL)
                self.assertEqual(len(set(run[3:9])), 1)
                end = -1
                pen = 0
                for glyph_id, advance, dx, _ in run:
                    self.assertLess(abs(dx), CELL // 2)
                    glyph = self.font["glyf"][self.order[glyph_id]]
                    self.assertGreater(pen + dx + glyph.xMin, end)
                    end = pen + dx + glyph.xMax
                    pen += advance
                self.assertLessEqual(end, pen)
        repeated = self.shape("பு" * 80)
        self.assertEqual(len(repeated), 80)
        # The last form now uses the space inside its own cells. Check both
        # boundaries, including the maximum shift at the start of the word.
        self.assertEqual((repeated[0][2], repeated[-1][2]), (594, 192))
        self.assertEqual(len(set(repeated[3:-3])), 1)
        self.set_compactness(0)
        wide = self.shape("பு" * 80)
        self.assertEqual((wide[0][2], wide[-1][2]), (114, 48))

    def test_sample_letter_spacing(self):
        for value, maximum, mean, small in ((0, 0.23, 0.16, 0.125), (50, 0.40, 0.212, 0.34)):
            with self.subTest(compactness=value):
                self.set_compactness(value)
                self.check_letter_spacing(maximum, mean, small)

    def check_letter_spacing(self, maximum, mean, small):
        # Shape each word separately so a Latin prompt cannot set the script
        # for the entire line. Measure only adjacent, non-numeric Tamil forms.
        letters = {self.shape(text)[0][0] for text, _ in forms() if not text[0].isdecimal()}
        sample = (ROOT / "examples" / "strokes.txt").read_text(encoding="utf-8")
        gaps = []
        for word in sample.split():
            run = self.shape(word)
            for left, right in pairwise(run):
                if left[0] in letters and right[0] in letters:
                    a = self.hb_font.get_glyph_extents(left[0])
                    b = self.hb_font.get_glyph_extents(right[0])
                    end = left[2] + a.x_bearing + a.width
                    start = right[2] + b.x_bearing
                    gaps.append(left[1] + start - end)
                    rounded = left[1] // CELL * SMALL_CELL + start - end
                    self.assertGreater(rounded, 0, word)
                    self.assertLess(rounded, CELL * small, word)
        self.assertEqual(len(gaps), 101)
        self.assertLess(max(gaps), maximum * CELL)
        self.assertLess(sum(gaps) / len(gaps), mean * CELL)

    def test_punctuation(self):
        word = "குறிப்பு"
        letters = self.shape(word)
        for suffix in (".", ",", ":", ";", "...", "?!", '!"', "?”", "’", "…", ")]}", '..."'):
            with self.subTest(suffix=suffix):
                line = self.shape(word + suffix)
                self.assertEqual(line[: len(letters)], letters)
                marks = line[len(letters) :]
                self.assertEqual(len(marks), len(suffix))
                shift = marks[0][2]
                if suffix[0] in "?…":
                    self.assertEqual(shift, 0)
                else:
                    self.assertLess(shift, 0)
                self.assertEqual([p[1:] for p in marks], [(CELL, shift, 0)] * len(marks))
                self.assertEqual(line, self.shape(word + suffix, kern=False))
        for separator in (" ", "123", "௧௨௩", "a"):
            self.assertEqual(
                self.shape(word + separator + "."), letters + self.shape(separator + ".")
            )
        self.assertEqual(self.shape(word + ".txt")[-3:], self.shape("txt"))
        self.assertEqual(self.shape(word + "," + word), self.shape(word + ",") + letters)

    def test_grouped_punctuation_inset(self):
        # Keep the same spacing between the marks, whichever one comes first.
        for suffix in ("...", '!"', "?!", "!?", '...")', "।", "॥", "’", "…"):
            with self.subTest(suffix=suffix):
                run = self.shape("வணக்கம்" + suffix)
                shifts = [p[2] for p in run[-len(suffix) :]]
                regular = {".": 300, "!": 300, "।": 300, "’": 272, "॥": 208}
                bold = {".": 288, "!": 288, "।": 300, "’": 240, "॥": 112}
                expected = -(regular if self.weight == 400 else bold).get(suffix[0], 0)
                self.assertEqual(shifts[:4], [expected] * min(4, len(suffix)))
                self.assertTrue(all(dx == 0 for dx in shifts[4:]))
                self.assertEqual(
                    self.shape("file" + suffix), self.shape("file") + self.shape(suffix)
                )

    def test_opening_punctuation(self):
        word = "வணக்கம்"
        for prefix in ("(", "[", "{", "‘", "‹", "([", "([‘", "({[[‘"):
            with self.subTest(prefix=prefix):
                line = self.shape(prefix + word)
                marks = line[: len(prefix)]
                dx = marks[-1][2]
                self.assertGreater(dx, 0)
                self.assertLessEqual(dx, CELL // 4)
                self.assertEqual([m[2] for m in marks[-4:]], [dx] * min(4, len(prefix)))
                self.assertTrue(all(m[2] == 0 for m in marks[:-4]))
                self.assertEqual(line[len(prefix) :], self.shape(word))
                self.assertEqual(
                    self.shape(prefix + "file"), self.shape(prefix) + self.shape("file")
                )
                self.assertEqual(
                    self.shape(prefix + " " + word), self.shape(prefix + " ") + self.shape(word)
                )

    def test_rounded_grid_endings(self):
        # The ellipsis and W reach particularly close to their left edge.
        glyf = self.font["glyf"]
        for text, cells in grid_entries():
            for ending in ".,!:;'’।?…”\")]}॥W":
                first, last = self.shape(text + ending)
                right = first[2] + glyf[self.order[first[0]]].xMax
                left = cells * SMALL_CELL + last[2] + glyf[self.order[last[0]]].xMin
                self.assertGreater(left, right, text + ending)

    def test_word_end_gap(self):
        # Windows Terminal may shape a period separately from the Tamil word.
        # Bound the gap both with and without shared punctuation positioning.
        glyf = self.font["glyf"]
        dot = glyf[self.font.getBestCmap()[ord(".")]]
        samples = ROOT / "examples" / "word-endings.txt"
        lines = samples.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 46)
        self.assertEqual(len(set(lines)), 46)
        expected = {}
        for line in lines:
            self.assertTrue(line.endswith("."))
            word = line[:-1]
            glyph_id, advance, dx, _ = self.shape(word)[-1]
            gap = advance - dx - glyf[self.order[glyph_id]].xMax + dot.xMin
            joined = gap + self.shape(line)[-1][2]
            self.assertGreater(joined, 0, word)
            self.assertLess(joined, gap, word)
            self.assertLess(joined, 0.30 * CELL, word)
            self.assertLess(gap, 0.52 * CELL, word)
            expected[line] = gap, joined
        for value in (0, 25, 75, 100):
            self.set_compactness(value)
            for line in lines:
                gid, advance, dx, _ = self.shape(line[:-1])[-1]
                e = self.hb_font.get_glyph_extents(gid)
                gap = advance - dx - e.x_bearing - e.width + dot.xMin
                joined = gap + self.shape(line)[-1][2]
                self.assertEqual((gap, joined), expected[line], (line, value))

    def test_tamil_numerals_isolate_adjacent_words(self):
        digits = "௦௧௨௩௪௫௬௭௮௯"
        self.assertEqual([p[1:] for p in self.shape(digits)], [(CELL, 0, 0)] * 10)
        for glyph_id, *_ in self.shape(digits):
            glyph = self.font["glyf"][self.order[glyph_id]]
            self.assertAlmostEqual(glyph.xMin, CELL - glyph.xMax, delta=1)
            self.assertLess(glyph.xMax, SMALL_CELL)
        part = self.shape("கிகி")
        self.assertEqual(self.shape("கிகி" + digits + "கிகி"), part + self.shape(digits) + part)

    def test_ascii_grid(self):
        self.assertTrue(self.font["head"].flags & 8)
        self.assertEqual(self.font["OS/2"].sxHeight, 1060)
        self.assertEqual(self.font["OS/2"].sCapHeight, 1420)
        text = "".join(chr(c) for c in range(32, 127))
        result = self.shape(text)
        self.assertEqual(len(result), len(text))
        for glyph_id, advance, dx, dy in result:
            self.assertNotEqual(glyph_id, 0)
            self.assertEqual((advance, dx, dy), (CELL, 0, 0))

    def test_layout_tags_are_sorted(self):
        for tag in ("GSUB", "GPOS"):
            records = self.font[tag].table.FeatureList.FeatureRecord
            tags = [r.FeatureTag for r in records]
            self.assertEqual(tags, sorted(tags))


class RegularTests(FaceChecks, unittest.TestCase):
    style = "Regular"
    full_name = "Tamil Terminal Mono"
    weight = 400
    offsets = (63, 33, 45, 60, 42, 48)
    balanced_offsets = (352, 89, 261, 256, 394, 192)


class BoldTests(FaceChecks, unittest.TestCase):
    style = "Bold"
    full_name = "Tamil Terminal Mono Bold"
    weight = 700
    offsets = (49, 18, 51, 60, 42, 48)
    balanced_offsets = (338, 74, 267, 256, 394, 192)


class SupplementTests(unittest.TestCase):
    def test_bold_keeps_symbol_details(self):
        fonts = ROOT / "fonts"
        with (
            TTFont(fonts / "TamilTerminalMono-Regular.ttf") as regular,
            TTFont(fonts / "TamilTerminalMono-Bold.ttf") as bold,
        ):
            for cp in sorted(SUPPLEMENT):
                with self.subTest(symbol=chr(cp)):
                    light, heavy = [
                        silhouette(font, font.getBestCmap()[cp]) for font in (regular, bold)
                    ]
                    self.assertGreater(heavy.area, light.area * 1.1)
                    self.assertEqual(
                        sorted(c.clockwise for c in light.contours),
                        sorted(c.clockwise for c in heavy.contours),
                    )
                    holes = sorted(c.area for c in light.contours if c.clockwise)
                    dark_holes = sorted(c.area for c in heavy.contours if c.clockwise)
                    for a, b in zip(holes, dark_holes, strict=True):
                        self.assertGreater(b, a * 0.4)


if __name__ == "__main__":
    unittest.main(verbosity=2)
