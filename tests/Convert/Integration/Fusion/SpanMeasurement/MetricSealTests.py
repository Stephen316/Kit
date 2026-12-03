from json import loads as LoadJson
from pathlib import Path as FilePath

from pytest import mark as MarkTests

from convert.adapters.Fusion import SpanCandidate
from interchange import CadDocument
from tests.Convert.Integration.Fusion.SpanMeasurement.BindMetricCase import (
    BindMetricCase,
)
from tests.Convert.Integration.Fusion.SpanMeasurement.CheckUntouched import (
    CheckUntouched,
    ReadTreeBytes,
)
from tests.Convert.Integration.Fusion.SpanMeasurement.ReadMetricSeal import (
    ReadMetricSeal,
)
from tests.Convert.Integration.Fusion.SpanMeasurement.RejectSpan import RejectSpan
from tests.Convert.Integration.Fusion.SpanMeasurement.RunSpanCli import RunSpanCli


# the real metric receipt reaches independent material refusal while rebound evidence fails at its contradiction
@MarkTests.parametrize(
    ("Contrast", "Diagnostic"),
    (
        ("Original", "native material label"),
        ("MassCohort", "model body mass"),
        ("Center", "model center of mass"),
    ),
)
def TestMetricSeal(TmpPath: FilePath, Contrast: str, Diagnostic: str) -> None:
    Source, Payload, Receipt, Evidence = ReadMetricSeal()
    Receipt, Evidence = BindMetricCase(Receipt, Evidence, Contrast)
    Model = CadDocument.from_json(Source.decode())
    RejectSpan(TmpPath, Model, SpanCandidate(Payload), Receipt, Evidence, Diagnostic)
    _ = (TmpPath / "Source.json").write_bytes(Source)
    _ = (TmpPath / "Candidate.f3d").write_bytes(Payload)
    _ = (TmpPath / "Receipt.json").write_bytes(Receipt)
    EvidenceDir = TmpPath / "Evidence"
    EvidenceDir.mkdir()
    for NameValue, RawBytes in Evidence.items():
        _ = (EvidenceDir / NameValue).write_bytes(RawBytes)
    AssertMetricCli(TmpPath, Diagnostic)


# process refusal must retain all proof inputs and preserve both destination states
def AssertMetricCli(Directory: FilePath, Diagnostic: str) -> None:
    Snapshot = ReadTreeBytes(Directory)
    for Filename in ("Absent.f3d", "Occupied.f3d"):
        Failure = RunSpanCli(
            Directory,
            "KitCli",
            "publish-fusion",
            "Source.json",
            "Candidate.f3d",
            "Receipt.json",
            Filename,
            "--evidence",
            "Evidence",
        )
        assert Failure.returncode == 1 and not Failure.stdout, Failure.stderr
        Detail: dict[str, object] = LoadJson(Failure.stderr)
        assert set(Detail) == {"error", "message"}
        if Filename == "Absent.f3d":
            assert Detail["error"] == "ValueError"
            assert Detail["message"] == (
                f"ControlBefore authored: Fusion span native proof disagrees at {Diagnostic}"
            )
        else:
            assert Detail["error"] == "FileExistsError"
        CheckUntouched(Directory, Snapshot)
