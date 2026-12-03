from collections.abc import Mapping

from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofDigest,
    ProofList,
    ProofMap,
    ProofText,
    RequireProof,
)


# each native export must correspond to both its original transport entry and separately retained bytes
def CheckTransport(
    NativeStage: dict[str, object],
    Transfer: dict[str, object],
    Payloads: Mapping[str, bytes],
) -> None:
    Expected = {
        NameValue: ProofDigest(Payload) for NameValue, Payload in Payloads.items()
    }
    Artifacts = ProofList(Transfer["artifacts"], len(Expected), "transport artifacts")
    Observed: set[str] = set()
    for Value in Artifacts:
        RowValue = ProofMap(Value, {"name", "size", "sha256"}, "transport artifact")
        NameValue = ProofText(RowValue["name"], "transport artifact name")
        RequireProof(
            NameValue in Expected and NameValue not in Observed,
            "unique transport artifact",
        )
        RequireProof(
            type(RowValue["size"]) is int
            and RowValue["size"] == len(Payloads[NameValue]),
            NameValue,
        )
        RequireProof(RowValue["sha256"] == Expected[NameValue], NameValue)
        Observed.add(NameValue)
    StageDigest = Expected.pop("NativeStage.json")
    RequireProof(
        Transfer["stage_sha256"] == StageDigest, "transport native stage digest"
    )
    RequireProof(NativeStage["archives"] == Expected, "native archive inventory")
