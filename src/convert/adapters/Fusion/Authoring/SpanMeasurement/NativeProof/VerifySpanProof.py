from collections.abc import Mapping

from convert.adapters.Fusion.Authoring.SpanCandidate import SpanCandidate
from convert.adapters.Fusion.Authoring.SpanMeasurement.BuildSpanPlan import (
    BuildSpanPlan,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.BindProof import (
    BindProof,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.CheckLiveStates import (
    CheckLiveStates,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.CheckArchives import (
    CheckArchives,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.LifetimeRequests import (
    ReadRequests,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofDigest,
    ProofMap,
    ProofObject,
    ProofText,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ReadIntake import (
    ReadIntake,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ReadLifetimes import (
    ReadLifetimes,
)
from interchange.document.Models.DocumentModel import CadDocument


# evidence validation supplies audit identifiers without deciding whether the oracle receipt is trusted
def VerifySpanProof(
    Model: CadDocument,
    Candidate: SpanCandidate,
    Receipt: object,
    Evidence: Mapping[str, bytes],
) -> Mapping[str, object]:
    if type(Candidate) is not SpanCandidate or type(Candidate.Payload) is not bytes:
        raise ValueError("Fusion span native proof requires immutable prepared bytes")
    Canonical = CadDocument.from_dict(Model.to_dict())
    ModelSha = ProofDigest(Canonical.to_json(indent=None).encode("utf-8"))
    DirectMode = (
        ProofObject(Receipt, "receipt").get("schema") == "fusion-span-native-proof-v2"
    )
    Bound = BindProof(Receipt, Evidence, ModelSha, Candidate.Digest, DirectMode)
    Intake = ReadIntake(Bound["Intake.json"], ModelSha, Candidate.Digest, DirectMode)
    Probes = ProofMap(Intake["probes"], {"d1", "d3"}, "edit probes")
    SpanPlan = BuildSpanPlan(
        Canonical,
        Candidate,
        ProofText(Probes["d1"], "d1 edit"),
        ProofText(Probes["d3"], "d3 edit"),
    )
    Requests = ReadRequests(SpanPlan)
    Lifetimes = ReadLifetimes(Bound, Intake, SpanPlan.Digest, Requests, DirectMode)
    if DirectMode:
        from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.DirectModern.CheckDirectArchives import (
            CheckDirArchive,
        )
        from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.DirectModern.CheckDirectLive import (
            CheckDirectLive,
        )

        Labels = CheckDirArchive(Bound, SpanPlan)
        CheckDirectLive(Lifetimes, Requests, Labels)
    else:
        CheckLiveStates(Lifetimes, Requests)
        CheckArchives(Bound, SpanPlan)
    Identifiers: dict[str, object] = {
        "case": Intake["case"],
        "model_sha256": ModelSha,
        "candidate_sha256": SpanPlan.Digest,
        "sdk_revision": Intake["sdk_revision"],
        "producer_revision": Intake["producer_revision"],
        "application_build": Intake["application_build"],
        "executable_sha256": Intake["executable_sha256"],
        "native_jobs": tuple(Lifetime.JobId for Lifetime in Lifetimes.values()),
    }
    if DirectMode:
        Identifiers["finish_mode"] = "direct-modern-v1"
        Identifiers["native_summary_sha256"] = Intake["native_summary_sha256"]
    return Identifiers
