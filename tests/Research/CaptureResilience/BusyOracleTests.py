import json as JsonCodec
import subprocess as Subprocess
import sys as System
from pathlib import Path as FilePath
from typing import cast as CastValue

from tests.Research.SupervisorClient import FixtureJob, KRepoRoot, SessionHost


# the real supervisor must retain oracle contention without treating it as a native geometry failure
def MakeBusyHost(RootPath: FilePath, KindName: str) -> SessionHost:
    RootPath.mkdir()
    Harness = SessionHost(RootPath, {"native": 1}, {KindName: "native"})
    RegistryPath = RootPath / "Runners.json"
    Registry = JsonCodec.loads(RegistryPath.read_text(encoding="utf-8"))
    Registry["runners"][KindName]["argv"] = [
        System.executable,
        "-m",
        "tests.Research.CaptureResilience.CaptureFixture",
        "{session}",
    ]
    _ = RegistryPath.write_text(JsonCodec.dumps(Registry), encoding="utf-8")
    Harness.BindBytes("fixture:case", b"capture inputs")
    return Harness


# only an explicit provider availability action can release the parked native resource
def OpenOracle(Harness: SessionHost) -> None:
    Reply = Subprocess.run(
        [
            System.executable,
            str(KRepoRoot / "re/automation/Controller.py"),
            "--store",
            str(Harness.StorePath),
            "resource",
            "application:oracle",
            "--available",
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert Reply.returncode == 0, Reply.stderr


# process receipts must prove both the parked state and absence of an automatic competing launch
def AssertParked(Harness: SessionHost, Attempt: int) -> None:
    _ = Harness.RunIdle(IdleSeconds=0.25)
    Observed = Harness.ReadJob("capture:busy")
    assert (
        Observed["state"] == "waiting_application" and Observed["attempts"] == Attempt
    ), Observed
    Evidence = Harness.ReadResult("capture:busy")
    assert (
        CastValue(dict[str, object], Evidence["receipt"])["exit_status"] == 73
        and Evidence["result"] is None
    ), Evidence
    _ = Harness.RunIdle(IdleSeconds=0.25)
    assert Harness.ReadJob("capture:busy")["attempts"] == Attempt


# monotonic claims preserve three busy events while the first actual native failure still uses the single allowance
def CheckBusyBudget(TmpPath: FilePath) -> None:
    KindName = "capture.catalogue.solidworks.batch"
    for ModeName in ("busy", "busy-fault"):
        Harness = MakeBusyHost(TmpPath / ModeName, KindName)
        Harness.SubmitJobs(
            [
                FixtureJob(
                    "capture:busy",
                    KindName,
                    inputs={"case": "fixture:case"},
                    resources=["application:oracle"],
                    options={"mode": ModeName},
                    max_attempts=1,
                )
            ]
        )
        OpenOracle(Harness)
        for Attempt in (1, 2, 3):
            AssertParked(Harness, Attempt)
            OpenOracle(Harness)
        _ = Harness.RunIdle(IdleSeconds=1)
        Observed = Harness.ReadJob("capture:busy")
        assert Observed["attempts"] == 4, Observed
        assert Observed["state"] == (
            "completed" if ModeName == "busy" else "rejected"
        ), Observed
        Expected = 0 if ModeName == "busy" else 1
        Evidence = Harness.ReadResult("capture:busy")
        assert (
            CastValue(dict[str, object], Evidence["receipt"])["exit_status"] == Expected
        )
        if ModeName == "busy-fault":
            assert "exit 19" in str(Evidence["stderr_tail"])
            assert Evidence["result"] is None
            assert "unclassified SOLIDWORKS capture worker exit" in str(
                Observed["reason"]
            )


# unrelated runner kinds keep their existing generic exit semantics even when they return the reserved number
def CheckOtherKind(TmpPath: FilePath) -> None:
    KindName = "fixture.inspect"
    Harness = MakeBusyHost(TmpPath / "other", KindName)
    Harness.SubmitJobs(
        [
            FixtureJob(
                "capture:busy",
                KindName,
                inputs={"case": "fixture:case"},
                resources=["application:oracle"],
                options={"mode": "busy"},
                max_attempts=2,
            )
        ]
    )
    OpenOracle(Harness)
    _ = Harness.RunIdle(IdleSeconds=2)
    Observed = Harness.ReadJob("capture:busy")
    assert Observed["state"] == "failed" and Observed["attempts"] == 2, Observed
