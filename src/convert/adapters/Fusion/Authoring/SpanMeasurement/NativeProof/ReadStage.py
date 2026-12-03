from collections.abc import Mapping

from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.CheckTransport import (
    CheckTransport,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofJson import (
    ReadProofJson,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofInt,
    ProofMap,
    ProofObject,
    ProofText,
    RequireProof,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.StageData import (
    StageData,
)


# the raw process must reach a passing terminal state and leave no opened documents
def ReadStage(
    Payload: bytes,
    TransferBytes: bytes,
    Archives: Mapping[str, bytes],
    Scope: Mapping[str, object],
    JobId: str,
    SubmittedNs: int,
    ObservationNames: set[str],
    DirectMode: bool,
) -> StageData:
    Control = DirectMode and Scope["input_sha256"] is None
    Native = ProofMap(
        ReadProofJson(Payload),
        set(Scope)
        | {
            "pid",
            "documents_before",
            "observations",
            "archives",
            "status",
            "documents_after",
        }
        | (
            {
                "control_source_not_from_archive",
                "independent_stock_and_intrinsic_binding",
            }
            if Control
            else set()
        ),
        "native stage",
    )
    for NameValue, Expected in Scope.items():
        RequireProof(Native[NameValue] == Expected, NameValue)
    RequireProof(Native["status"] == "passed", "native stage terminal status")
    if Control:
        CheckAuthored(Native)
    for Phase in ("documents_before", "documents_after"):
        RequireProof(ProofInt(Native[Phase], Phase) == 0, Phase)
    Transfer = ProofMap(
        ReadProofJson(TransferBytes),
        {
            "status",
            "artifacts",
            "job",
            "stage_sha256",
            "pid",
            "process_creation_filetime",
            "native_status",
            "terminal_observed_utc_ns",
        },
        "transport",
    )
    RequireProof(
        Transfer["status"] == "completed" and Transfer["native_status"] == "passed",
        "transport terminal status",
    )
    RequireProof(Transfer["job"] == JobId, "transport job")
    PidValue = ProofInt(Native["pid"], "native process")
    RequireProof(
        PidValue > 0 and PidValue == ProofInt(Transfer["pid"], "transport process"),
        "process identity",
    )
    Birth = ProofInt(Transfer["process_creation_filetime"], "process creation FILETIME")
    Completed = ProofInt(Transfer["terminal_observed_utc_ns"], "transport completion")
    BirthNs = (Birth - 116444736000000000) * 100
    RequireProof(0 < SubmittedNs <= BirthNs < Completed, "process lifetime order")
    CheckTransport(Native, Transfer, {"NativeStage.json": Payload, **Archives})
    return StageData(
        JobId,
        Birth,
        SubmittedNs,
        Completed,
        ProofMap(Native["observations"], ObservationNames, "observation inventory"),
    )


# the independent control must originate in the native program with a separate stock witness
def CheckAuthored(Native: dict[str, object]) -> None:
    RequireProof(
        Native["control_source_not_from_archive"] is True,
        "native control authored independently",
    )
    Binding = ProofMap(
        Native["independent_stock_and_intrinsic_binding"],
        {
            "library",
            "stock_name",
            "stock_id",
            "intrinsic_before_active_attach",
            "intrinsic_after_active_attach",
        },
        "independent control stock binding",
    )
    for NameValue in ("library", "stock_name", "stock_id"):
        _ = ProofText(Binding[NameValue], NameValue)
    Before = dict(
        ProofObject(
            Binding["intrinsic_before_active_attach"], "control initial intrinsic"
        )
    )
    After = dict(
        ProofObject(
            Binding["intrinsic_after_active_attach"], "control retained intrinsic"
        )
    )
    RequireProof(
        Before.pop("isUsed", None) is True
        and After.pop("isUsed", None) is False
        and Before == After,
        "control intrinsic survives separate finish assignment",
    )
