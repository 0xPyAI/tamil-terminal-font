"""Check both distributed faces directly with FontTools and HarfBuzz."""

import unicodedata
import unittest
from itertools import product
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
CELL = 1200
# Terminal rounds each cell to seven pixels at 9.5 pt, 96 dpi. The outlines
# and their placement offsets still scale at the original fractional size.
SMALL_CELL = 7 * 2048 / (9.5 * 96 / 72)
TAMIL = {cp for cp in range(0x0B80, 0x0C00) if unicodedata.category(chr(cp)) != "Cn"}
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
        self.assertEqual(name.getDebugName(5), "Version 1.300")
        self.assertEqual(name.getDebugName(6), self.path.stem)
        self.assertAlmostEqual(self.font["head"].fontRevision, 1.3, places=4)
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
        for sample in ("sample.txt", "spacing.txt", "readability.txt", "word-endings.txt"):
            for line in (ROOT / "examples" / sample).read_text(encoding="utf-8").splitlines():
                self.assertTrue(all(ord(c) in cmap for c in line))

    def test_tamil_form_widths_and_outlines(self):
        entries = list(forms())
        self.assertEqual(len(entries), 348)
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
        for (left, a), (right, b) in product(forms(), repeat=2):
            text = left + right
            pen, end, small_end = 0, -1, -1
            for glyph_id, advance, dx, dy in self.shape(text):
                self.assertNotEqual(glyph_id, 0, text)
                self.assertEqual(dy, 0, text)
                self.assertLessEqual(abs(dx), CELL // 2, text)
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
                    self.assertLessEqual(abs(dx), CELL // 2)
                    glyph = self.font["glyf"][self.order[glyph_id]]
                    self.assertGreater(pen + dx + glyph.xMin, end)
                    end = pen + dx + glyph.xMax
                    pen += advance
                self.assertLessEqual(end, pen)
        repeated = self.shape("பு" * 80)
        self.assertEqual(len(repeated), 80)
        self.assertGreater(repeated[0][2], 0)
        self.assertLess(repeated[-1][2], 0)
        self.assertEqual(len(set(repeated[3:-3])), 1)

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
        for text, cells in forms():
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
            self.assertLess(joined, 0.34 * CELL, word)
            self.assertLess(gap, 0.60 * CELL, word)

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
    offsets = (43, 11, -4, 19, -3, 15)


class BoldTests(FaceChecks, unittest.TestCase):
    style = "Bold"
    full_name = "Tamil Terminal Mono Bold"
    weight = 700
    offsets = (25, -11, 14, 26, 0, 15)


if __name__ == "__main__":
    unittest.main(verbosity=2)
