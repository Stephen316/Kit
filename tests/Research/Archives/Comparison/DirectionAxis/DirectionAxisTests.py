from pathlib import Path as FilePath
from typing import cast as CastValue

from tests.Research.Archives.Comparison.DirectionAxis.AlterAxis import AlterAxis
from tests.Research.Archives.Comparison.DirectionAxis.AxisIssues import AxisIssues
from tests.Research.Archives.Comparison.DirectionAxis.CaptureAxis import CaptureAxis
from tests.Research.Archives.Comparison.DirectionAxis.VerifyAxis import VerifyAxis
from tests.Research.Archives.Comparison.DirectionAxis.VerifyAxisPair import (
    VerifyAxisPair,
)
from tests.Research.Archives.Comparison.SemanticComparisonTests import (
    ReadReport,
    RunComparison,
    WriteInputs,
)


# each wrong direction owner must withhold only the additive reader observation
def CheckDirection(TmpPath: FilePath) -> None:
    Document = CaptureAxis(TmpPath)
    SourceHash = Document.source.sha256
    Control = ReadReport(
        RunComparison(WriteInputs(TmpPath, Document, Document)), "unresolved", 3
    )
    Baseline = CastValue(dict[str, dict[str, object]], Control["sources"])
    VerifyAxis(Baseline["left"], SourceHash, True)
    VerifyAxis(Baseline["right"], SourceHash, True)
    Issues = AxisIssues(Baseline["left"])
    assert AxisIssues(Baseline["right"]) == Issues
    Comparison = CastValue(dict[str, object], Control["comparison"])
    assert Comparison["reference_differences"] == []
    assert all(
        Match["differences"] == []
        for Match in CastValue(list[dict[str, object]], Comparison["matches"])
    )
    VerifyAxisPair(TmpPath, Document)
    for FaultName in (
        "owner",
        "target",
        "normal",
        "provenance",
        "operation-code",
        "path-owner",
        "target-name",
    ):
        Changed = AlterAxis(Document, FaultName)
        IsUnresolved = FaultName in ("provenance", "operation-code", "target-name")
        Report = ReadReport(
            RunComparison(WriteInputs(TmpPath, Document, Changed)),
            "unresolved" if IsUnresolved else "different",
            3 if IsUnresolved else 2,
        )
        Sources = CastValue(dict[str, dict[str, object]], Report["sources"])
        assert Sources["left"] == Baseline["left"], FaultName
        VerifyAxis(Sources["right"], SourceHash, False)
        if FaultName == "path-owner":
            RightIssues = CastValue(
                list[dict[str, str]], Sources["right"]["unresolved"]
            )
            assert {(Value["path"], Value["reason"]) for Value in RightIssues} == set(
                Issues
            ) | {("/selections/0/path/0/entity_id", "unresolved_reference")}
        else:
            assert AxisIssues(Sources["right"]) == Issues, FaultName
