from hashlib import sha256 as HashBytes
from json import loads as ReadJson

from pytest import mark as TestMark

from convert import open_document as OpenDocument
from interchange.Features.FeatureExtrude import ExtrudeFeature
from interchange.Features.Thin.FeatureThinExt import ThinExtrude
from tests.Convert.Api.ApiTestPaths import KRootPath

# these captured archives preserve the competing native scalars that exposed keyword order selection
KFixturePath = KRootPath / "re/solidworks/Fixtures/ExtrusionPrimary"


# public reads must select the existing primary dimension while retaining competing native parameters
@TestMark.parametrize(
    "FixtureName", ("OffsetStart", "ThinWall", "TwoDirection", "InchUnits")
)
def CheckDepthRead(FixtureName: str) -> None:
    Manifest = ReadJson((KFixturePath / "Manifest.json").read_bytes())
    SourceRow = next(
        Entry
        for Entry in Manifest["sources"]
        if Entry["fixture"] == FixtureName + ".SLDPRT"
    )
    SourceBytes = (KFixturePath / SourceRow["fixture"]).read_bytes()
    assert HashBytes(SourceBytes).hexdigest() == SourceRow["source_sha256"]
    FirstRead = OpenDocument(
        SourceBytes,
        source_format="solidworks.sldprt",
        strict=True,
        include_brep=False,
        include_tessellation=False,
    )
    SecondRead = OpenDocument(
        SourceBytes,
        source_format="solidworks.sldprt",
        strict=True,
        include_brep=False,
        include_tessellation=False,
    )
    assert FirstRead.to_json() == SecondRead.to_json()
    Feature = next(
        StepItem
        for StepItem in FirstRead.feature_timeline
        if StepItem.name == "RecipeFeature"
    )
    if FixtureName == "ThinWall":
        assert isinstance(Feature.definition, ThinExtrude)
        DepthParam = next(
            Parameter
            for Parameter in FirstRead.parameters
            if Parameter.id == Feature.definition.DepthParameterId
        )
        assert DepthParam.value.value == SourceRow["comparison"]["native_mm"]
        assert Feature.parameter_ids == (
            Feature.definition.DepthParameterId,
            Feature.definition.FirstWallParameterId,
            Feature.definition.SecondWallParameterId,
        )
    else:
        assert isinstance(Feature.definition, ExtrudeFeature)
        assert Feature.definition.length is not None
        assert Feature.definition.length.value == SourceRow["comparison"]["native_mm"]
        assert len(Feature.parameter_ids) == 2
    Values = {
        Parameter.value.value
        for Parameter in FirstRead.parameters
        if Parameter.id in Feature.parameter_ids
    }
    assert SourceRow["comparison"]["native_mm"] in Values
    assert SourceRow["comparison"]["reader_mm"] in Values
