from collections.abc import Mapping

from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.CheckSpanSave import (
    CheckSpanSave,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.CheckAliasPair import (
    CheckAliasPair,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.CheckDirectSave import (
    CheckDirectSave,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.CheckPriorBox import (
    CheckPriorBox,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.ReadCtrlLabel import (
    ReadCtrlLabel,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.LifetimeRequests import (
    ReadRequests,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofDigest,
    RequireProof,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.SpanMeasPlan import SpanMeasPlan


# the prior box belongs to the inactive mapping while each saved solid keeps its current graph
def CheckDirArchive(
    Evidence: Mapping[str, bytes], SpanPlan: SpanMeasPlan
) -> tuple[tuple[str, str], tuple[str, str]]:
    Baseline, Along, Against = ReadRequests(SpanPlan)
    Saves = (
        ("Probe1Edited", SpanPlan.Along.Expected, Baseline),
        ("Probe1Restored", SpanPlan.Baseline, Along),
        ("Probe2Edited", SpanPlan.Against.Expected, Baseline),
        ("Probe2Restored", SpanPlan.Baseline, Against),
    )
    Names = ("ControlBefore", *(NameValue for NameValue, _, _ in Saves), "ControlAfter")
    Archives = {NameValue: ReadArchive(Evidence, NameValue) for NameValue in Names}
    RequireProof(
        len({SpanPlan.Digest, *(Digest for _, Digest in Archives.values())}) == 7,
        "distinct direct finish archive bytes",
    )
    for NameValue, Current, Previous in Saves:
        Payload, Digest = Archives[NameValue]
        try:
            CheckSpanSave(Current, Payload, Digest)
            Differences = CheckDirectSave(
                SpanPlan.Payload, SpanPlan.Digest, Payload, Digest, StableDriver=True
            )
            RequireProof(
                Differences - {"inactive_body_color_cache"}
                == frozenset({"legacy_appearance", "body_texture_mapping"}),
                "witnessed direct save compatibility and inactive mapping",
            )
            _ = CheckPriorBox(Payload, Digest, Previous)
        except ValueError as Error:
            raise ValueError(f"{NameValue}: {Error}") from Error
    Witness = Archives["Probe1Edited"]
    for NameValue, _, _ in Saves[1:]:
        CheckAliasPair(*Witness, *Archives[NameValue])
    return (
        CheckControl(Archives["ControlBefore"], SpanPlan),
        CheckControl(Archives["ControlAfter"], SpanPlan),
    )


# archive comparison receives only fixed names and exact immutable raw payloads
def ReadArchive(Evidence: Mapping[str, bytes], StageName: str) -> tuple[bytes, str]:
    Payload = Evidence.get(f"{StageName}.f3d")
    if type(Payload) is not bytes:
        raise ValueError(
            f"Fusion direct archive proof has no immutable {StageName} payload"
        )
    return Payload, ProofDigest(Payload)


# each independent control must close its own full geometry and saved physical identity
def CheckControl(Archive: tuple[bytes, str], SpanPlan: SpanMeasPlan) -> tuple[str, str]:
    Payload, Digest = Archive
    CheckSpanSave(SpanPlan.Baseline, Payload, Digest, UntitledControl=True)
    Baseline, _, _ = ReadRequests(SpanPlan)
    return ReadCtrlLabel(Payload, Digest, Baseline)
