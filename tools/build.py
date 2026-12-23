"""Build the regular TrueType face from two pinned, OFL-licensed fonts."""

import argparse
import hashlib
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

from fontTools.merge import Merger
from fontTools.otlLib.maxContextCalc import maxCtxFont
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
FAMILY = "Tamil Terminal Mono"
PS_NAME = "TamilTerminalMono-Regular"
PROJECT = "https://github.com/0xPyAI/tamil-terminal-font"
DEFAULT_FONT = ROOT / "fonts" / f"{PS_NAME}.ttf"
REVISION = "ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9"
SOURCES = {
    "cascadiamono": (
        "CascadiaMono%5Bwght%5D.ttf",
        "78864a1b4d03767a44731454a6f24c6b7d6e93fb5f62932860eb02e409cd50cb",
    ),
    "notosanstamil": (
        "NotoSansTamil%5Bwdth,wght%5D.ttf",
        "aa3a9b321f4b0bb2c40203ffbde9af89713227866e0e13f76e5b9eeea727cf88",
    ),
}


def get_source(family, local, tmp):
    filename, expected = SOURCES[family]
    if local is None:
        url = f"https://raw.githubusercontent.com/google/fonts/{REVISION}/ofl/{family}/{filename}"
        with urllib.request.urlopen(url, timeout=60) as response:
            data = response.read()
    else:
        data = (local / f"{family}.ttf").read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"SHA-256 mismatch for {family}")
    path = tmp / f"{family}.ttf"
    path.write_bytes(data)
    return path


def sort_features(table):
    """Merge emits one block of features per script. OpenType expects tag order."""
    languages = []
    for record in table.ScriptList.ScriptRecord:
        if record.Script.DefaultLangSys is not None:
            languages.append(record.Script.DefaultLangSys)
        languages.extend(lang.LangSys for lang in record.Script.LangSysRecord)

    used = {index for lang in languages for index in lang.FeatureIndex}
    used.update(lang.ReqFeatureIndex for lang in languages if lang.ReqFeatureIndex != 0xFFFF)
    features = table.FeatureList.FeatureRecord
    indices = sorted(used, key=lambda i: (features[i].FeatureTag, i))
    new_index = {old: new for new, old in enumerate(indices)}
    table.FeatureList.FeatureRecord = [features[i] for i in indices]
    table.FeatureList.FeatureCount = len(indices)
    for lang in languages:
        lang.FeatureIndex = sorted(new_index[i] for i in lang.FeatureIndex)
        if lang.ReqFeatureIndex != 0xFFFF:
            lang.ReqFeatureIndex = new_index[lang.ReqFeatureIndex]


def finish(font, primary):
    license_text = (ROOT / "OFL.txt").read_text(encoding="utf-8").strip()
    credits = license_text.split("\n\nThis Font Software")[0]
    names = font["name"]
    names.names.clear()
    for key, value in {
        0: credits,
        1: FAMILY,
        2: "Regular",
        3: f"1.000;NONE;{PS_NAME}",
        4: FAMILY,
        5: "Version 1.000",
        6: PS_NAME,
        8: "Tamil Terminal Mono contributors",
        9: "Based on designs by Aaron Bell and Jelle Bosma - Monotype Design Team",
        10: "Cascadia Mono with Tamil glyphs adapted from Noto Sans Tamil for Windows Terminal.",
        11: PROJECT,
        13: license_text,
        14: "https://openfontlicense.org/open-font-license-official-text/",
    }.items():
        names.setName(value, key, 3, 1, 0x0409)

    font.recalcTimestamp = False
    head = font["head"]
    head.created = head.modified = 3880828800  # 2026-12-23 UTC, in seconds since 1904
    head.fontRevision = 1.0
    # Keep the primary font's integer pixel sizing for its TrueType hints.
    # The merger otherwise drops bit 3 when adding unhinted Tamil outlines.
    head.flags = (head.flags & ~8) | (primary["head"].flags & 8)
    font["post"].isFixedPitch = 1
    font["post"].formatType = 3.0
    os2 = font["OS/2"]
    os2.achVendID = "NONE"
    os2.sxHeight = primary["OS/2"].sxHeight
    os2.sCapHeight = primary["OS/2"].sCapHeight
    os2.xAvgCharWidth = font["hmtx"][font.getBestCmap()[ord("0")]][0]
    os2.usWeightClass = 400
    os2.panose.bProportion = 9
    os2.recalcUnicodeRanges(font)
    for tag in ("GPOS", "GSUB"):
        sort_features(font[tag].table)
    os2.usMaxContext = maxCtxFont(font)


def build(sources, output):
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        mono = get_source("cascadiamono", sources, tmp)
        tamil = get_source("notosanstamil", sources, tmp)
        latin = tmp / "latin.ttf"
        with TTFont(mono) as font:
            instantiateVariableFont(font, {"wght": 400}, inplace=True)
            for tag in ("STAT", "DSIG"):
                if tag in font:
                    del font[tag]
            font.save(latin)
        fitted = tmp / "fitted.ttf"
        spaced = tmp / "spaced.ttf"
        python = [sys.executable, "-X", "utf8"]
        subprocess.run([*python, TOOLS / "fit.py", tamil, mono, fitted], check=True)
        subprocess.run([*python, TOOLS / "spacing.py", fitted, tamil, spaced], check=True)
        with TTFont(latin) as primary, Merger().merge([str(latin), str(spaced)]) as result:
            finish(result, primary)
            output.parent.mkdir(parents=True, exist_ok=True)
            result.save(output)
    print(f"{hashlib.sha256(output.read_bytes()).hexdigest()}  {output.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sources",
        type=Path,
        help="Directory with cascadiamono.ttf and notosanstamil.ttf for offline builds",
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_FONT)
    args = parser.parse_args()
    build(args.sources, args.output)
