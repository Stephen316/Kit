from convert.adapters.Fusion.Authoring.SpanAdmission.ReadSpanSpec import ReadSpanSpec
from convert.adapters.Fusion.Authoring.SpanCandidate import SpanCandidate
from convert.adapters.Fusion.Authoring.SpanMeasurement.BindSpanBytes import (
    BindSpanBytes,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.CompleteSpan import CompleteSpan
from convert.adapters.Fusion.Authoring.SpanMeasurement.MakeSpanProbe import (
    MakeSpanProbe,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.SpanMeasPlan import SpanMeasPlan
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.EvaluatePlainMm import (
    EvaluatePlainMm,
)
from interchange.document.Models.DocumentModel import CadDocument


# measurement intake derives independent expectations without regenerating or publishing the candidate
def BuildSpanPlan(
    Model: CadDocument, Candidate: SpanCandidate, AlongEdit: str, AgainstEdit: str
) -> SpanMeasPlan:
    Model = CadDocument.from_dict(Model.to_dict())
    Request = ReadSpanSpec(Model)
    AlongCm = EvaluatePlainMm(Request.AlongExpression)
    AgainstCm = EvaluatePlainMm(Request.AgainstExpression)
    AlongMm, AgainstMm = AlongCm * 10, AgainstCm * 10
    AlongAmount = EvaluatePlainMm(AlongEdit) * 10
    AgainstAmount = EvaluatePlainMm(AgainstEdit) * 10
    if AlongAmount == AgainstAmount:
        raise ValueError(
            "Fusion span measurement requires distinct evaluated probe distances"
        )
    Digest = BindSpanBytes(Model, Candidate, Request, AlongCm, AgainstCm)
    Baseline = CompleteSpan(Model, AlongMm, AgainstMm)
    return SpanMeasPlan(
        Candidate.Payload,
        Digest,
        Baseline,
        MakeSpanProbe(Baseline, "d1", AlongEdit, AlongAmount, AlongMm, AgainstMm),
        MakeSpanProbe(Baseline, "d3", AgainstEdit, AgainstAmount, AlongMm, AgainstMm),
    )
