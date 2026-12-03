from collections.abc import Mapping

from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofDigest,
)


# stage routing uses fixed role names and resolves fresh reopen inputs from bound export bytes
def StageArchives(
    Evidence: Mapping[str, bytes], StageName: str, CandidateSha: str
) -> tuple[str | None, dict[str, bytes], set[str]]:
    if StageName.startswith("Control"):
        return (
            None,
            {"Control.f3d": Evidence[f"{StageName}.f3d"]},
            {"authored", "opened", "rebuilt"},
        )
    Probe = StageName[:6]
    if StageName.endswith("Candidate"):
        return (
            CandidateSha,
            {
                f"{Phase}.f3d": Evidence[f"{Probe}{Phase}.f3d"]
                for Phase in ("Edited", "Restored")
            },
            {"opened", "rebuilt", "edited", "restored"},
        )
    SaveName = StageName.replace("Reopen", "")
    return ProofDigest(Evidence[f"{SaveName}.f3d"]), {}, {"opened", "rebuilt"}
