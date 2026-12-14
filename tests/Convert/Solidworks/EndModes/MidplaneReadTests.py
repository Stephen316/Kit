from hashlib import sha256 as CalcSha
from json import loads as ReadJson
from math import isclose as IsClose
from pathlib import Path as FilePath

from pytest import mark as TestMark

from convert.api import open_document as OpenDocument
from interchange.Features.FeatureExtrude import ExtrudeEnd, ExtrudeFeature

# independent saved native variants prevent termination fixes from relying on one authoring case
KFixtureRoot = (
    FilePath(__file__).resolve().parents[4]
    / "re"
    / "solidworks"
    / "CatalogueEndModes"
    / "Fixtures"
)


# source bound native measurements keep expected depths independent of reader observations
@TestMark.parametrize("IndexValue", range(4))
def TestMidRead(IndexValue: int) -> None:
    Evidence = ReadJson((KFixtureRoot / "Evidence.json").read_text())[IndexValue]
    Content = (KFixtureRoot / Evidence["fixture"]).read_bytes()
    assert CalcSha(Content).hexdigest() == Evidence["source_sha256"]
    Document = OpenDocument(
        Content,
        source_format="solidworks.sldprt",
        strict=True,
        include_brep=False,
        include_tessellation=False,
    )
    (Feature,) = (
        Feature
        for Feature in Document.feature_timeline
        if Feature.name == "RecipeFeature"
    )
    Definition = Feature.definition
    assert isinstance(Definition, ExtrudeFeature)
    assert Evidence["native_end1"] == 6
    assert Definition.end_condition == ExtrudeEnd.MID_PLANE
    assert Definition.symmetric
    assert Feature.attributes["end_condition"] == ExtrudeEnd.MID_PLANE.value
    assert Definition.length is not None
    assert Definition.length.unit == "mm"
    assert isinstance(Definition.length.value, (int, float))
    assert IsClose(
        Definition.length.value,
        Evidence["native_depth_mm"],
        rel_tol=1e-10,
        abs_tol=1e-10,
    )
    assert Document.from_json(Document.to_json()) == Document
