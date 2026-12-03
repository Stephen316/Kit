from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanFinishMode import (
    KSpanFinishMode,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SymSpanRequest import (
    SymSpanRequest,
)
from interchange.document.Models.DocumentModel import CadDocument
from interchange.Features.FeatureDistExt import DistanceExtrude

from convert.adapters.Fusion.Authoring.SpanCandidate import SpanCandidate


# prepare and verify one exact archive before any destination or measurement is involved
def PrepareNeutral(
    Document: CadDocument, *, FinishMode: KSpanFinishMode = "shared"
) -> SpanCandidate:
    from convert.adapters.base.ReadOptions import ReadOptions
    from convert.adapters.Fusion.Authoring.SpanAdmission.ReadSpanSpec import (
        CheckSpanRead,
        ReadSpanSpec,
    )
    from convert.adapters.Fusion.Bridge.ReadStrict import ReadStrict
    from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.PrepareSpan import (
        PrepareSpan,
    )

    from convert.adapters.Fusion.Authoring.SpanAdmission.ReadSymSpan import ReadSymSpan
    from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanEdge import (
        CheckSpanEdge,
    )
    from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanMat import (
        CheckSpanMat,
    )
    from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanShape import (
        CheckSpanShape,
    )

    from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSymWire import (
        CheckSymWire,
    )

    if type(Document) is not CadDocument:
        raise ValueError("Fusion span requires a typed neutral document")
    Steps = Document.feature_timeline
    Definition = Steps[-1].definition if Steps else None
    Symmetric = isinstance(
        Definition, DistanceExtrude
    ) and Definition.SideMode.startswith("symmetric_")
    Request = ReadSymSpan(Document, False) if Symmetric else ReadSpanSpec(Document)
    Candidate = SpanCandidate(PrepareSpan(Request, FinishMode=FinishMode))
    Decoded = ReadStrict(Candidate.Payload, ReadOptions())
    if Decoded.source.sha256 != Candidate.Digest:
        raise ValueError("Fusion span readback did not bind the exact candidate")
    if isinstance(Request, SymSpanRequest):
        CheckSpanShape(ReadSymSpan(Decoded, True), Request, "prepared symmetric span")
        CheckSpanEdge(Document, Decoded)
        CheckSpanMat(Document, Decoded)
        CheckSymWire(Candidate.Payload, Request)
    else:
        CheckSpanRead(Request, Document, Decoded)
    return Candidate
