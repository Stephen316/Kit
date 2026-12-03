from typing import Literal

from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanBody import CheckSpanBody
from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanRoot import CheckSpanRoot
from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanSteps import (
    CheckSpanSteps,
)
from convert.adapters.Fusion.Authoring.SpanAdmission.ReadSpanCircle import (
    ReadSpanCircle,
)
from convert.adapters.Fusion.Authoring.SpanAdmission.ReadSpanParams import (
    ReadSpanDriver,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.CheckFeatures import CheckName
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SymSpanRequest import (
    SymSpanRequest,
)
from interchange.document.Models.DocumentModel import CadDocument
from interchange.Features.FeatureDistExt import DistanceExtrude


# symmetric admission requires the same complete graph with a shared taper and no other distance
def ReadSymSpan(Document: CadDocument, Native: bool) -> SymSpanRequest:
    CheckSpanRoot(Document, Native, DriverCount=2)
    Document.AssertValid()
    Profile = Document.sketches[0]
    Feature = Document.feature_timeline[-1]
    Definition = Feature.definition
    if not isinstance(Definition, DistanceExtrude) or Definition.SideMode not in (
        "symmetric_full",
        "symmetric_half",
    ):
        raise ValueError(
            "Fusion symmetric span requires an explicit total or per side extent"
        )
    ModeValue: Literal["symmetric_full", "symmetric_half"] = (
        "symmetric_full"
        if Definition.SideMode == "symmetric_full"
        else "symmetric_half"
    )
    Title = Document.configurations[0].name
    BodyName = Document.bodies[0].name
    for NameValue in (Title, Profile.name, Feature.name, BodyName):
        CheckName(NameValue)
    Geometry = ReadSpanCircle(Profile, Document.support_planes[0].id)
    CheckSpanSteps(Document, Native, SideMode=ModeValue)
    Along, Taper = Document.parameters
    DistanceText, Amount = ReadSpanDriver(
        Along, Feature.id, "d1", "AlongDistance", False, Native
    )
    ZeroValue, _ = ReadSpanDriver(Taper, Feature.id, "d2", "TaperAngle", True, Native)
    Station = Amount / 2 if ModeValue == "symmetric_full" else Amount
    Material = CheckSpanBody(Document, Geometry, Station, Station, Native)
    return SymSpanRequest(
        Title,
        (Geometry.center.x, Geometry.center.y),
        Geometry.radius,
        DistanceText,
        ZeroValue,
        Material,
        Profile.name,
        Feature.name,
        BodyName,
        ModeValue,
    )
