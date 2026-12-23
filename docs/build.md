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
2. [fit.py](../tools/fit.py) shapes 348 Tamil forms starting at weight 400 for Regular or 700 for Bold. Single-cell forms use Noto Sans Tamil's condensed design. Where a multi-cell form leaves room, the build selects a wider drawing on Noto's `wdth` axis. For பு, டி, சு, ரி, யு and பூ it also lengthens horizontal strokes while preserving stem thickness. The OpenType `psts` feature combines multi-glyph forms after vowel reordering.
3. The fitter measures unused width in 40-unit steps. After merging both fonts, [spacing.py](../tools/spacing.py) uses the Indic `dist` feature to centre each form and draw its nearest three neighbours on each side closer by 20, 8 and 3 units per step. A form contributes at most 11 steps, so the largest shift is 561 units, under half a cell. All advances still add up to whole cells. Spaces and digits stop the adjustment.
4. When the renderer shapes punctuation with Tamil, up to four consecutive closing marks follow the preceding letter as a group. A separately shaped period stays in its own cell. Colour and style changes can also split a run.
5. The build sets the weight and style flags for one family, sorts layout features, embeds the license and fixes the file timestamps for reproducible output.

Tamil Cells Regular and Bold were visual references. The build requires only the two pinned sources above.

## Verification

[The test suite](../tools/test_font.py) checks both weights for style linking, coverage, decomposed vowels, long runs, punctuation, Tamil digits, ASCII spacing and feature order. It shapes all 121,104 ordered pairs of fitted forms per weight and checks their ink bounds and total advances. The [sample](../examples/sample.txt) is suitable for visual comparison.

For version 1.2.0, DirectWrite selected both weights without simulating Bold. Separate Windows Terminal renderer tests covered Direct2D and Direct3D 11 at seven size and scaling combinations from 10 pt at 96 dpi to 20 pt at 192 dpi. The ASCII sample matched the corresponding Cascadia Mono weight pixel for pixel. These native checks run separately from the Python test suite.

## Spacing comparison

The Windows Terminal renderer drew the [same four lines](../examples/spacing.txt) in Regular at 16 pt and 125% display scaling, with 16 × 31 pixel cells. Watch the period after எழுதுகிறேன் and the position of the English extension in தமிழில்.txt.

**1.1.0**

![Version 1.1.0 with wide gaps before punctuation](spacing-1.1.png)

**1.2.0 with default settings**

![Version 1.2.0 with closer punctuation and the same English and digit columns](spacing-1.2.png)

**1.2.0 with `"features": { "liga": 1 }` in the font settings**

![Version 1.2.0 with closing punctuation positioned together with Tamil](spacing-1.2-liga.png)

The gaps below are the distances in pixels between the right edge of the last Tamil glyph and the left edge of the period, measured from the renderer's glyph positions and ink bounds. Other sizes and renderers can give different results.

| Text | 1.1.0 | 1.2.0 default | 1.2.0 with `liga` enabled explicitly |
| --- | ---: | ---: | ---: |
| எழுதுகிறேன். | 34.3 | 7.5 | 6.7 |
| புதுப்பிப்பு. | 61.4 | 12.6 | 8.8 |
| கிண்டி. | 32.0 | 10.1 | 6.8 |
| உலகு. | 17.5 | 9.7 | 7.8 |
| வணக்கம். | 7.0 | 7.0 | 7.0 |
