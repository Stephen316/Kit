from collections.abc import Mapping

from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.CheckTask import (
    CheckTask,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.LifetimeRequests import (
    StageRequests,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanRequest import (
    SpanRequest,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofArtifacts import (
    KSpanStages,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofMap,
    RequireProof,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ReadDispatch import (
    ReadDispatch,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ReadStage import (
    ReadStage,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.StageArchives import (
    StageArchives,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.StageData import (
    StageData,
)


# serial completion and fresh births prevent observations from a reused native session
def ReadLifetimes(
    Evidence: Mapping[str, bytes],
    Intake: Mapping[str, object],
    CandidateSha: str,
    Requests: tuple[SpanRequest, SpanRequest, SpanRequest],
    DirectMode: bool,
) -> dict[str, StageData]:
    DispatchPins = ProofMap(Intake["dispatch"], set(KSpanStages), "dispatch pins")
    Result: dict[str, StageData] = {}
    JobIds: set[str] = set()
    PreviousCompletion = 0
    for NameValue in KSpanStages:
        Source, Exports, Observations = StageArchives(Evidence, NameValue, CandidateSha)
        TaskBytes = Evidence[f"{NameValue}-Task.json"]
        ProcessJob, Submitted = ReadDispatch(
            Evidence[f"{NameValue}-Dispatch.json"],
            TaskBytes,
            DispatchPins[NameValue],
            Source,
            Intake["executable_sha256"],
        )
        NativeName = (
            NameValue.replace("Probe1", "ProbeD1").replace("Probe2", "ProbeD3")
            if DirectMode
            else NameValue
        )
        Scope = {
            "stage": NativeName,
            "case": Intake["case"],
            "input_sha256": Source,
            "application_build": Intake["application_build"],
        }
        State, Edited = StageRequests(NameValue, Requests)
        CheckTask(TaskBytes, Scope, Requests[0], State, Edited, DirectMode)
        Stage = ReadStage(
            Evidence[f"{NameValue}-NativeStage.json"],
            Evidence[f"{NameValue}-Transport.json"],
            Exports,
            Scope,
            ProcessJob,
            Submitted,
            Observations,
            DirectMode,
        )
        RequireProof(
            ProcessJob not in JobIds and Submitted > PreviousCompletion,
            "independent process ordering",
        )
        Result[NameValue] = Stage
        JobIds.add(ProcessJob)
        PreviousCompletion = Stage.CompletedNs
    return Result
