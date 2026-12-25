"""Tamil compactness axis shared by the two fixed-weight faces."""

from fontTools.otlLib.builder import buildStatTable
from fontTools.ttLib import newTable
from fontTools.ttLib.tables._f_v_a_r import Axis
from fontTools.ttLib.tables.TupleVariation import TupleVariation

TAG = "TAML"
REGIONS = ({TAG: (-1, -1, 0)}, {TAG: (0, 1, 1)})
# Long open bars need more correction than rounded forms. Use two slopes
# at the default master so the first eight levels change more gradually.
BALANCED, EXTRA, COMPACT = 44, 24, 80
ORIGIN = 14


def excess(level):
    return max(0, level - 8)


def reduction(level):
    return BALANCED * level + EXTRA * excess(level)


# Compare the wide fit to the original Regular ink at Noto wdth 72. Ignore
# differences below 120 units and group the remaining excess in steps of 80.
# Share the groups across both weights so bold text keeps the same rhythm.
LEVELS = {
    text: level
    for level, forms in {
        2: "கூ ளி வி",
        3: "ஙி ஜி டா ரா லி",
        4: "ஙூ சூ ஞு மூ லு ழூ வூ",
        5: "யி ரூ",
        6: "மு யூ றி று ழி ழு",
        7: "கி கு தி து நி நு மி ரு",
        8: "ஙு சி டு பி வு",
        9: "டூ",
        10: "பூ யு",
        11: "சு ரி",
        12: "டி பு",
    }.items()
    for text in forms.split()
}


def add_axis(font, style, drawings):
    """Vary Tamil outlines independently of the weight and the terminal grid."""
    axis = Axis()
    axis.axisTag = TAG
    axis.minValue = 0
    axis.defaultValue = 50
    axis.maxValue = 100
    axis.flags = 0
    axis.axisNameID = font["name"].addName("Tamil compactness", platforms=((3, 1, 1033),))
    fvar = font["fvar"] = newTable("fvar")
    fvar.axes = [axis]
    fvar.instances = []
    font["name"].setName("TamilTerminalMono" + style, 25, 3, 1, 1033)
    weight = font["OS/2"].usWeightClass
    buildStatTable(
        font,
        [
            {
                "tag": "wght",
                "name": "Weight",
                "values": [{"name": style, "value": weight, "flags": 2 if weight == 400 else 0}],
            },
            {
                "tag": TAG,
                "name": axis.axisNameID,
                "values": [
                    {"name": "Wide", "value": 0},
                    {"name": "Balanced", "value": 50, "flags": 2},
                    {"name": "Compact", "value": 100},
                ],
            },
        ],
        macNames=False,
    )

    gvar = font["gvar"] = newTable("gvar")
    gvar.version, gvar.reserved = 1, 0
    gvar.variations = {}
    for name, (_, wide, compact) in drawings.items():
        variations = []
        for region, shifts in zip(REGIONS, (wide, compact), strict=True):
            if len(shifts) != len(font["glyf"][name].coordinates):
                raise ValueError(f"Point count changed during merge for {name}")
            # The last four points control the metrics. Leave those stationary.
            deltas = [(dx, 0) for dx in shifts] + [(0, 0)] * 4
            variations.append(TupleVariation(region, deltas))
        gvar.variations[name] = variations
