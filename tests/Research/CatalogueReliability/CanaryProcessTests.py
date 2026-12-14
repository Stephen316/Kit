# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
from hashlib import sha256 as HashBytes
from importlib import import_module as ImportModule
from json import dumps as EncodeJson
from os import environ as ProcessEnvironment
from pathlib import Path as FilePath
from subprocess import Popen as StartPeer, run as RunProcess
from sys import argv as Arguments, executable as PythonExecutable
from types import SimpleNamespace as Record

from pytest import mark as MarkTests, raises as ExpectError

# the operated fixture resolves the actual research modules in the candidate checkout
KRoot = FilePath(__file__).resolve().parents[3]


# the fixture uses real paths owned by one simulated native attempt
def FixtureRows(Attempt: FilePath) -> list[dict[str, str]]:
    return [
        {
            "configuration": str(Attempt / NameValue / "ConfiguredCase.json"),
            "output": str(Attempt / NameValue),
        }
        for NameValue in ("Failed", "SameCohort", "Survivor")
    ]


# a child publishes the phase receipt only after observing the process exit
def WriteWitness(RunRoot: FilePath, Canary: bool) -> None:
    Module = ImportModule("CaptureTools.Catalogue.SolidWorks.CatalogueReliability")
    Desktop = ImportModule("CaptureTools.Catalogue.SolidWorks.DesktopCatalogue")
    Recovery = ImportModule("CaptureTools.Catalogue.SolidWorks.DesktopRecovery")
    Attempt = RunRoot / "NativeAttempts" / "Attempt" / "Capture"
    Checkpoints = Record(run=RunRoot, directory=RunRoot / "NativeCheckpoints" / "Bound")
    CaseRows = FixtureRows(Attempt)
    for Index, RowValue in enumerate(CaseRows):
        Configuration = FilePath(RowValue["configuration"])
        Configuration.parent.mkdir(parents=True)
        _ = Configuration.write_text(
            EncodeJson({"recipe": "Shared" if Index < 2 else "Other", "index": Index}),
            encoding="utf-8",
        )
    Checkpoints.directory.mkdir(parents=True)
    (Probe,) = Module.split_canaries(CaseRows, set())[0]
    assert Probe == CaseRows[0]
    GroupRows = [Probe] if Canary else [Probe, CaseRows[2]]
    Manifest = Attempt / "Group.json"
    _ = Manifest.write_text(
        EncodeJson({"schema": 1, "cases": GroupRows}), encoding="utf-8"
    )
    Failure = OwnedFailure(Module, Manifest, Probe)
    Module.retain_case_failure(Checkpoints, Failure, Manifest, cohort_blocker=Canary)
    if not Canary:
        Group = Recovery.DesktopGroup(
            Record(root=Attempt), (Manifest, GroupRows), Desktop.RetainedCount
        )
        InspectSalvage(Desktop, Group, Failure, CaseRows)


# the witnessed process is a real disposable peer with a confirmed nonzero return
def OwnedFailure(Module: object, Manifest: FilePath, Failed: dict[str, str]) -> object:
    PhaseFolder = Manifest.parent / "second-phase"
    PhaseFolder.mkdir()
    with StartPeer([PythonExecutable, "-B", "-c", "raise SystemExit(4)"]) as Process:
        assert Process.wait(timeout=10) == 4
        PeerPid = Process.pid
    Timing = FilePath(Failed["output"]) / "second-timings.json"
    _ = Timing.write_text(
        EncodeJson(
            {
                "phase": "second",
                "pid": PeerPid,
                "completed": False,
                "failed_stage": "author",
                "failure": "primary semantic failure",
                "document_cleanup_failures": ["secondary cleanup failure"],
            }
        ),
        encoding="utf-8",
    )
    Primary = getattr(Module, "phase_failure")(Manifest, "second", PeerPid)
    assert Primary["document_cleanup_failures"] == ["secondary cleanup failure"]
    _ = (PhaseFolder / "Lifetime.json").write_text(
        EncodeJson(
            {
                "phase": "second",
                "pid": PeerPid,
                "exit_observed": True,
                "manifest_sha256": HashBytes(Manifest.read_bytes()).hexdigest(),
                "primary_case_failure": Primary,
            }
        ),
        encoding="utf-8",
    )
    return getattr(Module, "DesktopCaseFailure")(PhaseFolder, Primary)


