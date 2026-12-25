"""Build Tamil Terminal Mono Regular and Bold from three pinned, OFL-licensed fonts."""

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

from compact import add_axis
from fontTools.merge import Merger
from fontTools.otlLib.maxContextCalc import maxCtxFont
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from gridfit import add_hints
from spacing import add_spacing
from supplement import add_supplement

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
FAMILY = "Tamil Terminal Mono"
RELEASE = "1.9.0"
VERSION = "1.900"  # TrueType version, shared by both styles.
STYLES = {"Regular": 400, "Bold": 700}
PROJECT = "https://github.com/0xPyAI/tamil-terminal-font"
DEFAULT_DIR = ROOT / "fonts"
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
    "notosanstamilsupplement": (
        "NotoSansTamilSupplement-Regular.ttf",
        "321ef3c69cd8b3859420164820f316f245772ab24a587ac35f484a7e18760071",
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


def finish(font, primary, style):
    ps_name = f"TamilTerminalMono-{style}"
    bold = style == "Bold"
    license_text = (ROOT / "OFL.txt").read_text(encoding="utf-8").strip()
    credits = license_text.split("\n\nThis Font Software")[0]
    names = font["name"]
    names.names.clear()
    for key, value in {
        0: credits,
        1: FAMILY,
        2: style,
        3: f"{VERSION};NONE;{ps_name}",
        4: f"{FAMILY} Bold" if bold else FAMILY,
        5: f"Version {VERSION}",
        6: ps_name,
        8: "Tamil Terminal Mono contributors",
        9: "Based on designs by Aaron Bell, Jelle Bosma - Monotype Design Team, and Ek Type",
        10: "Cascadia Mono with Noto Sans Tamil and Noto Sans Tamil Supplement adapted for Windows Terminal.",
        11: PROJECT,
        13: license_text,
        14: "https://openfontlicense.org/open-font-license-official-text/",
    }.items():
        names.setName(value, key, 3, 1, 0x0409)

    font.recalcTimestamp = False
    head = font["head"]
    head.created = head.modified = 3880828800  # 2026-12-23 UTC, in seconds since 1904
    head.fontRevision = float(VERSION)
    head.macStyle = int(bold)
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
    os2.usWeightClass = STYLES[style]
    os2.fsSelection = (primary["OS/2"].fsSelection & ~0x60) | (0x20 if bold else 0x40)
    os2.panose.bProportion = 9
    os2.recalcUnicodeRanges(font)
    for tag in ("GPOS", "GSUB"):
        sort_features(font[tag].table)
    os2.usMaxContext = maxCtxFont(font)


def build_style(mono, tamil, supplement, tmp, style, output):
    weight = STYLES[style]
    latin = tmp / f"latin-{style}.ttf"
    with TTFont(mono) as font:
        instantiateVariableFont(font, {"wght": weight}, inplace=True)
        for tag in ("STAT", "DSIG"):
            if tag in font:
                del font[tag]
        font.save(latin)
    fitted = tmp / f"tamil-{style}.ttf"
    spacing = tmp / f"spacing-{style}.json"
    subprocess.run(
        [
            sys.executable,
            "-X",
            "utf8",
            TOOLS / "fit.py",
            tamil,
            latin,
            fitted,
            spacing,
            str(weight),
        ],
        check=True,
    )
    with TTFont(latin) as primary, Merger().merge([str(latin), str(fitted)]) as result:
        layout = json.loads(spacing.read_text(encoding="utf-8"))
        names, drawings = layout["forms"], layout["compact"]
        if set(names) & set(primary.getGlyphOrder()):
            raise ValueError("Tamil spacing glyph names overlap the primary font")
        add_spacing(result, names, drawings)
        add_supplement(result, supplement, bold=style == "Bold")
        finish(result, primary, style)
        add_axis(result, style, drawings)
        add_hints(result, style, layout["letters"])
        output.parent.mkdir(parents=True, exist_ok=True)
        result.save(output)
    print(f"{hashlib.sha256(output.read_bytes()).hexdigest()}  {output.name}")


def build(sources, output_dir, output):
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        mono = get_source("cascadiamono", sources, tmp)
        tamil = get_source("notosanstamil", sources, tmp)
        supplement = get_source("notosanstamilsupplement", sources, tmp)
        if output:
            build_style(mono, tamil, supplement, tmp, "Regular", output)
        else:
            for style in STYLES:
                build_style(
                    mono,
                    tamil,
                    supplement,
                    tmp,
                    style,
                    output_dir / f"TamilTerminalMono-{style}.ttf",
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sources",
        type=Path,
        help="Offline source directory containing " + ", ".join(f"{key}.ttf" for key in SOURCES),
    )
    location = parser.add_mutually_exclusive_group()
    location.add_argument(
        "--output-dir", type=Path, default=DEFAULT_DIR, help="Write both styles to this directory"
    )
    location.add_argument("--output", type=Path, help="Write only Regular to this file")
    args = parser.parse_args()
    build(args.sources, args.output_dir, args.output)
