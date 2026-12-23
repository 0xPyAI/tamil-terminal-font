# Building Tamil Terminal Mono

Install the [prebuilt font](../fonts/TamilTerminalMono-Regular.ttf) to use it. These steps are for contributors working on the typeface.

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

The build writes `fonts/TamilTerminalMono-Regular.ttf`. Use `--output PATH` to create a separate copy for comparison. The test and packaging scripts always read the file in `fonts/`. Packaging runs the tests again and creates the TTF, ZIP and checksums in `dist/`.

## Sources

[build.py](../tools/build.py) downloads two variable fonts from [google/fonts at ba5b6e5](https://github.com/google/fonts/tree/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl) and checks the SHA-256 of each before building. To work offline, save those exact files under the names below and pass `--sources DIRECTORY` to the build.

| Upstream file | Local name |
| --- | --- |
| [Cascadia Mono](https://raw.githubusercontent.com/google/fonts/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl/cascadiamono/CascadiaMono%5Bwght%5D.ttf) | `cascadiamono.ttf` |
| [Noto Sans Tamil](https://raw.githubusercontent.com/google/fonts/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl/notosanstamil/NotoSansTamil%5Bwdth,wght%5D.ttf) | `notosanstamil.ttf` |

Both inputs are distributed under the [SIL Open Font License 1.1](../OFL.txt). Keep the license and copyright notices with redistributed files. The derivative has its own family and PostScript names.

## How spacing works

1. Cascadia Mono Regular establishes a 1,200-unit cell on a 2,048-unit em. The build retains the original Latin outlines, hints and vertical metrics.
2. [fit.py](../tools/fit.py) shapes 348 Tamil forms from Noto Sans Tamil. It varies width and weight to fit each outline to its measured number of cells. Substitutions in the OpenType `psts` feature combine multi-glyph forms after Tamil shaping.
3. [spacing.py](../tools/spacing.py) measures unused horizontal space. OpenType `kern` lookups move following glyphs to the left within a word, looking back at most 16 glyphs. The advances still add up to the full cell count. The space saved inside the word can remain at its end.
4. The build merges the faces, sorts layout features, embeds the license and fixes the file timestamps for reproducible output.

## Verification

[The test suite](../tools/test_font.py) checks metadata, coverage, glyph bounds, advances, decomposed vowels, positioning, ASCII spacing and feature order. The [sample](../examples/sample.txt) is suitable for visual comparison.

For version 1.0.0 we also tested the TTF privately on Windows with DirectWrite and GDI. The Windows Terminal renderer was exercised with Direct2D and Direct3D 11, including 10 pt at 96 dpi, 16 pt at 120 dpi and 20 pt at 192 dpi. These native checks are separate from the Python test suite.
