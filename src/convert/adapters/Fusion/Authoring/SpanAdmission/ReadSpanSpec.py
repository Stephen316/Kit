from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanBody import CheckSpanBody
from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanEdge import CheckSpanEdge
from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanMat import CheckSpanMat
from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanRoot import CheckSpanRoot
from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanShape import (
    CheckSpanShape,
)
from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanSteps import (
    CheckSpanSteps,
)
from convert.adapters.Fusion.Authoring.SpanAdmission.ReadSpanCircle import (
    ReadSpanCircle,
)
from convert.adapters.Fusion.Authoring.SpanAdmission.ReadSpanParams import (
    ReadSpanParams,
)
from convert.Formats.Fusion.DocumentCodec.CheckDocSpec import CheckDocSpec
from convert.Formats.Fusion.DocumentCodec.PartFeatures.CheckFeatures import CheckName
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.PlanSpan import (
    PlanSpan,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanRequest import (
    SpanRequest,
)
from interchange.document.Models.DocumentModel import CadDocument


# shared admission and comparison keep input and strict projection semantics in sync
def ReadSpanModel(Document: CadDocument, Native: bool) -> SpanRequest:
    CheckSpanRoot(Document, Native)
    Document.AssertValid()
    Profile = Document.sketches[0]
    Extrusion = Document.feature_timeline[-1]
    Title = Document.configurations[0].name
    BodyName = Document.bodies[0].name
    for NameValue in (Title, Profile.name, Extrusion.name, BodyName):
        CheckName(NameValue)
    Geometry = ReadSpanCircle(Profile, Document.support_planes[0].id)
    CheckSpanSteps(Document, Native)
    Along, Taper, Against, Second = ReadSpanParams(
        Document.parameters, Extrusion.id, Native
    )
    Material = CheckSpanBody(Document, Geometry, Along[1], Against[1], Native)
    return SpanRequest(
        Title=Title,
        CenterMm=(Geometry.center.x, Geometry.center.y),
        RadiusMm=Geometry.radius,
        AlongExpression=Along[0],
        AgainstExpression=Against[0],
        TaperExpression=Taper[0],
        SecondTaperExpression=Second[0],
        Material=Material,
        SketchName=Profile.name,
        FeatureName=Extrusion.name,
        BodyName=BodyName,
    )


# a fresh native construction request requires a complete neutral graph
def ReadSpanSpec(Document: CadDocument) -> SpanRequest:
    Request = ReadSpanModel(Document, Native=False)
    CheckDocSpec(PlanSpan(Request).SpecValue)
    return Request


# strict rereading must reproduce the request modulo fresh native identities
def CheckSpanRead(
    Request: SpanRequest, Model: CadDocument, Projection: CadDocument
) -> None:
    CheckSpanShape(
        ReadSpanModel(Projection, Native=True), Request, "prepared circular span"
    )
    CheckSpanEdge(Model, Projection)
    CheckSpanMat(Model, Projection)
