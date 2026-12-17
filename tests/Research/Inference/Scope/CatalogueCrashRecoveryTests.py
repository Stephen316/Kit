# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
from hashlib import sha256 as HashBytes
from importlib import import_module as ImportModule
from json import dumps as EncodeJson, loads as DecodeJson
from os import _exit as ExitProcess, environ as ProcessEnv
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import argv as Arguments, executable as PythonBinary
from tempfile import TemporaryDirectory

from pytest import mark as MarkTests, raises as ExpectError

# the test subprocess resolves the checkout under verification even inside a shard
KRepoRoot = FilePath(__file__).resolve().parents[4]


# group manifests exercise the actual case ownership and pinning boundary
def MakeGroup(RootPath: FilePath, Recipe: str) -> tuple[FilePath, list[dict[str, str]]]:
    Output = RootPath / Recipe
    Output.mkdir()
    Configuration = Output / "ConfiguredCase.json"
    _ = Configuration.write_text(EncodeJson({"recipe": Recipe}), encoding="utf-8")
    Manifest = RootPath / f"{Recipe}.json"
    CaseRows = [{"output": str(Output), "configuration": str(Configuration)}]
    _ = Manifest.write_text(
        EncodeJson({"schema": 1, "cases": CaseRows}), encoding="utf-8"
    )
    return Manifest, CaseRows


# counters stand in for admission planning while the phase peer exercises disk recovery
def RetainedCount(CaseRows: list[dict[str, str]], PhaseName: str) -> int:
    return 1 + len(CaseRows) * (1 if PhaseName == "first" else 6)


# byte comparisons distinguish kept author evidence from deliberate recapture
def InspectRetry(
    RootPath: FilePath, Recipe: str, PhaseNames: list[str], ArchiveName: str
) -> None:
    BaselineName = f"{Recipe}-solidworks-baseline-a.SLDPRT"
    Baseline = RootPath / Recipe / Recipe / BaselineName
    LastAuthor = len(PhaseNames) - 1 - PhaseNames[::-1].index("first")
    assert Baseline.read_text(encoding="ascii") == f"{Recipe}-{LastAuthor}"
    Summary = DecodeJson((RootPath / f"{Recipe}.Recovery.json").read_bytes())
    assert (
        Summary["baseline_sha256"][str(Baseline)]
        == HashBytes(Baseline.read_bytes()).hexdigest()
    )
    assert Summary["attempts"] == {
        NameValue: PhaseNames.count(NameValue) for NameValue in ("first", "second")
    }
    Archive = RootPath / ArchiveName
    Manifest = DecodeJson((Archive / "Recovery.json").read_bytes())
    for Failure in Manifest["failures"]:
        Lifetime = FilePath(Failure["folder"]) / "Lifetime.json"
        assert (
            Failure["lifetime_sha256"] == HashBytes(Lifetime.read_bytes()).hexdigest()
        )


# failed second phase outputs must never reach the replacement verifier as existing files
def InspectArchive(RootPath: FilePath, Recipe: str) -> str:
    (Archive,) = RootPath.glob("f-*")
    if Recipe == "Changed":
        Baseline = Archive / "0" / Recipe / f"{Recipe}-solidworks-baseline-a.SLDPRT"
        assert Baseline.read_text(encoding="ascii") == "damaged source"
    if Recipe in {"Changed", "Unchanged"}:
        for NameValue in (
            f"{Recipe}-solidworks-baseline-b.SLDPRT",
            f"{Recipe}-solidworks-edit-depth-2.SLDPRT",
            f"{Recipe}-solidworks-units-inch.SLDPRT",
            "second-timings.json",
            "measurements.json",
            "receipt.json",
        ):
            (Saved,) = Archive.rglob(NameValue)
            assert Saved.read_text(encoding="ascii") == f"{Recipe}-1"
    return Archive.name


