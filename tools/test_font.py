"""Check both distributed faces directly with FontTools and HarfBuzz."""

import unicodedata
import unittest
from itertools import pairwise, product
from pathlib import Path

import pathops
import uharfbuzz as hb
from fontTools.ttLib import TTFont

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
        self.assertEqual(name.getDebugName(5), "Version 1.400")
        self.assertEqual(name.getDebugName(6), self.path.stem)
        for designer in ("Aaron Bell", "Jelle Bosma", "Ek Type"):
            self.assertIn(designer, name.getDebugName(9))
        self.assertAlmostEqual(self.font["head"].fontRevision, 1.4, places=4)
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
        self.assertNotIn("fvar", self.font)

    def test_coverage(self):
        cmap = self.font.getBestCmap()
        self.assertTrue(TAMIL.issubset(cmap))
        self.assertEqual(len(TAMIL), 72)
        for sample in ("sample", "spacing", "readability", "word-endings", "strokes", "supplement"):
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
        def contours(text):
            glyph_id = self.shape(text)[0][0]
            outlines = list(silhouette(self.font, self.order[glyph_id]).contours)
            holes = sorted(c.area for c in outlines if c.clockwise)
            return len(outlines) - len(holes), holes

        # Three small loops must stay open with or without a pulli.
        for text, parts in (("ண", 1), ("ண்", 2)):
            pieces, holes = contours(text)
            self.assertEqual((pieces, len(holes)), (parts, 3))
            self.assertGreater(min(holes), 32000 if self.weight == 400 else 22000)
        self.assertEqual(len(contours("ஸீ")[1]), 2 if self.weight == 400 else 3)
        self.assertEqual(contours("ஞு")[0], 1 if self.weight == 400 else 2)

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
                self.assertGreaterEqual(glyph.xMin, CELL - SMALL_CELL)
                self.assertLessEqual(glyph.xMax + dx, cells * SMALL_CELL)
                self.assertGreaterEqual(glyph.yMin, self.font["hhea"].descent)
                self.assertLessEqual(glyph.yMax, self.font["hhea"].ascent)

    def test_all_form_pairs(self):
        # Some pairs become one glyph (e.g. க் + ஷ). Check the total width
        # and the ink bounds of the actual shaped run in either case.
        glyf = self.font["glyf"]
        for (left, a), (right, b) in product(grid_entries(), repeat=2):
            text = left + right
            pen, end, small_end = 0, -1, -1
            for glyph_id, advance, dx, dy in self.shape(text):
                self.assertNotEqual(glyph_id, 0, text)
                self.assertEqual(dy, 0, text)
                self.assertLessEqual(abs(dx), CELL // 10, text)
                glyph = glyf[self.order[glyph_id]]
                self.assertGreater(pen + dx + glyph.xMin, end, text)
                end = pen + dx + glyph.xMax
                small_pen = pen // CELL * SMALL_CELL
                self.assertGreater(small_pen + dx + glyph.xMin, small_end, text)
                small_end = small_pen + dx + glyph.xMax
                pen += advance
            self.assertEqual(pen, (a + b) * CELL, text)
            self.assertLessEqual(end, pen, text)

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
        # These used to occupy as little as 38% of their two cells.
        for syllable in ("பு", "டி", "சு", "ரி", "யு", "பூ", "கி", "மி"):
            glyph_id, advance, _, _ = self.shape(syllable)[0]
            glyph = self.font["glyf"][self.order[glyph_id]]
            self.assertEqual(advance, 2 * CELL)
            self.assertGreater(glyph.xMax - glyph.xMin, 2 * advance / 3, syllable)

    def test_word_spacing(self):
        self.assertEqual(tuple(p[2] for p in self.shape("புதுப்பிப்பு")), self.offsets)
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
                    self.assertLessEqual(abs(dx), CELL // 4)
                    glyph = self.font["glyf"][self.order[glyph_id]]
                    self.assertGreater(pen + dx + glyph.xMin, end)
                    end = pen + dx + glyph.xMax
                    pen += advance
                self.assertLessEqual(end, pen)
        repeated = self.shape("பு" * 80)
        self.assertEqual(len(repeated), 80)
        # The last form now uses the space inside its own cells. Check both
        # boundaries, including the maximum shift at the start of the word.
        self.assertEqual((repeated[0][2], repeated[-1][2]), (102, 24))
        self.assertEqual(len(set(repeated[3:-3])), 1)

    def test_sample_letter_spacing(self):
        # Shape each word separately so a Latin prompt cannot set the script
        # for the entire line. Measure only adjacent, non-numeric Tamil forms.
        letters = {self.shape(text)[0][0] for text, _ in forms() if not text[0].isdecimal()}
        glyf = self.font["glyf"]
        sample = (ROOT / "examples" / "strokes.txt").read_text(encoding="utf-8")
        gaps = []
        for word in sample.split():
            run = self.shape(word)
            for left, right in pairwise(run):
                if left[0] in letters and right[0] in letters:
                    end = left[2] + glyf[self.order[left[0]]].xMax
                    start = right[2] + glyf[self.order[right[0]]].xMin
                    gaps.append(left[1] + start - end)
                    rounded = left[1] // CELL * SMALL_CELL + start - end
                    self.assertGreater(rounded, 0, word)
                    self.assertLess(rounded, CELL / 8, word)
        self.assertEqual(len(gaps), 101)
        self.assertLess(max(gaps), 0.23 * CELL)
        self.assertLess(sum(gaps) / len(gaps), 0.16 * CELL)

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
                expected = -240 if suffix[0] in ".!।’" else 0
                self.assertEqual(shifts[:4], [expected] * min(4, len(suffix)))
                self.assertTrue(all(dx == 0 for dx in shifts[4:]))
                self.assertEqual(
                    self.shape("file" + suffix), self.shape("file") + self.shape(suffix)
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
    offsets = (63, 30, 42, 54, 30, 36)


class BoldTests(FaceChecks, unittest.TestCase):
    style = "Bold"
    full_name = "Tamil Terminal Mono Bold"
    weight = 700
    offsets = (49, 13, 46, 54, 30, 36)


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
