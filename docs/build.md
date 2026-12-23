# Building Tamil Terminal Mono

Install the [prebuilt fonts](../fonts/) to use Tamil Terminal Mono. These steps are for contributors working on the typeface.

## Rebuild from source

Run these commands from the repository root in PowerShell with Python 3.14. The build uses only the two pinned Python packages in [requirements.txt](../requirements.txt).

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe tools/build.py
.\.venv\Scripts\python.exe tools/test_font.py
.\.venv\Scripts\python.exe tools/package.py
```

On macOS or Linux, create the environment with `python3.14 -m venv .venv` and use `.venv/bin/python` for the remaining commands.

The build writes both weights to `fonts/`. Use `--output-dir DIRECTORY` to build a separate pair, or `--output PATH` for just the Regular face. The test and packaging scripts always read both files in `fonts/`. Packaging runs the tests again and creates both TTFs, a ZIP and checksums in `dist/`.

## Sources

[build.py](../tools/build.py) downloads two variable fonts from [google/fonts at ba5b6e5](https://github.com/google/fonts/tree/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl) and checks the SHA-256 of each before building. To work offline, save those exact files under the names below and pass `--sources DIRECTORY` to the build.

| Upstream file | Local name |
| --- | --- |
| [Cascadia Mono](https://raw.githubusercontent.com/google/fonts/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl/cascadiamono/CascadiaMono%5Bwght%5D.ttf) | `cascadiamono.ttf` |
| [Noto Sans Tamil](https://raw.githubusercontent.com/google/fonts/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl/notosanstamil/NotoSansTamil%5Bwdth,wght%5D.ttf) | `notosanstamil.ttf` |

Both inputs are distributed under the [SIL Open Font License 1.1](../OFL.txt). Keep the license and copyright notices with redistributed files. The derivative has its own family and PostScript names.

## How spacing works

1. Cascadia Mono sets a 1,200-unit cell on a 2,048-unit em. Each weight retains the corresponding Latin outlines, hints and line metrics.
2. [fit.py](../tools/fit.py) shapes 348 Tamil forms starting at weight 400 for Regular or 700 for Bold. The build uses wider drawings on Noto Sans Tamil's `wdth` axis where space permits. For பு, டி, சு, ரி, யு and பூ it lengthens horizontal strokes while preserving stem thickness. Other narrow multi-cell forms can expand by up to 18%. The weight adjustment for compressed forms stops at 760 to keep small loops open.
3. Windows Terminal rounds cell widths to whole pixels. At 12 pt and 96 dpi the ideal 9.375 pixels become 9, costing 48 design units per cell. At 9.5 pt the loss exceeds 68 units. The fitter reserves 72 units on the left and 72 per cell on the right so wide forms such as those in **இப்போது** have enough room.
4. The OpenType `psts` feature combines multi-glyph forms after vowel reordering. [marks.py](../tools/marks.py) restores each pulli to its original width for the selected weight. The Tamil anusvara (U+0B82) has zero advance. Above-base anchors place the ring clear of vowel loops, and **இஂ** has a dedicated drawing with a lower arch.
5. [spacing.py](../tools/spacing.py) uses the Indic `dist` feature to distribute spare width in 40-unit steps. Each step shifts a form 22 units to the right and draws the nearest three neighbours on each side closer by 18, 7 and 3 units. Spaces and digits stop the adjustment. The advances still add up to whole cells.
6. When the renderer shapes closing punctuation together with Tamil, up to four marks follow the preceding letter as a group. A narrow first mark such as a period brings the group another 240 units closer. With at most seven steps per form, the largest possible shift is 562 units, under half a cell. A separately shaped period stays in its own cell. Colour and style changes can also split a run.
7. The build sets the weight and style flags for one family, sorts layout features, embeds the license and fixes the file timestamps for reproducible output.

Tamil Cells Regular and Bold were visual references. The build requires only the two pinned sources above.

## Verification

[The 40 tests](../tools/test_font.py) cover style linking, Unicode coverage, decomposed vowels, long runs, punctuation, Tamil digits, ASCII spacing and feature order. Each weight is checked for all 121,104 ordered pairs of fitted forms at nominal and rounded cell widths, 24 pulli outlines and 325 forms with an added anusvara. The [sample](../examples/sample.txt) is suitable for visual comparison.

For 1.3.0, DirectWrite selected both installed weights without fallback or simulation across all 348 forms. Separate Windows Terminal renderer tests covered Direct2D and Direct3D 11 at nine size and scaling combinations from 9.5 pt at 96 dpi to 20 pt at 192 dpi. The ASCII sample matched the corresponding Cascadia Mono weight pixel for pixel. These native checks run separately from the Python test suite.

All 72 tested consonant and split-vowel combinations gave the same glyphs and positions in composed and decomposed text. The independent vowel **ஔ** and its decomposition **ஔ** shape alike in HarfBuzz, but Windows Terminal allocated one cell to the former and two to the latter. The font supplies blank, zero-advance glyphs for U+200B and U+200C. It leaves U+200D to the system shaper to avoid extra dotted circles at Tamil word endings. Windows may still show a dotted circle for a mark directly after a pulli.

## Spacing comparison

### Pulli at 12 pt and 100% scaling

Look at **ண்**, **ன்** and **ள்** in the second line of this [Regular sample](../examples/readability.txt). The dot on **ண்** grew from 108 to 228 design units in Regular and from 129 to 277 in Bold. Its centre stays over the same part of the letter.

**1.2.0**

![Regular in 1.2.0 with narrow pulli dots](readability-1.2.png)

**1.3.0**

![Regular in 1.3.0 with full-width pulli dots on the consonants](readability-1.3.png)

### Word endings at 16 pt and 125% scaling

The Windows Terminal renderer drew the [same four lines](../examples/spacing.txt) in Regular at 16 pt and 125% display scaling, with 16 × 31 pixel cells. Watch the period after எழுதுகிறேன் and the position of the English extension in தமிழில்.txt.

**1.2.0 with default settings**

![Version 1.2.0 with closer punctuation and the same English and digit columns](spacing-1.2.png)

**1.3.0 with default settings**

![Version 1.3.0 with adjusted vowel widths, dot size and word spacing](spacing-1.3.png)

**1.3.0 with `"features": { "liga": 1 }` in the font settings**

![Version 1.3.0 with closing punctuation positioned together with Tamil](spacing-1.3-liga.png)

The gaps below are the distances in pixels between the right edge of the last Tamil glyph and the left edge of the period, measured from the renderer's glyph positions and ink bounds. Other sizes and renderers can give different results.

| Text | 1.2.0 default | 1.3.0 default | 1.3.0 with `liga` enabled explicitly |
| --- | ---: | ---: | ---: |
| எழுதுகிறேன். | 7.5 | 7.3 | 4.1 |
| புதுப்பிப்பு. | 12.6 | 9.0 | 5.6 |
| கிண்டி. | 10.1 | 8.6 | 5.4 |
| அரிசி. | 13.7 | 9.9 | 5.9 |
| இப்போது. | 10.6 | 9.0 | 5.6 |
| சென்னை. | 6.9 | 8.5 | 5.4 |
| **Mean of 46 words** | **10.0** | **8.5** | **5.2** |

The extra room for rounded cells can widen some gaps. With default settings, 38 of the [46 Regular word endings](../examples/word-endings.txt) moved closer and eight moved farther away. In Bold the average went from 8.26 to 7.87 pixels, or 4.66 with `liga` enabled explicitly. That option also draws the period in **தமிழில்.txt** toward the Tamil word. The English extension stays in the same columns.

Earlier comparisons include [1.1.0](spacing-1.1.png) and [1.2.0 with explicit `liga`](spacing-1.2-liga.png).
