from math import inf as Infinity, nan as NotNumber, nextafter as NextFloat

from pytest import mark as TestMark

from convert.api import open_document as OpenDocument
from tests.Convert.Integration.Solidworks.DepthCache.ReadDepthPart import (
    KDepthSource,
    ReadDepthPart,
)


# retained native depth must survive the public reader and complete typed archive traversal
def TestDepthCache() -> None:
    PartValue = ReadDepthPart()
    assert PartValue.Boss is not None
    Display = PartValue.Boss["depth_display"]
    assert Display["dimension"]["metres"] == 0.0011875
    assert Display["cached_metres"] == (0.0091875 - 0.008, 0.0011875)
    assert PartValue.Boss["start_display"] is not None
    assert PartValue.Boss["start_display"]["dimension"]["metres"] == 0.008
    assert PartValue.Boss["start_reversed"] is False
    Document = OpenDocument(
        KDepthSource, strict=True, include_brep=False, include_tessellation=False
    )
    Params = [Value for Value in Document.parameters if Value.name == "D1"]
    assert len(Params) == 1
    assert Params[0].attributes["native_value"] == 0.0011875


# source derived cancellation must not permit arbitrary nearby caches or contradictory reference geometry
@TestMark.parametrize(
    ("Offset", "Value"),
    (
        (14800, NextFloat(0.0091875 - 0.008, Infinity)),
        (14800, NextFloat(0.0011875, Infinity)),
        (14800, NextFloat(0.0011875, -Infinity)),
        (14800, 0.0012),
        (14800, NotNumber),
        (14800, Infinity),
        (14824, NextFloat(0.0011875, Infinity)),
        (14312, 0.0092),
        (14272, 0.041),
        (14362, -1.0),
        (14362, 0.5),
    ),
)
def TestCacheRefuse(Offset: int, Value: float) -> None:
    assert ReadDepthPart(((Offset, Value),)).Boss is None


# matching nonfinite words must not turn cache equality into an accepted native depth
def TestInfiniteDepth() -> None:
    assert (
        ReadDepthPart(
            tuple((Offset, Infinity) for Offset in (14240, 14800, 14824))
        ).Boss
        is None
    )