# recovery archives only incomplete group artifacts before changing the scope
def InspectSalvage(
    Desktop: object, Group: object, Failure: object, CaseRows: list[dict[str, str]]
) -> None:
    Outside = FilePath(CaseRows[1]["output"]) / "first-timings.json"
    Survivor = FilePath(CaseRows[2]["output"]) / "first-timings.json"
    _ = Outside.write_bytes(b"untouched independent group")
    _ = Survivor.write_bytes(b"archived baseline witness")
    Replacement = getattr(Desktop, "RecoverLateSiblings")(Group, Failure)
    assert Replacement.rows == [CaseRows[2]]
    assert Replacement.path.name.startswith("DesktopRetry")
    Replacement.check_sources()
    assert Outside.read_bytes() == b"untouched independent group"
    assert not Survivor.exists()
    assert all(FilePath(RowValue["configuration"]).is_file() for RowValue in CaseRows)
    assert len(list(Replacement.path.parent.glob("f-*/1/first-timings.json"))) == 1


# the resumed process excludes only the bound failed case unless it was a canary
def ReadWitness(RunRoot: FilePath, Action: str, Canary: bool) -> None:
    Module = ImportModule("CaptureTools.Catalogue.SolidWorks.CatalogueReliability")
    Attempt = RunRoot / "NativeAttempts" / "Attempt" / "Capture"
    Checkpoints = Record(run=RunRoot, directory=RunRoot / "NativeCheckpoints" / "Bound")
    CaseRows = FixtureRows(Attempt)
    Rejected: dict[str, str] = {}
    if Action == "tamper":
        Lifetime = Attempt / "second-phase" / "Lifetime.json"
        _ = Lifetime.write_bytes(Lifetime.read_bytes() + bytes([10]))
        with ExpectError(ValueError, match="owned failure evidence changed"):
            Module.retained_case_failures(Checkpoints, CaseRows, Rejected)
        assert not Rejected
        return
    Circuits = Module.retained_case_failures(Checkpoints, CaseRows, Rejected)
    Expected = CaseRows[2:] if Canary else CaseRows[1:]
    assert Module.blocked_rows(CaseRows, Circuits, Rejected) == Expected
    assert "primary semantic failure" in Rejected[CaseRows[0]["configuration"]]
    if Canary:
        assert "not run" in Rejected[CaseRows[1]["configuration"]]
    else:
        assert CaseRows[1]["configuration"] not in Rejected
    assert CaseRows[2]["configuration"] not in Rejected


# actual process restarts preserve exact witnesses and remaining eligibility
@MarkTests.parametrize("KindValue", ("canary", "late"))
def TestRecovery(TmpPath: FilePath, KindValue: str) -> None:
    for Action in ("write", "resume", "tamper"):
        Process = RunProcess(
            [
                PythonExecutable,
                "-B",
                str(FilePath(__file__).resolve()),
                Action,
                KindValue,
            ],
            cwd=TmpPath,
            env={**ProcessEnvironment, "PYTHONPATH": str(KRoot / "re/automation")},
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        assert Process.returncode == 0, (Process.stdout, Process.stderr)


if __name__ == "__main__":
    if Arguments[1] == "write":
        WriteWitness(FilePath.cwd(), Arguments[2] == "canary")
    else:
        ReadWitness(
            FilePath.cwd(),
            Arguments[1],
            Arguments[2] == "canary",
        )
