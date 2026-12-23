"""Check both distributed faces directly with FontTools and HarfBuzz."""

import unicodedata
import unittest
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
        self.assertEqual(name.getDebugName(5), "Version 1.100")
        self.assertEqual(name.getDebugName(6), self.path.stem)
        self.assertAlmostEqual(self.font["head"].fontRevision, 1.1, places=4)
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
        for line in (ROOT / "examples" / "sample.txt").read_text(encoding="utf-8").splitlines():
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
                self.assertEqual((advance, dx, dy), (cells * CELL, 0, 0))
                glyph = glyf[self.order[glyph_id]]
                self.assertNotEqual(glyph.numberOfContours, 0)
                self.assertGreaterEqual(glyph.xMin, 0)
                self.assertLessEqual(glyph.xMax, advance)
                self.assertGreaterEqual(glyph.yMin, self.font["hhea"].descent)
                self.assertLessEqual(glyph.yMax, self.font["hhea"].ascent)
                # A contextual offset must never make the following form
                # start before the current outline ends.
                pair = self.shape(text + "அ")
                self.assertEqual(len(pair), 2)
                self.assertLess(glyph.xMax, advance + pair[1][2])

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

    def test_word_spacing(self):
        self.assertEqual(tuple(p[2] for p in self.shape("தமிழில்")), self.offsets)
        for word in ("தமிழில்", "எழுதுகிறேன்", "தமிழ்நாடு", "கிகி"):
            with self.subTest(word=word):
                positioned = self.shape(word)
                self.assertEqual(positioned, self.shape(word, kern=False))
                plain = self.shape(word, dist=False)
                self.assertEqual([p[:2] for p in positioned], [p[:2] for p in plain])
                self.assertTrue(any(p[2] < 0 for p in positioned))
                self.assertTrue(all(p[2] == 0 for p in plain))
                self.assertEqual(
                    self.shape(word + " " + word), positioned + self.shape(" ") + positioned
                )
        self.assertTrue(all(p[2] == 0 for p in self.shape("வணக்கம்")))

    def test_bounded_lookback(self):
        repeated = self.shape("கி" * 80)
        self.assertEqual(len(repeated), 80)
        self.assertEqual(repeated[40][2], 40 * repeated[1][2])
        self.assertEqual(len(set(repeated[40:])), 1)
        self.assertLess(repeated[-1][2], 0)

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
    offsets = (0, 0, -680, -1360)


class BoldTests(FaceChecks, unittest.TestCase):
    style = "Bold"
    full_name = "Tamil Terminal Mono Bold"
    weight = 700
    offsets = (0, 0, -440, -880)


if __name__ == "__main__":
    unittest.main(verbosity=2)
