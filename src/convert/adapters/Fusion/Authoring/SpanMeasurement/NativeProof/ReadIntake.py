from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofArtifacts import (
    KSpanStages,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofJson import (
    ReadProofJson,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofHex,
    ProofMap,
    ProofText,
    RequireProof,
)


# review pins the whole receipt while intake separately binds native execution and producer identities
def ReadIntake(
    Payload: bytes, ModelSha: str, CandidateSha: str, DirectMode: bool
) -> dict[str, object]:
    Intake = ProofMap(
        ReadProofJson(Payload),
        {
            "schema",
            "case",
            "model_sha256",
            "candidate_sha256",
            "sdk_revision",
            "producer_revision",
            "application_build",
            "executable_sha256",
            "probes",
            "dispatch",
        }
        | (
            {
                "native_owner",
                "approved_request_sha256",
                "execution_plan_sha256",
                "native_summary_sha256",
            }
            if DirectMode
            else set()
        ),
        "intake",
    )
    RequireProof(
        Intake["schema"]
        == (
            "fusion-span-native-intake-v2"
            if DirectMode
            else "fusion-span-native-intake-v1"
        ),
        "intake schema",
    )
    RequireProof(Intake["model_sha256"] == ModelSha, "intake model digest")
    RequireProof(Intake["candidate_sha256"] == CandidateSha, "intake candidate digest")
    RequireProof(Intake["application_build"] == "2706.1.17", "native application build")
    if DirectMode:
        RequireProof(
            Intake["native_owner"] == "fusion-native-oracle", "independent native owner"
        )
        for NameValue in (
            "approved_request_sha256",
            "execution_plan_sha256",
            "native_summary_sha256",
        ):
            _ = ProofHex(Intake[NameValue], 64, NameValue)
    _ = ProofText(Intake["case"], "native case")
    _ = ProofHex(Intake["sdk_revision"], 40, "sdk revision")
    _ = ProofHex(Intake["producer_revision"], 40, "producer revision")
    _ = ProofHex(Intake["executable_sha256"], 64, "native executable")
    _ = ProofMap(Intake["probes"], {"d1", "d3"}, "edit probes")
    _ = ProofMap(Intake["dispatch"], set(KSpanStages), "dispatch pins")
    return Intake
