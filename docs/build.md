# Building Tamil Terminal Mono

Install the [prebuilt fonts](../fonts/) to use Tamil Terminal Mono. These steps are for contributors working on the typeface.

## Rebuild from source

Run these commands from the repository root in PowerShell with Python 3.14. The build uses the three pinned Python packages in [requirements.txt](../requirements.txt).

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe tools/build.py
.\.venv\Scripts\python.exe tools/test_font.py
.\.venv\Scripts\python.exe tools/package.py
```

On macOS or Linux, create the environment with `python3.14 -m venv .venv` and use `.venv/bin/python` for the remaining commands.

The build writes both weights to `fonts/`. Use `--output-dir DIRECTORY` to build a separate pair, or `--output PATH` for just the Regular face. The test and packaging scripts always read both files in `fonts/`. Packaging runs the tests again and creates both TTFs, a ZIP and checksums in `dist/`.

Open [Preview.html](../Preview.html) from the local checkout or from the extracted ZIP. It loads the bundled Regular and Bold files, offers sample text in both weights and shows the Terminal profile settings for the selected `TAML` value. The preview runs in the browser and uses pixels for sizing. Use Windows Terminal itself to check point sizes, cell rounding and punctuation.

## Sources

[build.py](../tools/build.py) downloads two variable fonts and one static font from [google/fonts at ba5b6e5](https://github.com/google/fonts/tree/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl) and checks the SHA-256 of each before building. To work offline, save those exact files under the names below and pass `--sources DIRECTORY` to the build.

| Upstream file | Local name |
| --- | --- |
| [Cascadia Mono](https://raw.githubusercontent.com/google/fonts/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl/cascadiamono/CascadiaMono%5Bwght%5D.ttf) | `cascadiamono.ttf` |
| [Noto Sans Tamil](https://raw.githubusercontent.com/google/fonts/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl/notosanstamil/NotoSansTamil%5Bwdth,wght%5D.ttf) | `notosanstamil.ttf` |
| [Noto Sans Tamil Supplement](https://raw.githubusercontent.com/google/fonts/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl/notosanstamilsupplement/NotoSansTamilSupplement-Regular.ttf) | `notosanstamilsupplement.ttf` |

All three inputs are distributed under the [SIL Open Font License 1.1](../OFL.txt). Keep the license and copyright notices with redistributed files. The derivative has its own family and PostScript names.

## How spacing works

1. Cascadia Mono sets a 1,200-unit cell on a 2,048-unit em. Each weight retains the corresponding Latin outlines, hints and line metrics.
2. [fit.py](../tools/fit.py) shapes 348 Tamil forms starting at weight 400 for Regular or 700 for Bold. It selects a width on Noto Sans Tamil's `wdth` axis and combines horizontal and vertical coordinates from compatible weights. This keeps the vertical strokes of compressed letters visible without filling in small loops. **ஸீ** and Bold **ஞு** keep their original joins. The straight bars in **ட**, **ப**, **ர** and their pulli forms extend without changing the stem or dot thickness.
3. Windows Terminal rounds cell widths to whole pixels. At 12 pt and 96 dpi the ideal 9.375 pixels become 9, costing 48 design units per cell. At 9.5 pt the loss exceeds 68 units. The fitter starts with a 72-unit left margin and reserves 72 units per cell on the right. [proportions.py](../tools/proportions.py) uses up to 52 units of the left margin for wider bowls and balances the base with its signs. It preserves the trailing margin for rounding.
4. The OpenType `psts` feature combines multi-glyph forms after vowel reordering. [vowels.py](../tools/vowels.py) redraws the loop of **ீ** independently of the compressed body. It keeps the original joins and places the loop of **டீ** inside the base. [marks.py](../tools/marks.py) restores the pulli width and attaches the zero-advance anusvara (U+0B82). **இஂ** has a dedicated lower arch. In DirectWrite the `abvm` lookup must run after spacing so a ring follows the final position of its base.
5. [spacing.py](../tools/spacing.py) starts with the wide drawings, which leave at most 96 spare units beyond the rounding allowance. At narrower widths the Indic `dist` feature shares the extra space with up to three preceding letters and two following letters. The last letter keeps its right edge in the same place. Spaces, digits and symbols stop the adjustment.
6. When the renderer shapes Tamil together with punctuation, up to four opening or closing marks move together. The nearest mark sets the initial inset, up to a quarter of a cell. Opening punctuation can also move towards a narrower first or second letter. A separately shaped period stays in its own cell. Colour and style changes can split a run.
7. [supplement.py](../tools/supplement.py) fits each of the 51 [Tamil Supplement symbols](https://www.unicode.org/Public/UCD/latest/charts/nameslist/11fc0/) to one cell. The source supplies only Regular. The build uses Skia PathOps to expand strokes for Bold and compensate for compression in dense symbols. It reduces the expansion if rounding would merge separate parts, close a loop or shrink an opening too far.
8. [compact.py](../tools/compact.py) adds a `TAML` axis to each weight. The default and compact drawings refit 43 two-cell forms using Noto's `wdth` at 74. At the default, the first eight levels each remove 44 units of width. Each further level removes 68 units, shortening the longest bars. The compact endpoint removes 80 units per level throughout. Both weights share the levels. The default drawing moves 14 units to the right per level so it needs less adjustment inside a word. The **ஂ** anchors over **டு** and **டூ** move with the arch. All advances stay fixed.
9. [gridfit.py](../tools/gridfit.py) compiles [small-size adjustments](../tools/gridfit.txt) for 326 Tamil forms into TrueType instructions. Each row lists horizontal insets in 1/64 pixel for each weight. At the specified pixels per em, the rasterizer moves the left and right extremes of each contour and interpolates the points between them. A few counters need an additional shift. The programs leave the metric points alone. At 12 pt and 125% scaling (20 pixels per em) the original curves already have room and no adjustment runs. Software that ignores horizontal hints uses those curves at every size.
10. The build sets the weight and style flags for one family, sorts layout features, embeds the license and fixes the file timestamps for reproducible output.

Tamil Cells Regular and Bold were visual references. The build requires only the three pinned sources above.

### Fitting small loops

The clear space inside a stroke is called a counter. At small sizes, scaling a whole letter can reduce a counter to less than one pixel. [outlines.py](../tools/outlines.py) lets the fitter replace individual contours while retaining the rest of the drawing.

- [signs.py](../tools/signs.py) draws the vowels to the left of the base and the right part of **ௌ** and **ஔ**. The stroke and counter widths vary separately with the available space.
- [vowels.py](../tools/vowels.py) also handles the independent vowels, including the crossing below **இ** and the tail that distinguishes **ஓ** from **ஒ**.
- [nasals.py](../tools/nasals.py) spaces the repeated bowls of **ண** and **ன**. [bowls.py](../tools/bowls.py) refits patterns shared by **க**, **ச**, **த**, several numerals and the curls in **ஞ**, **வ**, **ல** and **ள**.
- [grantha.py](../tools/grantha.py) fits **ஜ**, **ஶ**, **ஷ**, **ஸ**, **ஹ** and **க்ஷ**. It adjusts the upper loop in **ஷொ** separately from the lower loop and makes room for the right-hand curl of **ஹூ**.
- [details.py](../tools/details.py) enlarges small openings in **ௐ**, accounting signs and the Tamil Supplement. It reserves a band around neighbouring strokes and checks the number of separate shapes and openings after rounding.

The contour order and landmarks in these routines refer to the pinned Noto Sans Tamil source. When updating that source, check the joins at a large size as well as the openings at terminal sizes.

## Verification

[The 91 tests](../tools/test_font.py) cover style linking, Unicode coverage, stroke widths, openings, decomposed vowels, long runs, punctuation, Tamil digits, ASCII spacing and feature order. Each weight is checked for all 159,201 ordered pairs of the 348 forms and 51 symbols at `TAML` 0, 25, 50, 75 and 100, using both nominal and rounded cells. The suite also checks 101 adjacent pairs in [Tamil words](../examples/strokes.txt), 24 pulli outlines, 25 long i loops, 241 counters in side vowel signs, 325 forms with an added anusvara and the period gaps in 46 [word endings](../examples/word-endings.txt). It measures the consonant and its signs separately and checks that the compiled hints keep openings intact.

For 1.9.0, DirectWrite selected both installed weights without fallback or simulation across all 399 entries. Separate Windows Terminal renderer tests covered Direct2D and Direct3D 11 at 13 size and scaling combinations from 9.5 pt at 96 dpi to 20 pt at 192 dpi. The ASCII sample matched the corresponding Cascadia Mono weight pixel for pixel. These native checks run separately from the Python test suite.

All 72 tested consonant and split-vowel combinations gave the same glyphs and positions in composed and decomposed text. The independent vowel **ஔ** and its decomposition **ஔ** shape alike in HarfBuzz, but Windows Terminal allocated one cell to the former and two to the latter. The font supplies blank, zero-advance glyphs for U+200B and U+200C. It leaves U+200D to the system shaper to avoid extra dotted circles at Tamil word endings. Windows may still show a dotted circle for a mark directly after a pulli.

## Letter widths

The [same eight lines](../examples/widths.txt) below use 12 pt and the default `TAML` setting in Windows Terminal's renderer. Look at **கை** and **மொ** on the first and third lines, **புதுப்பிப்பு** on the fifth and **ணீ** on the seventh.

| 125% scaling · 12 × 23 px cells | 1.8.0 | 1.9.0 |
| --- | --- | --- |
| Regular | ![Regular before at 125%](widths-1.8.png) | ![Regular with wider consonants and shorter bars](widths-1.9.png) |
| Bold | ![Bold before at 125%](widths-1.8-bold.png) | ![Bold with rebalanced signs](widths-1.9-bold.png) |

| 100% scaling · 9 × 19 px cells | 1.8.0 | 1.9.0 |
| --- | --- | --- |
| Regular | ![Regular before at 100%](widths-1.8-100.png) | ![Regular with separated strokes](widths-1.9-100.png) |
| Bold | ![Bold before at 100%](widths-1.8-bold-100.png) | ![Bold with separated strokes](widths-1.9-bold-100.png) |

Each cell is 1,200 design units. These widths measure the ink before grid fitting. Where a vowel sign takes a separate part of the drawing, the first five rows measure just the consonant.

| Measured part | Regular 1.8 → 1.9 | Bold 1.8 → 1.9 |
| --- | ---: | ---: |
| க in **கை** | 840 → 1,150 | 863 → 1,150 |
| ம in **மொ** | 826 → 1,027 | 774 → 1,013 |
| ள in **ளௌ** | 795 → 883 | 799 → 883 |
| ஷ in **ஷொ** | 983 → 1,065 | 1,007 → 1,087 |
| ண in **ணி** | 1,919 → 1,673 | 1,892 → 1,654 |
| **ணீ** | 1,056 → 1,092 | 1,056 → 1,108 |
| **பு** | 1,608 → 1,464 | 1,608 → 1,464 |
| **டி** | 1,686 → 1,542 | 1,704 → 1,560 |
| **ரி** | 1,648 → 1,532 | 1,648 → 1,532 |

The shorter base in **ணி** leaves more room for the arch and the right post. Across the 101 pairs in the [word sample](../examples/strokes.txt), the mean gap dropped from 253 to 228 units in Regular and from 246 to 219 in Bold. The largest gap was 476 units in Regular and 474 in Bold. A run of repeated two-cell letters such as **புபுபு** can still show larger gaps because the terminal reserves six columns.

At the default width, both Direct2D and Direct3D 11 preserved every [measured opening](#measuring-visible-openings) in the 326 Tamil letter forms across 33 size and scaling combinations. Each renderer passed 46,926 checks across the two weights. These include 710 openings in Regular and 712 in Bold at each setting. The test draws each form on its own. In running text, neighbouring strokes can still touch in very small cells.

At 12 pt and 125% scaling, all 399 entries including digits and historical symbols retained their openings in both weights. At 100% scaling, some small signs lost detail. Regular retained 802 of 820 openings and Bold retained 809 of 822.

<details>
<summary>All 33 settings for the 1.9.0 opening check</summary>

| Display scaling | Point sizes |
| --- | --- |
| 100% | 9.25, 9.5, 9.75, 10, 10.25, 10.75, 11, 11.25, 11.75, 12, 12.25, 12.75, 13, 13.25, 13.75, 14, 14.25, 14.75, 15.25, 15.75 |
| 125% | 11, 12, 13, 14, 16, 18 |
| 150% | 12, 13, 16 |
| 175% | 11, 15 |
| 200% | 13, 20 |

</details>

## Clarity at 12 pt

Compare the lower bowls of **ணீ**, the space on either side of **ள** in **ளௌ**, the upper loop in **ஷொ** and the curl in **ஹூ**. Windows Terminal's renderer drew the [same eight lines](../examples/clarity.txt) at 125% scaling with 12 × 23 pixel cells and the default width.

| Weight | 1.7.0 | 1.8.0 |
| --- | --- | --- |
| Regular | ![Regular before](clarity-1.7.png) | ![Regular with more room inside the letters](clarity-1.8.png) |
| Bold | ![Bold before](clarity-1.7-bold.png) | ![Bold with open vowel loops](clarity-1.8-bold.png) |

Look at **புதுப்பிப்பு** on line five. In 1.8.0 the ink in **பு** spanned 1,608 design units at the default width, up from 1,512 in 1.7.0. It still advanced by two columns. Across 101 adjacent pairs in the [word sample](../examples/strokes.txt), the mean gap fell from 273 to 253 units in Regular and from 266 to 246 in Bold. The largest gap fell from 571 to 477 in Regular and from 555 to 477 in Bold. A cell is 1,200 units wide. The gaps before periods stayed the same for all 46 word endings in both renderers at all 13 settings.

We also drew all 399 forms separately and [checked the openings](#measuring-visible-openings) against each outline. Each dark region could count only once. Both renderers gave the following results at 12 pt.

| Scaling | Regular 1.7.0 | Regular 1.8.0 | Bold 1.7.0 | Bold 1.8.0 |
| --- | --- | --- | --- | --- |
| 100% | 771 / 820 | 802 / 820 | 769 / 823 | 809 / 822 |
| 125% | 784 / 820 | 820 / 820 | 779 / 823 | 822 / 822 |

Bold has one fewer opening because the two strokes in **௶** now meet cleanly. A tiny triangular seam in 1.7.0 counted as a second opening. At 100% scaling, all openings in the 326 letter forms passed in both weights. Some small signs and historical symbols still lose detail at this size. A detected opening can be as small as one pixel, so compare the words as well as the counts.

## Letter proportions

Compare **முழு**, **மிதந்தது** and **புதுப்பிப்பு** in the [same sample](../examples/proportions.txt). Windows Terminal's renderer used 12 pt at 125% scaling, with 12 × 23 pixel cells. Both versions use their default settings.

| Regular in 1.6.0 | Regular in 1.7.0 |
| --- | --- |
| ![Wide two-column forms in 1.6](proportions-1.6.png) | ![The same poem with narrower strokes and roomier consonants in 1.7](proportions-1.7.png) |

**Bold in 1.7.0**

![The same sample in Bold at 12 pt](proportions-1.7-bold.png)

In 1.7.0 the default drawings narrowed **பு** from 2,088 to 1,512 design units in both weights. For **மொ**, the base expanded from 676 to 826 units in Regular and from 696 to 774 in Bold. [signs.py](../tools/signs.py) made space by using gaps inside the syllable and shortening the top bar of the trailing sign. The base got wider in 58 Regular and 43 Bold forms. These changes left the outside edges of the vowel signs in place.

The default right edge stayed fixed for all 399 isolated forms. In the renderer checks, all 46 words kept the same gap before a period as in 1.6 across both weights, both renderers and all nine settings. The small-loop check below still detected all 5,784 side-vowel openings across the 12 settings.

## Reading Tamil at small sizes

Compare the first line of the [reading sample](../examples/reading.txt), then look at **சென்னை**, **கண்ணன்** and **ஔவையார்**. Windows Terminal's renderer drew both versions with the default width and features. The drawings changed in 187 Regular and 229 Bold forms. The outer bounds, positions and advances stayed the same for all 399 entries in each weight.

**Bold at 12 pt and 100% scaling**

| 1.5.0 | 1.6.0 |
| --- | --- |
| ![Bold in 1.5 with filled loops in the vowel signs](reading-1.5-bold.png) | ![Bold in 1.6 with the small loops open](reading-1.6-bold.png) |

**Regular at 16 pt and 125% scaling**

![Regular in 1.5](reading-1.5-regular.png)

![Regular in 1.6](reading-1.6-regular.png)

### Measuring visible openings

The first check isolates **ெ**, **ே**, **ை**, **ொ**, **ோ** and **ௌ** on 24 consonant bases and includes the right-hand loop of **ஔ**. That gives 241 expected openings per weight and setting. Both Direct2D and Direct3D 11 gave the following counts.

| Weight | 1.5 at 12 pt, 96 dpi | 1.6 at 12 pt, 96 dpi | 1.5 across 12 settings | 1.6 across 12 settings |
| --- | ---: | ---: | ---: | ---: |
| Regular | 175 / 241 | 241 / 241 | 2,478 / 2,892 | 2,892 / 2,892 |
| Bold | 115 / 241 | 241 / 241 | 1,969 / 2,892 | 2,892 / 2,892 |

The settings were 9.5, 10, 11, 12, 13 and 14 pt at 96 dpi, 11, 14, 16 and 18 pt at 120 dpi, 16 pt at 144 dpi and 20 pt at 192 dpi. A separate Direct3D 11 check at 21 more settings, including fractional sizes, found 10,092 of 10,122 visible openings in 1.6, up from 7,682 in 1.5.

Across all 348 main Tamil forms, the Direct3D 11 count at 12 pt and 96 dpi rose from **1,081 to 1,442 out of 1,485** in both weights combined. That includes the vowel signs above and excludes the 51 Tamil Supplement symbols.

Each check renders one form per line, then looks for enclosed regions darker than the midpoint between the text and background. Pixels connect horizontally or vertically. Each expected counter needs a distinct region with a pixel centre within 1.1 pixels of the projected centre of its outline bounds. These counts measure one detail of the rendering. Display scaling, smoothing, nearby letters and other applications can change the result.

## Spacing comparison

### Long i at 12 pt and 100% scaling

Compare **நீர்**, **மீன்** and **வீடு** in the first line of the [Bold sample](../examples/vowels.txt). Look for the opening in **கீ** next to the dot in **க்** on the sixth line.

| 1.4.0 | 1.5.0 |
| --- | --- |
| ![Bold in 1.4 with small filled loops](vowels-1.4.png) | ![Bold in 1.5 with open loops](vowels-1.5.png) |

For each weight, the renderer drew the 25 long i forms in isolation at 12 size and scaling combinations. At 12 pt and 96 dpi the number of visible openings rose from 19 to 25 in Regular and from 2 to 25 in Bold. Across both weights and all 12 combinations, the count rose from **329 to 600 out of 600** in each renderer.

The check counted an opening when a dark region enclosed by the stroke had a pixel centre within 1.1 pixels of the expected loop centre. It used the midpoint between the foreground and background intensities and four-way pixel connectivity. The settings were 9.5, 10, 11, 12, 13 and 14 pt at 96 dpi, 11, 14, 16 and 18 pt at 120 dpi, 16 pt at 144 dpi and 20 pt at 192 dpi. This measures one detail under the tested rendering conditions. Other sizes and smoothing settings can look different.

### Tamil width

Windows Terminal's renderer drew the [width sample](../examples/compact.txt) at 15 pt and 125% scaling. These images use fixed instances of 1.9.0 Regular at each `TAML` setting. The middle image also matches the variable font with its default settings. In every row **பு** occupies two columns. The English filename and the two digit groups line up throughout.

**0 · Wide**

![Wide Tamil drawings](width-1.9-0.png)

**50 · Balanced, the default**

![Balanced Tamil drawings](width-1.9-50.png)

**100 · Compact**

![Compact Tamil drawings](width-1.9-100.png)

The [profile setting](../README.md#tamil-width) applies to either weight. The strongest setting leaves more space around narrow letters. [Earlier width comparison in 1.5](width-1.5.png).

### Punctuation in 1.5

These two captures show [Regular at 16 pt and 125% scaling](../examples/spacing.txt). The first uses the default settings. The second explicitly enables `liga`. The dot before `txt` moves with the Tamil word when the renderer groups them. The extension stays in its columns.

![Default punctuation in 1.5](spacing-1.5.png)

![Closer punctuation in 1.5 with explicit liga](spacing-1.5-liga.png)

Across [46 words ending in a period](../examples/word-endings.txt), the mean gap in pixels changed as follows. Both versions used their default letter widths.

| Weight | 1.4 default | 1.5 default | 1.4 explicit `liga` | 1.5 explicit `liga` |
| --- | ---: | ---: | ---: | ---: |
| Regular | 8.26 | 8.17 | 5.04 | 4.26 |
| Bold | 7.78 | 7.73 | 4.60 | 3.98 |

At these settings, the default gap decreased for 33 Regular and 28 Bold endings and stayed the same for the rest. With `liga` explicitly enabled it decreased for all 46 words in both weights. These are distances between glyph ink bounds, measured from the renderer's positions.

### Fractions and historical symbols at 16 pt and 125% scaling

The [same eight lines](../examples/supplement.txt) show all 51 symbols, first separated by spaces and then side by side. In 1.3.0 Windows used a fallback font on the test machine. Its wide signs ran into each other. With 1.4.0 the symbols stay inside their columns. Some of the most intricate signs are still hard to read at small sizes.

**1.3.0**

![Windows fallback symbols overlapping, especially on the last two lines](supplement-1.3.png)

**1.4.0**

![The same symbols fitted into individual cells, with the Tamil digits unchanged](supplement-1.4.png)

### Strokes and letter spacing

Compare **அண்ணா** and **கண்ணன்** in the [sample](../examples/strokes.txt). Across the three enclosed spaces in **ண**, the total open area in the font outline grew by 15% in Regular and 13% in Bold. The dot on **ண்** retains its 1.3.0 width.

**Regular at 16 pt and 125% scaling**

![Regular in 1.3.0](strokes-1.3.png)

![Regular in 1.4.0 with more open loops and more even strokes](strokes-1.4.png)

Across 101 adjacent pairs of Tamil letters in these lines, the average gap fell from 3.14 to 2.89 pixels. The widest gap went from 5.19 to 4.25 pixels. These measurements use the glyph positions and ink bounds reported by Windows Terminal's renderer, excluding digits and punctuation.

**Bold at 12 pt and 100% scaling**

| 1.3.0 | 1.4.0 |
| --- | --- |
| ![Bold before the stroke changes](bold-1.3.png) | ![Bold with lighter horizontal strokes in tightly packed letters](bold-1.4.png) |

### Pulli at 12 pt and 100% scaling

Look at **ண்**, **ன்** and **ள்** in the second line of this [Regular sample](../examples/readability.txt). The dot on **ண்** grew from 108 to 228 design units in Regular and from 129 to 277 in Bold. Its centre stays over the same part of the letter.

**1.2.0**

![Regular in 1.2.0 with narrow pulli dots](readability-1.2.png)

**1.3.0**

![Regular in 1.3.0 with full-width pulli dots on the consonants](readability-1.3.png)

### Word endings at 16 pt and 125% scaling

The Windows Terminal renderer drew the [same four lines](../examples/spacing.txt) in Regular at 16 pt and 125% display scaling, with 16 × 31 pixel cells. Watch the period after எழுதுகிறேன் and the position of the English extension in தமிழில்.txt.

**1.3.0 with default settings**

![Version 1.3.0 with adjusted vowel widths, dot size and word spacing](spacing-1.3.png)

**1.4.0 with default settings**

![Version 1.4.0 with the revised letter spacing](spacing-1.4.png)

**1.4.0 with `"features": { "liga": 1 }` in the font settings**

![Version 1.4.0 with closing punctuation positioned together with Tamil](spacing-1.4-liga.png)

The gaps below are the distances in pixels between the right edge of the last Tamil glyph and the left edge of the period, measured from the renderer's glyph positions and ink bounds. Other sizes and renderers can give different results.

| Text | 1.3.0 default | 1.4.0 default | 1.4.0 with `liga` enabled explicitly |
| --- | ---: | ---: | ---: |
| எழுதுகிறேன். | 7.33 | 7.20 | 4.07 |
| புதுப்பிப்பு. | 9.04 | 8.67 | 5.39 |
| கிண்டி. | 8.60 | 8.54 | 5.39 |
| அரிசி. | 9.93 | 8.82 | 5.39 |
| இப்போது. | 8.95 | 8.59 | 5.39 |
| சென்னை. | 8.51 | 8.51 | 5.39 |
| உலகு. | 8.51 | 8.56 | 5.39 |
| **Mean of 46 words** | **8.51** | **8.26** | **5.04** |

With default settings, the period moved closer in 35 of the [46 Regular word endings](../examples/word-endings.txt), stayed in the same position relative to the letter in eight and moved less than 0.06 pixels farther away in three. In Bold the average gap went from 7.87 to 7.78 pixels, or 4.60 with `liga` enabled explicitly. That option also draws the period in **தமிழில்.txt** toward the Tamil word. The English extension stays in the same columns.

Earlier comparisons include [1.1.0](spacing-1.1.png), [1.2.0](spacing-1.2.png), [1.2.0 with explicit `liga`](spacing-1.2-liga.png) and [1.3.0 with explicit `liga`](spacing-1.3-liga.png).
