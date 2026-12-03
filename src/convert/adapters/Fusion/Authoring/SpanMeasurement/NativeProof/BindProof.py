from collections.abc import Mapping

from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofArtifacts import (
    KSpanArtifacts,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofDigest,
    ProofHex,
    ProofMap,
    RequireProof,
)


# immutable caller evidence must contain exactly the separately approved artifact identities
def BindProof(
    Receipt: object,
    Evidence: Mapping[str, bytes],
    ModelSha: str,
    CandidateSha: str,
    DirectMode: bool,
) -> dict[str, bytes]:
    ReceiptData = ProofMap(
        Receipt, {"schema", "model_sha256", "candidate_sha256", "artifacts"}, "receipt"
    )
    RequireProof(
        ReceiptData["schema"]
        == (
            "fusion-span-native-proof-v2"
            if DirectMode
            else "fusion-span-native-proof-v1"
        ),
        "receipt schema",
    )
    RequireProof(ReceiptData["model_sha256"] == ModelSha, "receipt model digest")
    RequireProof(
        ReceiptData["candidate_sha256"] == CandidateSha, "receipt candidate digest"
    )
    Digests = ProofMap(ReceiptData["artifacts"], set(KSpanArtifacts), "artifact digest")
    RequireProof(set(Evidence) == set(KSpanArtifacts), "artifact inventory")
    Bound = dict(Evidence)
    for NameValue, Payload in Bound.items():
        RequireProof(type(Payload) is bytes and bool(Payload), NameValue)
        RequireProof(
            ProofDigest(Payload) == ProofHex(Digests[NameValue], 64, NameValue),
            NameValue,
        )
    return Bound