# an independent successful group must keep its work when another group crashes
def RunRecovery(RootPath: FilePath, Recipe: str) -> None:
    Peers = ImportModule("CatalogueCrashSession")
    Recovery = ImportModule("CaptureTools.Catalogue.SolidWorks.DesktopRecovery")
    Session = Peers.CrashSession(RootPath, ("success", "success"))
    Recovery.RunDesktopGroup(
        Session.AsSession(), MakeGroup(RootPath, "Healthy"), RetainedCount
    )
    Artifacts = {
        Child: Child.read_bytes()
        for Child in (RootPath / "Healthy").rglob("*")
        if Child.is_file()
    }
    Group = MakeGroup(RootPath, Recipe)
    Outcomes, Expected = {
        "AuthorCrash": (("crash", "success", "success"), ["first", "first", "second"]),
        "Registration": (
            ("registration", "success", "success"),
            ["first", "first", "second"],
        ),
        "LegacyRegistration": (
            ("legacy_registration", "success", "success"),
            ["first", "first", "second"],
        ),
        "AttachmentExit": (
            ("attachment_exit", "success", "success"),
            ["first", "first", "second"],
        ),
        "RegistrationExhausted": (
            ("registration_exhausted",) * 3,
            ["first", "first", "first"],
        ),
        "UnconfirmedRegistration": (("unconfirmed_registration",), ["first"]),
        "AttachedTimeout": (("attached_timeout",), ["first"]),
        "Identity": (("identity",), ["first"]),
        "Unchanged": (("success", "crash", "success"), ["first", "second", "second"]),
        "Changed": (
            ("success", "changed", "success", "success"),
            ["first", "second", "first", "second"],
        ),
        "Exhaustion": (("crash", "crash", "crash"), ["first", "first", "first"]),
        "Unconfirmed": (("unconfirmed",), ["first"]),
        "Validation": (("validation",), ["first"]),
    }[Recipe]
    Session = Peers.CrashSession(RootPath, Outcomes)
    if Recipe in {
        "Exhaustion",
        "RegistrationExhausted",
        "Unconfirmed",
        "UnconfirmedRegistration",
        "Validation",
        "AttachedTimeout",
        "Identity",
    }:
        InspectRefusal(Session.AsSession(), Group, Recipe)
    else:
        Recovery.RunDesktopGroup(Session.AsSession(), Group, RetainedCount)
        InspectRetry(RootPath, Recipe, Expected, InspectArchive(RootPath, Recipe))
    assert Session.Phases == Expected
    assert all(Child.read_bytes() == Content for Child, Content in Artifacts.items())


# recovery limits and uncertain process ownership must fail before another launch
def InspectRefusal(Session: object, Group: object, Recipe: str) -> None:
    Recovery = ImportModule("CaptureTools.Catalogue.SolidWorks.DesktopRecovery")
    Error: type[Exception] = Recovery.DesktopGroupFailure
    if Recipe in {"Unconfirmed", "UnconfirmedRegistration"}:
        Error = ValueError
    elif Recipe in {"Validation", "AttachedTimeout", "Identity"}:
        Error = RuntimeError
    Message = (
        "confirmed owned process exit"
        if Recipe in {"Unconfirmed", "UnconfirmedRegistration"}
        else (
            "nonretryable owned worker failure"
            if Recipe in {"Validation", "AttachedTimeout", "Identity"}
            else "exhausted three owned attempts"
        )
    )
    with ExpectError(Error, match=Message):
        Recovery.RunDesktopGroup(Session, Group, RetainedCount)


# subprocess isolation exercises the same imports as an operated catalogue checkout
@MarkTests.parametrize(
    "Recipe",
    (
        "AuthorCrash",
        "Unchanged",
        "Changed",
        "Exhaustion",
        "Unconfirmed",
        "Registration",
        "LegacyRegistration",
        "AttachmentExit",
        "RegistrationExhausted",
        "UnconfirmedRegistration",
        "AttachedTimeout",
        "Identity",
        "Validation",
    ),
)
def TestRetryGroup(Recipe: str) -> None:
    Process = RunProcess(
        [PythonBinary, "-B", str(FilePath(__file__).resolve()), Recipe],
        cwd=KRepoRoot,
        env={**ProcessEnv, "PYTHONPATH": str(KRepoRoot / "re/automation")},
        capture_output=True,
        text=True,
        check=False,
        timeout=40,
    )
    assert Process.returncode == 0, Process.stdout + Process.stderr


