"""Check both distributed faces directly with FontTools and HarfBuzz."""

import unicodedata
import unittest
from itertools import product
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
CELL = 1200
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
        self.assertEqual(name.getDebugName(5), "Version 1.200")
        self.assertEqual(name.getDebugName(6), self.path.stem)
        self.assertAlmostEqual(self.font["head"].fontRevision, 1.2, places=4)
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
        for sample in ("sample.txt", "spacing.txt"):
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
                self.assertGreaterEqual(glyph.xMin, 0)
                self.assertLessEqual(glyph.xMax + dx, advance)
                self.assertGreaterEqual(glyph.yMin, self.font["hhea"].descent)
                self.assertLessEqual(glyph.yMax, self.font["hhea"].ascent)

    def test_all_form_pairs(self):
        # Some pairs become one glyph (e.g. க் + ஷ). Check the total width
        # and the ink bounds of the actual shaped run in either case.
        glyf = self.font["glyf"]
        for (left, a), (right, b) in product(forms(), repeat=2):
            text = left + right
            pen, end = 0, -1
            for glyph_id, advance, dx, dy in self.shape(text):
                self.assertNotEqual(glyph_id, 0, text)
                self.assertEqual(dy, 0, text)
                self.assertLessEqual(abs(dx), CELL // 2, text)
                glyph = glyf[self.order[glyph_id]]
                self.assertGreater(pen + dx + glyph.xMin, end, text)
                end = pen + dx + glyph.xMax
                pen += advance
            self.assertEqual(pen, (a + b) * CELL, text)
            self.assertLessEqual(end, pen, text)

    def test_decomposed_vowels(self):
        for consonant in CONSONANTS:
            for vowel in "ொோௌ":
                word = consonant + vowel
                decomposed = unicodedata.normalize("NFD", word)
                with self.subTest(word=word):
                    self.assertNotEqual(word, decomposed)
                    self.assertEqual(self.shape(word), self.shape(decomposed))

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

    def test_word_end_gap(self):
        # Windows Terminal may shape a period separately from the Tamil word.
        # Bound the gap both with and without shared punctuation positioning.
        glyf = self.font["glyf"]
        dot = glyf[self.font.getBestCmap()[ord(".")]]
        for word in ("தமிழில்", "எழுதுகிறேன்", "குறிப்பு", "கிண்டி", "உலகு", "புதுப்பிப்பு"):
            glyph_id, advance, dx, _ = self.shape(word)[-1]
            gap = advance - dx - glyf[self.order[glyph_id]].xMax + dot.xMin
            joined = gap + self.shape(word + ".")[-1][2]
            self.assertGreater(joined, 0, word)
            self.assertLessEqual(joined, gap, word)
            self.assertLess(joined, 0.55 * CELL, word)
            self.assertLess(gap, 0.8 * CELL, word)

    def test_tamil_numerals_isolate_adjacent_words(self):
        digits = "௦௧௨௩௪௫௬௭௮௯"
        self.assertEqual([p[1:] for p in self.shape(digits)], [(CELL, 0, 0)] * 10)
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
    offsets = (332, -13, 38, 170, 37, 113)


class BoldTests(FaceChecks, unittest.TestCase):
    style = "Bold"
    full_name = "Tamil Terminal Mono Bold"
    weight = 700
    offsets = (189, -156, 15, 105, 120, 156)


if __name__ == "__main__":
    unittest.main(verbosity=2)
