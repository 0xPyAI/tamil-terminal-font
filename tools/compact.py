"""Optional Tamil compactness axis for the two fixed-weight faces."""

from fontTools.otlLib.builder import buildStatTable
from fontTools.ttLib import newTable
from fontTools.ttLib.tables._f_v_a_r import Axis
from fontTools.ttLib.tables.TupleVariation import TupleVariation

TAG = "TAML"
REGION = {TAG: (0, 1, 1)}
UNIT = 96


def add_axis(font, style, drawings):
    """Vary Tamil outlines independently of the weight and the terminal grid."""
    axis = Axis()
    axis.axisTag = TAG
    axis.minValue = axis.defaultValue = 0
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
                    {"name": "Standard", "value": 0, "flags": 2},
                    {"name": "Compact", "value": 100},
                ],
            },
        ],
        macNames=False,
    )

    gvar = font["gvar"] = newTable("gvar")
    gvar.version, gvar.reserved = 1, 0
    gvar.variations = {}
    for name, (_, shifts) in drawings.items():
        if len(shifts) != len(font["glyf"][name].coordinates):
            raise ValueError(f"Point count changed during merge for {name}")
        # The last four points control the metrics. Leave those stationary.
        deltas = [(dx, 0) for dx in shifts] + [(0, 0)] * 4
        gvar.variations[name] = [TupleVariation(REGION, deltas)]
