from convert.adapters.Fusion.Authoring.SpanAdmission.ReadSpanSpec import ReadSpanSpec
from convert.adapters.Fusion.Authoring.SpanMeasurement.SpanMeasPlan import SpanMeasPlan
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanRequest import (
    SpanRequest,
)


# all lifecycle states are built from the same unmodified model and independent driver edits
def ReadRequests(
    SpanPlan: SpanMeasPlan,
) -> tuple[SpanRequest, SpanRequest, SpanRequest]:
    return (
        ReadSpanSpec(SpanPlan.Baseline),
        ReadSpanSpec(SpanPlan.Along.Expected),
        ReadSpanSpec(SpanPlan.Against.Expected),
    )


# route opened and rebuilt observations to their own expected archived state
def StageRequests(
    NameValue: str,
    Requests: tuple[SpanRequest, SpanRequest, SpanRequest],
) -> tuple[SpanRequest, SpanRequest | None]:
    BaseState, Along, Against = Requests
    Edited = Along if NameValue.startswith("Probe1") else Against
    if NameValue.endswith("Candidate"):
        return BaseState, Edited
    return (Edited if NameValue.endswith("ReopenEdited") else BaseState), None
