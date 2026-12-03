from dataclasses import dataclass as MakeDataClass

from convert.adapters.Fusion.Authoring.SpanMeasurement.SpanMeasEdit import SpanMeasEdit
from interchange.document.Models.DocumentModel import CadDocument


# later measurements must retain the original prepared bytes and independent neutral expectations
@MakeDataClass(frozen=True, slots=True)
class SpanMeasPlan:
    Payload: bytes
    Digest: str
    Baseline: CadDocument
    Along: SpanMeasEdit
    Against: SpanMeasEdit