# a catalogue archive crosses an actual terminated worker and replacement process
def TestResumeSeal() -> None:
    with TemporaryDirectory(prefix="CatalogueCheckpoint") as Temporary:
        RunRoot = FilePath(Temporary)
        _ = (RunRoot / "CheckpointFixture").write_text("private", encoding="ascii")
        ChildArguments = [PythonBinary, "-B", str(FilePath(__file__).resolve())]
        for Operation, ExitCode in (("seal", 37), ("resume", 0), ("changed", 0)):
            Child = RunProcess(
                [*ChildArguments, Operation],
                cwd=RunRoot,
                env={**ProcessEnv, "PYTHONPATH": str(KRepoRoot / "re/automation")},
                capture_output=True,
                text=True,
                check=False,
                timeout=25,
            )
            assert Child.returncode == ExitCode, Child.stdout + Child.stderr


# use the real sealed group from a previous worker and observe independent replacement state
def ResumeProbe(Operation: str, RunRoot: FilePath) -> None:
    Checkpoints = ImportModule(
        "CaptureTools.Catalogue.SolidWorks.DesktopCheckpoints"
    ).CatalogueCheckpoints
    Recovery = ImportModule("CaptureTools.Catalogue.SolidWorks.DesktopRecovery")
    Peers = ImportModule("CatalogueCrashSession")
    Capture = RunRoot / "NativeAttempts" / "first-worker" / "Capture"
    CaseValue = {"recipe": "Exhaustion"}
    PendingCase = {"recipe": "Pending"}
    HostValue = {"executable": PythonBinary, "interop_assembly": PythonBinary}
    State = Checkpoints(RunRoot, {"fingerprint": "checkpoint-process"}, HostValue, [])
    if Operation == "seal":
        Capture.mkdir(parents=True)
        State.load([CaseValue, PendingCase])
        Group = Recovery.DesktopGroup(
            Peers.CrashSession(Capture, ("crash", "crash", "crash")).AsSession(),
            MakeGroup(Capture, "Exhaustion"),
            RetainedCount,
        )
        with ExpectError(Recovery.DesktopGroupFailure) as Fault:
            Group.run("first")
        State.seal(Group, exhausted=str(Fault.value))
        ExitProcess(37)

    if Operation == "changed":
        Lifetime = Capture / "Exhaustion-0" / "Lifetime.json"
        _ = Lifetime.write_bytes(Lifetime.read_bytes() + b"\n")
        with ExpectError(ValueError, match="confirmed owned exit"):
            State.load([CaseValue, PendingCase])
        return

    State.load([CaseValue, PendingCase])
    (Recovered,) = State.reports.values()
    assert Recovered["case"] == CaseValue
    assert Recovered["desktop_checkpoint"]["reused"] is True
    assert "exhausted three owned attempts" in Recovered["native_rejection"]
    assert len(State.reused) == 1


if __name__ == "__main__":

    if Arguments[1] in {"seal", "resume", "changed"}:

        # the parent process selects the private fixture directory before launching the child
        KRunRoot = FilePath.cwd()
        if (KRunRoot / "CheckpointFixture").read_text(encoding="ascii") != "private":
            raise ValueError("the checkpoint worker requires its private test fixture")
        ResumeProbe(Arguments[1], KRunRoot)
        raise SystemExit(0)

    # fixed scenario names prevent process arguments from choosing filesystem paths
    KSelected = {
        NameValue: NameValue
        for NameValue in (
            "AuthorCrash",
            "Unchanged",
            "Changed",
            "Exhaustion",
            "Unconfirmed",
            "Registration",
            "LegacyRegistration",
            "AttachmentExit",
            "RegistrationExhausted",
            "UnconfirmedRegistration",
            "AttachedTimeout",
            "Identity",
            "Validation",
        )
    }[Arguments[1]]
    with TemporaryDirectory(prefix="CatalogueRecovery") as Temporary:
        RunRecovery(FilePath(Temporary), KSelected)
