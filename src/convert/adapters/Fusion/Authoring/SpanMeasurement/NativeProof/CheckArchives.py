from collections.abc import Mapping

from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofDigest,
    RequireProof,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.SpanMeasPlan import SpanMeasPlan


# each reopened save must project to its whole independent neutral state and preserve typed assets
def CheckArchives(Evidence: Mapping[str, bytes], SpanPlan: SpanMeasPlan) -> None:
    from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.CheckSpanAssets import (
        CheckSpanAssets,
    )
    from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.CheckSpanSave import (
        CheckSpanSave,
    )

    Saves = (
        ("ControlBefore", SpanPlan.Baseline),
        ("Probe1Edited", SpanPlan.Along.Expected),
        ("Probe1Restored", SpanPlan.Baseline),
        ("Probe2Edited", SpanPlan.Against.Expected),
        ("Probe2Restored", SpanPlan.Baseline),
        ("ControlAfter", SpanPlan.Baseline),
    )
    Payloads = tuple(Evidence[f"{NameValue}.f3d"] for NameValue, _ in Saves)

    RequireProof(
        len({ProofDigest(Payload) for Payload in Payloads + (SpanPlan.Payload,)}) == 7,
        "distinct native archive bytes",
    )
    for Payload, (NameValue, Expected) in zip(Payloads, Saves, strict=True):
        try:
            CheckSpanSave(Expected, Payload, ProofDigest(Payload))
        except ValueError as Error:
            raise ValueError(f"{NameValue}: {Error}") from Error
    CheckSpanAssets(SpanPlan.Payload, Payloads)
