from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofJson import (
    ReadProofJson,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofDigest,
    ProofHex,
    ProofInt,
    ProofMap,
    RequireProof,
)


# dispatch identifies the explicit case script invocation executable and exact submitted input
def ReadDispatch(
    Payload: bytes,
    TaskBytes: bytes,
    DispatchPins: object,
    SourceSha: str | None,
    Executable: object,
) -> tuple[str, int]:
    Dispatch = ProofMap(
        ReadProofJson(Payload),
        {
            "job",
            "task_sha256",
            "source_sha256",
            "fusion_executable_sha256",
            "invocation_sha256",
            "submitted_utc_ns",
        },
        "dispatch",
    )
    Pinned = ProofMap(
        DispatchPins, {"task_sha256", "invocation_sha256"}, "dispatch pins"
    )
    for NameValue in Pinned:
        RequireProof(
            Dispatch[NameValue] == ProofHex(Pinned[NameValue], 64, NameValue), NameValue
        )
    RequireProof(
        Dispatch["task_sha256"] == ProofDigest(TaskBytes), "dispatched task digest"
    )
    RequireProof(Dispatch["source_sha256"] == SourceSha, "dispatch source digest")
    RequireProof(
        Dispatch["fusion_executable_sha256"] == Executable, "dispatch executable"
    )
    return ProofHex(Dispatch["job"], 32, "dispatch job"), ProofInt(
        Dispatch["submitted_utc_ns"], "dispatch submission"
    )
