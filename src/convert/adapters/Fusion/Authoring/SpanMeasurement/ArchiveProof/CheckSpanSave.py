from dataclasses import replace as ReplaceValue

from convert.adapters.Fusion.Authoring.SpanAdmission.ReadSpanSpec import (
    CheckSpanRead,
    ReadSpanSpec,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.CheckSavedCaps import (
    CheckSavedCaps,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.ReadSpanProof import (
    ReadSpanProof,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.CheckSpanWire import (
    CheckSpanWire,
)
from convert.adapters.Fusion.Native.Projection.ProjectVendor import ProjectVendor
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.EvaluatePlainMm import (
    EvaluatePlainMm,
)
from interchange.document.Models.DocumentModel import CadDocument
from interchange.Records.RecordSource import CadSource


# strict save proof requires both the editable graph and the exact native driver carriers
def CheckSpanSave(
    Expected: CadDocument, Payload: bytes, Digest: str, *, UntitledControl: bool = False
) -> None:
    Request = ReadSpanSpec(Expected)
    Native = ReadSpanProof(Payload, Digest)
    Projected = ProjectVendor(Native, CadSource("fusion.f3d", "", Digest))
    if UntitledControl and len(Projected.configurations) == 1:
        (ConfigurationValue,) = Projected.configurations
        if ConfigurationValue.name == "":
            Projected = ReplaceValue(
                Projected,
                configurations=(ReplaceValue(ConfigurationValue, name=Request.Title),),
            )
    CheckSpanRead(Request, Expected, Projected)
    AlongCm = EvaluatePlainMm(Request.AlongExpression)
    AgainstCm = EvaluatePlainMm(Request.AgainstExpression)
    CheckSpanWire(Native, Request, AlongCm, AgainstCm)
    CheckSavedCaps(Native, -AgainstCm, AlongCm)
