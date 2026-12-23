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

The build writes both weights to `fonts/`. Use `--output-dir DIRECTORY` to build a separate pair, or `--output PATH` for just the Regular face. The test and packaging scripts always read the file in `fonts/`. Packaging runs the tests again and creates both TTFs, a ZIP and checksums in `dist/`.

## Sources

[build.py](../tools/build.py) downloads two variable fonts from [google/fonts at ba5b6e5](https://github.com/google/fonts/tree/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl) and checks the SHA-256 of each before building. To work offline, save those exact files under the names below and pass `--sources DIRECTORY` to the build.

| Upstream file | Local name |
| --- | --- |
| [Cascadia Mono](https://raw.githubusercontent.com/google/fonts/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl/cascadiamono/CascadiaMono%5Bwght%5D.ttf) | `cascadiamono.ttf` |
| [Noto Sans Tamil](https://raw.githubusercontent.com/google/fonts/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl/notosanstamil/NotoSansTamil%5Bwdth,wght%5D.ttf) | `notosanstamil.ttf` |

Both inputs are distributed under the [SIL Open Font License 1.1](../OFL.txt). Keep the license and copyright notices with redistributed files. The derivative has its own family and PostScript names.

## How spacing works

1. Cascadia Mono sets a 1,200-unit cell on a 2,048-unit em. Each weight retains the corresponding Latin outlines, hints and line metrics.
2. [fit.py](../tools/fit.py) shapes 348 Tamil forms at the condensed end of the Noto Sans Tamil width axis. It starts at weight 400 for Regular or 700 for Bold. It narrows the complete form only when needed and compensates for thin strokes. Substitutions in the OpenType `psts` feature combine multi-glyph forms after vowel reordering.
3. [spacing.py](../tools/spacing.py) measures how much room each form leaves in its cells. It uses the Indic `dist` feature to move following forms left within the same word, looking back at most 40 glyphs. Each lookup contributes one bit of the adjustment in 40-unit steps. The advances still add up to whole cells. Digits and spaces stop the adjustment, and the terminal can leave extra space at the word boundary.
4. The build merges the faces, sets the weight and style flags for one family, sorts layout features, embeds the license and fixes the file timestamps for reproducible output.

Tamil Cells Regular and Bold were visual references. The build requires only the two pinned sources above.

## Verification

[The test suite](../tools/test_font.py) checks both weights for style linking, metadata, coverage, glyph bounds, advances, decomposed vowels, positioning, Tamil digits, ASCII spacing and feature order. The [sample](../examples/sample.txt) is suitable for visual comparison.

For version 1.1.0, DirectWrite selected both weights without simulating Bold. Separate Windows Terminal renderer tests covered Direct2D and Direct3D 11 at seven font size and display scaling combinations from 10 pt at 96 dpi to 20 pt at 192 dpi. We checked all 348 forms in each weight and compared the ASCII output with the matching Cascadia Mono weight. These native checks run separately from the Python test suite.
