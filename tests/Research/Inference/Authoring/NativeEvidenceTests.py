from json import loads as DecodeJson
from pathlib import Path as FilePath

from pytest import mark as CaseMark

from tests.Research.SupervisorClient import KRepoRoot
from tests.Research.Inference.Authoring.Pipeline.RunPipeline import RunPipeline


# source observation transport must reject inconsistent evidence through the actual public reader worker
@CaseMark.parametrize(
    "FaultValue",
    (
        "normal",
        "depth",
        "ambiguous",
        "case",
        "source",
        "observation",
        "duplicate",
        "oversize",
        "complexity",
        "artifact",
        "mode",
        "missing_mode",
        "fresh_process",
    ),
)
def CheckEvidence(TmpPath: FilePath, FaultValue: str) -> None:
    Output = RunPipeline(
        KRepoRoot / "re/solidworks/CatalogueEvidence/Fixture.py",
        TmpPath / "Probe",
        FaultValue,
    )
    Result = DecodeJson(Output)
    assert Result["rejected"] is (
        FaultValue
        not in {"normal", "depth", "ambiguous", "missing_mode", "fresh_process"}
    )
    if FaultValue == "oversize":
        assert Result["report_bytes"] > 16 * 1024 * 1024
