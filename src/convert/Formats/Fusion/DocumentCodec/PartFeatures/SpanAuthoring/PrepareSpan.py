from dataclasses import replace as ReplaceValue

from convert.Formats.Fusion.BrepCodec.Journal.EmitJournal import EmitJournal
from convert.Formats.Fusion.BrepCodec.Journal.ReadJournal import ReadJournal
from convert.Formats.Fusion.DocumentCodec.Auxiliary.Snapshots.EmitSnapPart import (
    EmitSnapPart,
)
from convert.Formats.Fusion.DocumentCodec.BuildBodyPart import BuildBodyPart
from convert.Formats.Fusion.DocumentCodec.Materials.BuildMatPart import BuildMatPart
from convert.Formats.Fusion.DocumentCodec.Model.DocumentSnap import DocumentSnap
from convert.Formats.Fusion.DocumentCodec.PackDocument import PackDocument
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.Graph.BindSpanSnap import (
    BindSpanSnap,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.Graph.DraftSpan import (
    DraftSpan,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.Graph.SetSpanMass import (
    SetSpanMass,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.Materials.DraftDirectSpan import (
    DraftDirectSpan,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.PlanSymSpan import (
    PlanSymSpan,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.PlanSpan import (
    PlanSpan,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.Snap.BuildSpanTopo import (
    BuildSpanTopo,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.Snap.StageSpanSnap import (
    StageSpanSnap,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.Solid.ReadSpanTags import (
    ReadSpanTags,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.Solid.StageSpanHist import (
    StageSpanHist,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanFinishMode import (
    KSpanFinishMode,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SymSpanRequest import (
    SymSpanRequest,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanRequest import (
    SpanRequest,
)
from convert.Formats.Fusion.DocumentCodec.Records.EmitDesign import EmitDesign


# a single candidate preparation keeps exact emitted bytes available for later measurement
def PrepareSpan(
    Request: SpanRequest | SymSpanRequest, *, FinishMode: KSpanFinishMode = "shared"
) -> bytes:
    if FinishMode not in ("shared", "direct-modern-v1"):
        raise ValueError("Unsupported Fusion span finish mode")
    PlanValue = (
        PlanSymSpan(Request)
        if isinstance(Request, SymSpanRequest)
        else PlanSpan(Request)
    )
    SpecValue = PlanValue.SpecValue
    Draft = DraftSpan if FinishMode == "shared" else DraftDirectSpan
    Author = Draft(PlanValue, Request)
    SetSpanMass(Author, PlanValue)
    Initial = EmitDesign(Author)
    BodyParts = BuildBodyPart(SpecValue, Initial)
    if len(BodyParts) != 1:
        raise ValueError("Fusion span preparation requires exactly one generated body")
    BodyValue = BodyParts[0]
    Journal = ReadJournal(BodyValue.Payload)
    TagsValue = ReadSpanTags(Initial, Journal)
    Topology = BuildSpanTopo(PlanValue.Cylinder, Journal.Stamp, Journal.Header.IntWidth)
    Snapshot = StageSpanSnap(Topology, PlanValue, TagsValue)
    History = StageSpanHist(Journal, PlanValue, TagsValue)
    PartValue = DocumentSnap(BindSpanSnap(Author, Snapshot), Snapshot)
    Design = EmitDesign(Author)
    return PackDocument(
        Design,
        SpecValue.Title,
        (
            ReplaceValue(BodyValue, Payload=EmitJournal(History)),
            *BuildMatPart(Design),
            EmitSnapPart(PartValue),
        ),
        AssetProperties=(("documentName", SpecValue.Title),),
    )
